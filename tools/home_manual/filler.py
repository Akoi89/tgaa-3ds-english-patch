#!/usr/bin/env python3
"""filler: geometry, width model and page filler for the 3DS eManual text pass (works on an emtool unpacked tree).

CLI (treedir = an `emtool.py unpack` directory; layout = path under treedir\\arcs, or a bare name such as
Page_013_large_0 / Page_013_large_0.bclyt when exactly one EUR/JPN *_large arc holds it)
  filler.py geom <treedir> <layout>
  filler.py fitwidths <treedir> [<treedir> ...] [--out tools\\widths.json] [--arcs large,small]
  filler.py fill <treedir> <layout> <textfile> [--table widths.json] [--ragged] [--margin 24] [--gap N]
                 [--max-width N [--force-wide]] [--ignore-attached-pictures] [--dry-run]
  fill refuses (rc 1, nothing written) when: the text is empty; more lines than original lines; the last line passes the footer bar,
  the page height minus the margin or the start of the next layout of the page; a line would touch a picture (pic1/wnd1) of the
  layout (--ignore-attached-pictures exempts pictures that the ORIGINAL text lines touch: bullets, labels and frames drawn under the
  old lines, which stay where they were); --max-width above the pane's text width.

What the page model is (all measured on the two source manuals)
  * every text LINE is its own txt1 pane (the carrier); words in another colour are extra panes to its right on the same
    absolute y.  Abs position = sum of pan1 translations of the parent chain + the pane's own translation.
  * pane width of a pane that has a right neighbour on the line:  w = fsx + sum(advance(c)) + n * charspace
    (exact to 1e-5 px on 143 panes of the notes pages; fsx = font size x of the txt1, n = characters).  The panes
    of a line overlap by fsx, so  next.x = x + w - fsx.
  * the LAST pane of a line is stretched to the layout's right edge (w = right_edge - x); on lines that are
    justified the editor tuned the txt1 character spacing so the text fills (right_edge - x - fsx).

Everything below edits layouts as bytes through emtool.set_text and in-place patches of the txt1 header
(translation, size, colours, character spacing).  Nothing is written to disk unless the whole fill succeeded.
"""
import collections
import json
import math
import os
import random
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emtool as E  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TABLE = os.path.join(HERE, 'widths.json')
REF_FS = 16.67                       # font size x of the notes pages; widths.json also stores px at this size


class FillError(ValueError):
    pass


# =====================================================================================================
# layout reader
# =====================================================================================================
def _name(b, off):
    return b[off + 12:off + 36].split(b'\0')[0].decode('latin1')


def read_layout(b):
    """Parse a bclyt: lyt1 size, txt1 panes (with absolute positions) and pic1 panes.
    pane dict keys: i (txt1 ordinal, same as emtool.txt_list), name, sec (section offset), lx ly (local translation),
    w h, ax ay (absolute x and y; y is NEGATIVE going down the page), dy (= -ay, distance from the page top), par (parent
    absolute x, y), text, color (8 bytes, top+bottom), fsx fsy cs ls, xform_ok (False when the pane or a parent has
    rotation/scale other than identity)."""
    secs = E.clyt_sections(b)
    W = H = None
    stack = [(0.0, 0.0, True, True)]          # (abs x, abs y, no rotation/scale on the chain, visible chain)
    lastpan = (0.0, 0.0, True, True)
    panes, pics = [], []
    for mg, off, sz in secs:
        if mg == b'lyt1':
            W, H = struct.unpack_from('<2f', b, off + 12)
        elif mg == b'pan1' or mg == b'pic1' or mg == b'txt1' or mg == b'wnd1':
            x, y, z = struct.unpack_from('<3f', b, off + 0x24)
            rot = struct.unpack_from('<3f', b, off + 0x30)
            scl = struct.unpack_from('<2f', b, off + 0x3C)
            w, h = struct.unpack_from('<2f', b, off + 0x44)
            ok = all(abs(r) < 1e-6 for r in rot) and all(abs(s - 1) < 1e-6 for s in scl)
            par = stack[-1]
            ax, ay = par[0] + x, par[1] + y
            flags, org, alpha = b[off + 8], b[off + 9], b[off + 10]
            vis = bool(flags & 1) and alpha > 0 and par[3]
            if mg == b'pan1':
                lastpan = (ax, ay, par[2] and ok, vis)
            elif mg == b'pic1' or mg == b'wnd1':
                # origin byte: x = org % 3 (0 left, 1 centre, 2 right), y = org // 3 (0 top, 1 centre, 2 bottom); every pic seen so far is 0
                ox = ax - w * (org % 3) / 2.0
                oy = -ay - h * (org // 3) / 2.0
                pics.append(dict(name=_name(b, off), kind=mg.decode(), ax=ox, ay=-oy, dy=oy, w=w, h=h, org=org, vis=vis))
            elif mg == b'txt1':
                bs = struct.unpack_from('<H', b, off + 0x4C)[0]
                toff = struct.unpack_from('<I', b, off + 0x58)[0]
                text = ''
                if bs:
                    raw = b[off + toff:off + toff + bs]
                    e = 0
                    while e + 1 < len(raw) and raw[e:e + 2] != b'\0\0':
                        e += 2
                    text = raw[:e].decode('utf-16le')
                fsx, fsy, cs, ls = struct.unpack_from('<4f', b, off + 0x64)
                panes.append(dict(i=len(panes), name=_name(b, off), sec=off, lx=x, ly=y, w=w, h=h, ax=ax, ay=ay,
                                  dy=-ay, par=(par[0], par[1]), text=text, color=bytes(b[off + 0x5C:off + 0x64]),
                                  fsx=fsx, fsy=fsy, cs=cs, ls=ls, xform_ok=ok and par[2]))
        elif mg == b'pas1':
            stack.append(lastpan)
        elif mg == b'pae1':
            stack.pop()
    return dict(W=W, H=H, panes=panes, pics=pics)


def group_lines(panes, tol=1.0):
    """Group the NON-EMPTY panes into lines by absolute y (tolerance `tol` px, measured from the first pane of the
    cluster). Returns lines top to bottom, each a dict(dy, panes=[left to right]); panes[0] is the carrier."""
    ps = sorted((p for p in panes if p['text'] != ''), key=lambda p: (p['dy'], p['ax']))
    lines = []
    for p in ps:
        if lines and abs(p['dy'] - lines[-1]['dy']) <= tol:
            lines[-1]['panes'].append(p)
        else:
            lines.append(dict(dy=p['dy'], panes=[p]))
    for ln in lines:
        ln['panes'].sort(key=lambda p: p['ax'])
    return lines


def _mode(values, default=None):
    c = collections.Counter(values)
    if not c:
        return default
    best = max(c.values())
    return min(v for v, n in c.items() if n == best)


def layout_params(L):
    """Measured parameters of a layout used by fill/preview."""
    lines = group_lines(L['panes'])
    if not lines:
        raise FillError('layout has no non-empty text pane to measure')
    col = _mode([p['color'] for ln in lines for p in ln['panes']])
    fsx = _mode([round(p['fsx'], 2) for ln in lines for p in ln['panes'] if p['color'] == col])
    fsy = _mode([round(p['fsy'], 2) for ln in lines for p in ln['panes'] if p['color'] == col])
    gaps = [round(b['dy'] - a['dy'], 1) for a, b in zip(lines, lines[1:])]
    # line step = the smallest gap that is at least 0.9 line heights and occurs at least twice (or the mode): a glossary
    # page steps 20 inside an entry and 25 between entries, the mode alone would say 25
    cnt = collections.Counter(g for g in gaps if g >= 0.9 * fsy)
    cands = [g for g, n in cnt.items() if n >= 2]
    step = min(cands) if cands else _mode([g for g in gaps if g > 1], default=fsy)
    wide = [g for g in gaps if step + 1 < g <= 2.5 * step]
    gap = _mode(wide, default=2 * step)
    left = sorted(ln['panes'][0]['ax'] for ln in lines)[len(lines) // 2]
    right = _mode([round(ln['panes'][-1]['ax'] + ln['panes'][-1]['w'], 2) for ln in lines])
    heading = next((p for ln in lines for p in ln['panes'] if p['color'] != col), None)
    return dict(lines=lines, color=col, fsx=fsx, fsy=fsy, step=step, para_gap=gap, left=left, right=right,
                box=right - left, max_text=right - left - fsx, first_dy=lines[0]['dy'],
                heading_color=heading['color'] if heading else None, heading_pane=heading['name'] if heading else None)


# =====================================================================================================
# width table
# =====================================================================================================
def char_class(c):
    if c == ' ':
        return 'space'
    if c.isdigit() and c.isascii():
        return 'digit'
    if c.isascii() and c.isupper():
        return 'upper'
    if c.isascii() and c.islower():
        return 'lower'
    if c.isascii():
        return 'punct'
    return 'other'


class WidthTable:
    """advance(c) in em of the txt1 font size x; width(text, fsx, cs) -> px of the rendered text (no padding)."""

    def __init__(self, em, fallback, seen, est=None):
        self.em = em                  # fitted from the manuals
        self.est = est or {}          # characters never seen: scaled Arial advance x safety factor (wider than the fit on 95% of seen chars)
        self.fallback = fallback      # anything else: class value (other = 1.0 em, deliberately wide)
        self.seen = set(seen)

    @classmethod
    def load(cls, path=DEFAULT_TABLE):
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        return cls(d['em'], d['fallback_em'], d['seen'], d.get('est_em'))

    def is_fitted(self, c):
        return c in self.em or c == '\n'

    def adv(self, c):
        v = self.em.get(c)
        if v is None:
            v = self.est.get(c)
        if v is None:
            v = self.fallback[char_class(c)]
        return v

    def unfitted(self, text):
        """characters of `text` that are not in the fitted table (their width is an estimate), in order of first use"""
        out = []
        for c in text:
            if c != '\n' and c not in self.em and c not in out:
                out.append(c)
        return out

    def width(self, text, fsx=REF_FS, cs=0.0):
        t = text.rstrip('\n')
        return sum(self.adv(c) for c in t) * fsx + len(t) * cs


def _arial_prior():
    from PIL import ImageFont
    f = ImageFont.truetype(os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts', 'arial.ttf'), 1000)
    return lambda c: f.getlength(c) / 1000.0


def collect_rows(trees, arcs=('large', 'small')):
    """Fit rows from unpacked trees.  Row = (kind, text, fsx, cs, w, source) with kind 'A' (a pane that has a right
    neighbour on its line: w - fsx - n*cs is exactly the summed advance) or 'B' (the last pane of a justified line:
    0 < |cs| and cs not at the editor's clamp values -1.0 / 2.0, so the text filled w - fsx to within about a pixel)."""
    rows = []
    seen_keys = set()
    for tree in trees:
        arcdir = os.path.join(tree, 'arcs')
        for arc in sorted(os.listdir(arcdir)):
            if not any(arc.endswith('_' + a) for a in arcs):
                continue
            bd = os.path.join(arcdir, arc, 'blyt')
            for fn in sorted(os.listdir(bd)):
                if not fn.endswith('.bclyt') or '_bg' in fn or '_info' in fn:
                    continue
                with open(os.path.join(bd, fn), 'rb') as f:
                    L = read_layout(f.read())
                src = '%s:%s/%s' % (os.path.basename(tree.rstrip('\\/')), arc, fn)
                for ln in group_lines(L['panes']):
                    ps = ln['panes']
                    for k, p in enumerate(ps):
                        if not p['xform_ok'] or p['fsx'] <= 0:
                            continue
                        t = p['text']
                        if any(0xE000 <= ord(c) <= 0xF8FF for c in t):
                            continue                      # button icons: their own widths, not typed text
                        if k < len(ps) - 1:
                            if t.endswith('\n') or '\n' in t:
                                continue
                            key = ('A', t, round(p['fsx'], 3), round(p['cs'], 4), round(p['w'], 3))
                            if key not in seen_keys:      # identical rows in both manuals count once
                                seen_keys.add(key)
                                rows.append(('A', t, p['fsx'], p['cs'], p['w'], src))
                        else:
                            t2 = t.rstrip('\n')
                            if len(t2) > 8 and '\n' not in t2 and abs(p['cs']) > 1e-3 and abs(p['cs'] - 2.0) > 1e-3 \
                                    and abs(p['cs'] + 1.0) > 1e-3 and p['h'] <= p['fsy'] * 2.05:
                                key = ('B', t2, round(p['fsx'], 3), round(p['cs'], 4), round(p['w'], 3))
                                if key not in seen_keys:
                                    seen_keys.add(key)
                                    rows.append(('B', t2, p['fsx'], p['cs'], p['w'], src))
    return rows


def _design(rows, chars):
    import numpy as np
    idx = {c: j for j, c in enumerate(chars)}
    A = np.zeros((len(rows), len(chars)))
    y = np.zeros(len(rows))
    wt = np.zeros(len(rows))
    fs = np.zeros(len(rows))
    for i, (kind, t, fsx, cs, w, src) in enumerate(rows):
        t = t.rstrip('\n')
        for c in t:
            A[i, idx[c]] += 1
        y[i] = (w - fsx - len(t) * cs) / fsx
        wt[i] = 3.0 if kind == 'A' else 1.0
        fs[i] = fsx
    return A, y, wt, fs


def solve_table(rows, lam=0.1):
    """Ridge-regularised weighted LS (rows A weight 3, B weight 1) toward a scaled Arial prior (only matters for
    directions the data cannot determine). Returns dict char -> em."""
    import numpy as np
    chars = sorted({c for r in rows for c in r[1].rstrip('\n')})
    A, y, wt, fs = _design(rows, chars)
    prior = _arial_prior()
    p0 = np.array([prior(c) for c in chars])
    isA = np.array([r[0] == 'A' for r in rows])
    # global scale of the prior from the exact rows
    pa = A[isA] @ p0
    s = float((pa * y[isA]).sum() / (pa * pa).sum())
    x0 = p0 * s
    W2 = wt ** 2
    M = A.T @ (A * W2[:, None]) + lam * np.eye(len(chars))
    rhs = A.T @ (W2 * y) + lam * x0
    x = np.linalg.solve(M, rhs)
    return {c: float(v) for c, v in zip(chars, x)}, s


def make_table(rows, lam=0.1, prune_px=3.0):
    """Fit; then drop the B rows (justified-line rows) that the first fit misses by more than prune_px (lines the editor could
    not justify because it hit the character-spacing clamp, which differs per page) and refit.  A rows are never dropped.
    Returns em, fallback, prior_scale, kept_rows."""
    em, s = solve_table(rows, lam)
    tab0 = _table_from(em, rows)
    keep = [r for r, e in zip(rows, row_errors(rows, tab0)) if r[0] == 'A' or abs(e[0]) <= prune_px]
    if len(keep) < len(rows):
        em, s = solve_table(keep, lam)
    rows = keep
    byclass = collections.defaultdict(list)
    for c, v in em.items():
        byclass[char_class(c)].append(v)
    allv = [v for v in em.values()]
    fb = {k: (statistics_median(byclass[k]) if byclass[k] else statistics_median(allv))
          for k in ('space', 'digit', 'upper', 'lower', 'punct', 'other')}
    fb['other'] = max(fb['other'], 1.0)          # unknown non-Latin glyphs: one full em, wide on purpose
    return em, fb, s, rows


EST_RANGES = [(32, 127), (0xA0, 0x100), (0x2010, 0x2027), (0x2030, 0x2040), (0x20AC, 0x20AD), (0x2122, 0x2123)]


def make_estimates(em, s):
    """Width estimate (em) for every printable character the manuals never show, from the scaled Arial advance times a safety
    factor: the factor is the 95th percentile of fit/scaled-Arial over the seen ASCII characters (at least 1.05), so the
    estimate is above the fitted value for 95% of the characters we can check.  Returns est dict, factor, ratio list."""
    prior = _arial_prior()
    ratios = sorted(em[c] / (s * prior(c)) for c in em if c.isascii() and c.isprintable() and prior(c) > 0)
    factor = max(1.05, ratios[int(0.95 * (len(ratios) - 1))])
    est = {}
    for lo, hi in EST_RANGES:
        for cp in range(lo, hi):
            c = chr(cp)
            if c in em or not c.isprintable() or prior(c) <= 0:
                continue
            est[c] = round(s * prior(c) * factor, 5)
    return est, factor, ratios


def _table_from(em, rows):
    byclass = collections.defaultdict(list)
    for c, v in em.items():
        byclass[char_class(c)].append(v)
    allv = list(em.values())
    fb = {k: (statistics_median(byclass[k]) if byclass[k] else statistics_median(allv))
          for k in ('space', 'digit', 'upper', 'lower', 'punct', 'other')}
    fb['other'] = max(fb['other'], 1.0)
    return WidthTable(em, fb, set(em))


def statistics_median(v):
    v = sorted(v)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0


def row_errors(rows, table):
    """px error of the table on rows: predicted - observed pane width, per row."""
    out = []
    for kind, t, fsx, cs, w, src in rows:
        t = t.rstrip('\n')
        pred = fsx + table.width(t, fsx, cs)
        out.append((pred - w, kind, t))
    return out


def cmd_fitwidths(trees, out, arcs, seed=20261028):
    rows = collect_rows(trees, arcs)
    nA = sum(1 for r in rows if r[0] == 'A')
    nB = len(rows) - nA
    print('fit rows after de-duplication (identical rows in both manuals counted once), icon glyphs excluded: %d' % len(rows))
    print('  A = pane with a right neighbour on its line (exact equation): %d;  B = last pane of a justified line: %d' % (nA, nB))
    rng = random.Random(seed)
    order = list(range(len(rows)))
    rng.shuffle(order)
    ho = set(order[:len(rows) // 5])
    train = [r for i, r in enumerate(rows) if i not in ho]
    test = [r for i, r in enumerate(rows) if i in ho]
    em_t, fb_t, _, kept_t = make_table(train)
    seen_t = {c for r in kept_t for c in r[1].rstrip('\n')}
    tab_t = WidthTable(em_t, fb_t, seen_t)
    ef = row_errors(train, tab_t)
    et = row_errors(test, tab_t)

    def stat(errs, label, sel=lambda e: True):
        v = [abs(e[0]) for e in errs if sel(e)]
        if not v:
            print('  %-58s n=0' % label)
            return None
        print('  %-58s n=%-4d mean %.3f px  median %.3f  p95 %.3f  max %.3f' % (
            label, len(v), sum(v) / len(v), statistics_median(v), sorted(v)[int(0.95 * (len(v) - 1))], max(v)))
        return sum(v) / len(v), max(v)

    print('split: %d train / %d held-out (20%%, random.Random(%d)); B rows the first fit misses by >3 px are dropped from '
          'training (%d of %d train rows dropped: lines that hit the per-page character-spacing clamp)' % (
              len(train), len(test), seed, len(train) - len(kept_t), len(train)))
    s_fit = stat(ef, 'TRAIN rows, all (incl. dropped)')
    kept_ids = set(map(id, kept_t))
    ef_kept = [e for r, e in zip(train, ef) if id(r) in kept_ids]
    s_fit_kept = stat(ef_kept, 'train rows kept in the fit (the fit set proper)')
    stat([e for e in ef_kept if e[1] == 'A'], '  of which A rows')
    stat([e for e in ef_kept if e[1] == 'B'], '  of which B rows')
    s_ho = stat(et, 'HELD-OUT, all rows (nothing excluded)')
    stat([e for e in et if e[1] == 'A'], '  held-out A rows')
    stat([e for e in et if e[1] == 'B'], '  held-out B rows')
    s_ho_kept = stat([e for e in et if e[1] == 'A' or abs(e[0]) <= 3.0], 'held-out, excluding B rows off by >3 px (clamped lines)')
    stat(et, 'held-out rows whose chars are all in train', lambda e: all(c in seen_t for c in e[2]))
    stat(et, 'held-out rows with a char never seen in train', lambda e: not all(c in seen_t for c in e[2]))
    em, fb, s, kept = make_table(rows)
    seen = sorted({c for r in kept for c in r[1].rstrip('\n')})
    tab = WidthTable(em, fb, seen)
    ef2 = row_errors(kept, tab)
    print('final table fitted on all %d rows (%d kept after the >3 px B-row drop, %d dropped):' % (len(rows), len(kept), len(rows) - len(kept)))
    s_final = stat(ef2, 'kept rows (in-sample)')
    stat([e for e in ef2 if e[1] == 'A'], '  A rows')
    stat([e for e in ef2 if e[1] == 'B'], '  B rows')
    ascii_all = [chr(i) for i in range(32, 127)]
    unseen_ascii = [c for c in ascii_all if c not in seen]
    est, factor, ratios = make_estimates(em, s)
    tab = WidthTable(em, fb, seen, est)
    print('printable ASCII never seen in the kept data (%d): %s' % (len(unseen_ascii), ''.join(unseen_ascii)))
    print('  these are ESTIMATED, not fitted: scaled Arial advance (x%.4f) times a safety factor %.3f (95th percentile of fit/scaled-Arial '
          'over the %d seen printable ASCII chars; min %.3f max %.3f)' % (s, factor, len(ratios), ratios[0], ratios[-1]))
    print('  estimates (em / px at %.2f): ' % REF_FS + ' '.join('%s=%.3f/%.1f' % (c, tab.adv(c), tab.adv(c) * REF_FS) for c in unseen_ascii))
    print('  %d further printable Latin-1 / punctuation characters get the same kind of estimate; anything else uses the class value '
          '(other = %.2f em, non-Latin glyphs, deliberately wide)' % (len(est) - len(unseen_ascii), fb['other']))
    prior = _arial_prior()
    res = {c: em[c] - s * prior(c) for c in ascii_all if c in em}
    big = sorted(res.items(), key=lambda kv: -abs(kv[1]))[:6]
    print('prior (used only where the data cannot decide): Arial advance x %.4f; largest |fit - scaled Arial| in em: %s'
          % (s, ', '.join('%r %+.3f' % kv for kv in big)))
    ok = s_fit_kept and s_ho and s_fit_kept[0] < 3 and s_ho[0] < 3
    verdict = ('GOOD: mean error %.2f px on the fit set and %.2f px on the held-out set (limit 3 px)' % (s_fit_kept[0], s_ho[0])) if ok \
        else 'POOR (mean error over 3 px)'
    print('verdict:', verdict)
    data = dict(
        note='advance widths in em of the txt1 font size x (multiply by fsx; px at %.2f in px16_67). Fitted by '
             'filler.py fitwidths; pane width model w = fsx + sum(adv) + n*charspace.' % REF_FS,
        ref_fs=REF_FS, rows=dict(total=len(rows), A=nA, B=nB, kept=len(kept)),
        stats=dict(fit_mean_px=s_fit_kept[0], fit_max_px=s_fit_kept[1], heldout_mean_px=s_ho[0], heldout_max_px=s_ho[1],
                   heldout_mean_px_without_clamped=s_ho_kept[0], final_in_sample_mean_px=s_final[0], verdict=verdict),
        em={c: round(v, 5) for c, v in sorted(em.items())},
        px16_67={c: round(v * REF_FS, 3) for c, v in sorted(em.items())},
        fallback_em={k: round(v, 5) for k, v in fb.items()},
        est_em=est, est_safety_factor=round(factor, 4), est_prior_scale=round(s, 4),
        seen=''.join(seen), unseen_ascii=''.join(unseen_ascii))
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print('saved', out)
    return data


# =====================================================================================================
# text -> lines
# =====================================================================================================
def parse_textfile(raw):
    """-> list of units (kind, text): kind 'p' paragraph (lines joined with a space) or 'h' heading ('## ' prefix)."""
    text = raw.replace('\r\n', '\n').replace('\r', '\n')
    if text.startswith('\ufeff'):
        text = text[1:]
    units = []
    cur = []

    def flush():
        if cur:
            units.append(('p', ' '.join(cur)))
            cur.clear()

    for ln in text.split('\n'):
        s = ln.strip()
        if not s:
            flush()
        elif s.startswith('## '):
            flush()
            units.append(('h', s[3:].strip()))
        else:
            cur.append(s)
    flush()
    for k, t in units:
        if '\x00' in t:
            raise FillError('text contains U+0000')
    if not units:
        raise FillError('the text file contains no text (empty or only blank lines); refusing to blank the whole page; nothing changed')
    return units


def wrap(text, table, fsx, max_text):
    """Greedy wrap by words; a word wider than max_text is split by characters."""
    lines = []
    cur = ''
    for word in text.split():
        cand = word if not cur else cur + ' ' + word
        if table.width(cand, fsx) <= max_text:
            cur = cand
            continue
        if cur:
            lines.append(cur)
            cur = ''
        if table.width(word, fsx) <= max_text:
            cur = word
            continue
        piece = ''
        for ch in word:
            if piece and table.width(piece + ch, fsx) > max_text:
                lines.append(piece)
                piece = ch
            else:
                piece += ch
        cur = piece
    if cur:
        lines.append(cur)
    return lines


def plan_fill(L, units, table, justify=True, margin=24.0, gap=None, max_text=None, force_wide=False):
    """Compute the new page: list of dict(text, dy, ax, heading, para, last_in_para, cs, carrier)."""
    P = layout_params(L)
    fsx, step = P['fsx'], P['step']
    gap = P['para_gap'] if gap is None else gap
    mt = P['max_text'] if max_text is None else max_text
    if mt <= 0:
        raise FillError('text width %.2f <= 0' % mt)
    if mt > P['max_text'] + 0.01 and not force_wide:
        raise FillError('--max-width %g is wider than this layout allows (%.1f px = the pane box %.1f minus one em of padding); '
                        'lines that wide run out of their panes and past the screen edge. Use --force-wide to override; nothing changed'
                        % (mt, P['max_text'], P['box']))
    carriers = [ln['panes'][0] for ln in P['lines']]
    if any(not p['xform_ok'] for p in carriers):
        raise FillError('a carrier pane (or a parent) has rotation/scale; not supported')
    out = []
    dy = P['first_dy']
    prev_heading = None
    for ui, (kind, text) in enumerate(units):
        ls = wrap(text, table, fsx, mt)
        if not ls:
            continue
        if out:
            dy += gap if prev_heading is not True else step
        for k, s in enumerate(ls):
            if k:
                dy += step
            last = k == len(ls) - 1
            cs = 0.0
            unfit = table.unfitted(s)
            # justified like the originals: the editor tuned the character spacing (0..2 px) so a non-last line fills the box;
            # the last line of a paragraph, a heading, a one-character line and any line with an estimated-width character stay at 0
            if justify and not last and len(s) > 1 and kind != 'h' and not unfit:
                natural = table.width(s, fsx)
                cs = max(0.0, min(2.0, (mt - natural) / len(s)))
            out.append(dict(text=s, dy=dy, ax=P['left'], heading=(kind == 'h'), para=ui, last_in_para=last, cs=cs,
                            unfitted=unfit, x1=P['left'] + table.width(s, fsx, cs)))
        prev_heading = (kind == 'h')
        # step to the line after the last one is added on the next unit via gap/step
    # (gap/step is applied BEFORE a unit's first line, relative to the previous unit's last line)
    return P, carriers, out


def sibling_top(path):
    """Pages are split over several layouts (Page_016_large_0, _1, ...) that are drawn on top of each other in the same page
    coordinates.  Returns (y, layout file name) of the highest content (text line or bullet-size picture; full-width bars are
    ignored) in the layouts of the same page and size whose number is HIGHER than this one, or None."""
    d, fn = os.path.split(path)
    m = re.match(r'(Page_\d+_[a-z]+_)(\d+)\.bclyt$', fn)
    if not m:
        return None
    best = None
    for other in sorted(os.listdir(d)):
        mo = re.match(r'(Page_\d+_[a-z]+_)(\d+)\.bclyt$', other)
        if not mo or mo.group(1) != m.group(1) or int(mo.group(2)) <= int(m.group(2)):
            continue
        with open(os.path.join(d, other), 'rb') as f:
            L = read_layout(f.read())
        ys = [p['dy'] for p in L['panes'] if p['text']] + [q['dy'] for q in L['pics'] if q['w'] < 0.9 * L['W']]
        if ys and (best is None or min(ys) < best[0]):
            best = (min(ys), other)
    return best


def bottom_limit(L, margin=24.0, sibling=None):
    """Lowest y a text line may end at: the smallest of (a) layout height minus `margin`, (b) 8 px above a full-width
    bar that touches the page bottom (the footer; Page_013 has one at y=860, 40 high; the gap the original text keeps), (c) the
    top of the next layout of the same page (`sibling` = (y, name) from sibling_top), whose text would be overdrawn."""
    limit = L['H'] - margin
    why = 'the layout height %g minus the %g px margin' % (L['H'], margin)
    bars = [q['dy'] for q in L['pics'] if q['w'] >= 0.9 * L['W'] and q['dy'] + q['h'] >= L['H'] - 2]
    if bars and min(bars) - 8 < limit:
        limit = min(bars) - 8
        why = 'the footer bar at y=%g minus 8 px' % min(bars)
    if sibling is not None and sibling[0] < limit:
        limit = sibling[0]
        why = 'the start of the next layout of this page (%s begins at y=%g)' % (sibling[1], sibling[0])
    return limit, why


PIC_MARGIN = 4.0     # px kept clear above and below a picture


def _hits(x0, x1, y0, y1, q):
    """does a text rectangle touch picture q?  x strictly (a bullet beside the text column does not count), y with a 4 px margin"""
    return (q['vis'] and q['w'] > 0 and q['h'] > 0 and x0 < q['ax'] + q['w'] - 0.5 and x1 > q['ax'] + 0.5
            and y0 < q['dy'] + q['h'] + PIC_MARGIN and y1 > q['dy'] - PIC_MARGIN)


def attached_pictures(L, P, table):
    """names (index) of pictures that the ORIGINAL text lines touch: bullets/labels/frames drawn under the old lines.  They do not move
    with new text (like the bullets) and are only ignored when the caller asks (--ignore-attached-pictures)."""
    att = set()
    for ln in P['lines']:
        x0 = ln['panes'][0]['ax']
        x1 = max(p['ax'] + table.width(p['text'], p['fsx'], p['cs']) for p in ln['panes'])
        for k, q in enumerate(L['pics']):
            if _hits(x0, x1, ln['dy'], ln['dy'] + P['fsy'], q):
                att.add(k)
    return att


def check_pictures(L, P, planned, table, ignore_attached=False):
    """Refuse when a laid-out line touches a picture of THIS layout (pic1 / wnd1: screenshots, frames, bars).  No flowing around them."""
    skip = attached_pictures(L, P, table) if ignore_attached else set()
    for n, pl in enumerate(planned):
        hit = [q for k, q in enumerate(L['pics']) if k not in skip and _hits(pl['ax'], pl['x1'], pl['dy'], pl['dy'] + P['fsy'], q)]
        if hit:
            q = hit[0]
            more = '' if len(hit) == 1 else ' (and %s)' % ', '.join(h['name'] for h in hit[1:4])
            raise FillError('line %d (%s, y=%.0f..%.0f, x=%.0f..%.0f) would be drawn over %s %s%s of this layout (x=%.0f..%.0f, y=%.0f..%.0f, '
                            '%g px clear margin); pictures are not flowed around; shorten the text or fill another layout; nothing changed'
                            % (n + 1, json.dumps(pl['text'][:40], ensure_ascii=False), pl['dy'], pl['dy'] + P['fsy'], pl['ax'], pl['x1'],
                               q['kind'], q['name'], more, q['ax'], q['ax'] + q['w'], q['dy'], q['dy'] + q['h'], PIC_MARGIN))


def check_plan(L, P, carriers, planned, margin, sibling=None, table=None, ignore_attached=False):
    n = len(planned)
    if n > len(carriers):
        raise FillError('the new text needs %d lines but the layout has only %d carrier panes (lines); nothing changed'
                        % (n, len(carriers)))
    if planned:
        bottom = planned[-1]['dy'] + P['fsy']
        limit, why = bottom_limit(L, margin, sibling)
        if bottom > limit + 1e-6:
            raise FillError('the last line would end at y=%.1f, past %s (= %.1f); %d lines; nothing changed'
                            % (bottom, why, limit, n))
    if table is not None:
        check_pictures(L, P, planned, table, ignore_attached)
    for pl in planned:
        if pl['heading'] and P['heading_color'] is None:
            pl['heading_fallback'] = True


def _patch_header(b, sec, x=None, y=None, w=None, h=None, color=None, cs=None):
    b = bytearray(b)
    if x is not None:
        struct.pack_into('<f', b, sec + 0x24, x)
    if y is not None:
        struct.pack_into('<f', b, sec + 0x28, y)
    if w is not None:
        struct.pack_into('<f', b, sec + 0x44, w)
    if h is not None:
        struct.pack_into('<f', b, sec + 0x48, h)
    if color is not None:
        b[sec + 0x5C:sec + 0x64] = color
    if cs is not None:
        struct.pack_into('<f', b, sec + 0x6C, cs)
    return bytes(b)


def apply_fill(b, L, P, carriers, planned):
    """-> new layout bytes. Every used carrier: text, absolute x/y (local = abs - the carrier's actual parent), w stretched
    to the right edge, h = font height, colour normal or heading, charspace; every other non-empty pane blanked."""
    used = {}
    for pl, cp in zip(planned, carriers):
        used[cp['i']] = pl
    out = b
    for p in L['panes']:
        pl = used.get(p['i'])
        if pl is None:
            if p['text'] != '':
                out = E.set_text(out, p['i'], '')
            continue
        out = E.set_text(out, p['i'], pl['text'])
        sec = E.txt_list(out)[p['i']]['section']
        color = P['heading_color'] if (pl['heading'] and P['heading_color'] is not None) else P['color']
        ax = pl['ax']
        ay = -pl['dy']
        out = _patch_header(out, sec, x=ax - p['par'][0], y=ay - p['par'][1], w=P['right'] - ax, h=P['fsy'],
                            color=color, cs=pl['cs'])
    return out


def fill_layout(b, units, table, **kw):
    L = read_layout(b)
    margin = kw.get('margin', 24.0)
    P, carriers, planned = plan_fill(L, units, table, justify=kw.get('justify', True), margin=margin,
                                     gap=kw.get('gap'), max_text=kw.get('max_text'), force_wide=kw.get('force_wide', False))
    check_plan(L, P, carriers, planned, margin, kw.get('sibling'), table, kw.get('ignore_attached', False))
    new = apply_fill(b, L, P, carriers, planned)
    return new, P, carriers, planned


# =====================================================================================================
# CLI helpers
# =====================================================================================================
def resolve_layout(tree, rel):
    arcs = os.path.join(tree, 'arcs')
    cand = rel.replace('/', os.sep)
    for c in (os.path.join(arcs, cand), cand):
        if os.path.isfile(c):
            return c
    name = os.path.basename(cand)
    if not name.lower().endswith('.bclyt'):
        name += '.bclyt'
    hits = []
    for arc in sorted(os.listdir(arcs)):
        p = os.path.join(arcs, arc, 'blyt', name)
        if os.path.isfile(p):
            hits.append(p)
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise SystemExit('layout %r not found under %s' % (rel, arcs))
    large = [h for h in hits if '_large' in h]
    if len(large) == 1:
        return large[0]
    raise SystemExit('layout %r is ambiguous: %s' % (rel, hits))


def cmd_geom(tree, rel):
    path = resolve_layout(tree, rel)
    with open(path, 'rb') as f:
        b = f.read()
    L = read_layout(b)
    print('layout %s' % path)
    print('page %gx%g, %d txt1 panes (%d non-empty), %d pic1 panes' % (
        L['W'], L['H'], len(L['panes']), sum(1 for p in L['panes'] if p['text']), len(L['pics'])))
    print('%3s %-12s %9s %9s %8s %5s %5s %5s %s  text' % ('idx', 'name', 'abs_x', 'abs_y', 'w', 'h', 'fs', 'cs', 'color'))
    for p in L['panes']:
        print('%3d %-12s %9.2f %9.2f %8.2f %5.1f %5.2f %5.2f %s  %s%s' % (
            p['i'], p['name'], p['ax'], p['ay'], p['w'], p['h'], p['fsx'], p['cs'], p['color'][:4].hex(),
            json.dumps(p['text'], ensure_ascii=False), '' if p['xform_ok'] else '  [ROT/SCALE]'))
    lines = group_lines(L['panes'])
    print('\nLINES (grouped by absolute y within 1 px): %d' % len(lines))
    print('%4s %8s  %-12s %s' % ('line', 'y_down', 'carrier', 'highlight / further panes (idx name)'))
    for k, ln in enumerate(lines):
        c = ln['panes'][0]
        print('%4d %8.2f  %3d %-9s %s   %s' % (k, ln['dy'], c['i'], c['name'],
                                               ' '.join('%d:%s' % (p['i'], p['name']) for p in ln['panes'][1:]) or '-',
                                               json.dumps(''.join(p['text'] for p in ln['panes']), ensure_ascii=False)))
    P = layout_params(L)
    print('\nparams: font %.2fx%.2f, line step %g, paragraph gap %g, left margin %.2f, right edge %.2f, box %.2f, '
          'max rendered text width (box - fs) %.2f, first line y %.2f, normal colour %s, highlight colour %s (%s)' % (
              P['fsx'], P['fsy'], P['step'], P['para_gap'], P['left'], P['right'], P['box'], P['max_text'], P['first_dy'],
              P['color'][:4].hex(), P['heading_color'][:4].hex() if P['heading_color'] else None, P['heading_pane']))
    if L['pics']:
        print('pic1 panes: ' + ', '.join('%s@(%.1f,%.1f) %gx%g' % (q['name'], q['ax'], q['dy'], q['w'], q['h']) for q in L['pics']))
    return L, lines


def unfitted_report(planned):
    """-> list of (char, first line text) for characters whose width is estimated, in order of first use"""
    seen = {}
    for pl in planned:
        for c in pl.get('unfitted', []):
            seen.setdefault(c, pl['text'])
    return seen


def cmd_fill(tree, rel, textfile, table_path, justify, margin, gap, max_text, dry, force_wide=False, ignore_attached=False):
    path = resolve_layout(tree, rel)
    with open(path, 'rb') as f:
        b = f.read()
    try:
        with open(textfile, 'rb') as f:
            raw = f.read().decode('utf-8')
        units = parse_textfile(raw)
        table = WidthTable.load(table_path)
        new, P, carriers, planned = fill_layout(b, units, table, justify=justify, margin=margin, gap=gap, max_text=max_text,
                                                sibling=sibling_top(path), force_wide=force_wide, ignore_attached=ignore_attached)
    except (FillError, UnicodeDecodeError, OSError) as e:
        print('ERROR: %s' % e)
        return 1
    print('%s: %d lines laid out into %d carrier panes; layout %d -> %d bytes' % (path, len(planned), len(carriers), len(b), len(new)))
    for pl, cp in zip(planned, carriers):
        print('  pane %3d %-11s y=%7.2f x=%6.2f cs=%.2f %s%s' % (cp['i'], cp['name'], pl['dy'], pl['ax'], pl['cs'],
                                                              '[heading] ' if pl['heading'] else '', json.dumps(pl['text'], ensure_ascii=False)))
    un = unfitted_report(planned)
    if un:
        print('WARNING: %d character(s) in this text are not in the fitted width table, their widths are ESTIMATES (scaled Arial x safety '
              'factor, or 1 em for non-Latin): %s' % (len(un), ' '.join('%s(U+%04X)' % (c, ord(c)) for c in un)))
        for c, t in un.items():
            print('  %s first used in line: %s' % (c, json.dumps(t, ensure_ascii=False)))
        print('  those lines are not justified; check them in preview.py (drawn in purple) and on the console.')
    if dry:
        print('dry run: nothing written')
        return 0
    tmp = path + '.filltmp'
    with open(tmp, 'wb') as f:
        f.write(new)
    os.replace(tmp, path)
    print('written', path)
    return 0


def main(argv):
    a = argv[1:]
    if not a:
        print(__doc__)
        return 2
    cmd, rest = a[0], a[1:]

    def opt(name, default=None, conv=str):
        if name in rest:
            i = rest.index(name)
            v = rest[i + 1]
            del rest[i:i + 2]
            return conv(v)
        return default

    def flag(name):
        if name in rest:
            rest.remove(name)
            return True
        return False

    if cmd == 'geom' and len(rest) == 2:
        cmd_geom(*rest)
        return 0
    if cmd == 'fitwidths':
        out = opt('--out', DEFAULT_TABLE)
        arcs = tuple(opt('--arcs', 'large,small').split(','))
        if not rest:
            print(__doc__)
            return 2
        cmd_fitwidths([os.path.abspath(t) for t in rest], out, arcs)
        return 0
    if cmd == 'fill':
        table = opt('--table', DEFAULT_TABLE)
        margin = opt('--margin', 24.0, float)
        gap = opt('--gap', None, float)
        mw = opt('--max-width', None, float)
        flag('--justify')                      # kept for old command lines: justification is now the default
        justify = not flag('--ragged')
        force_wide = flag('--force-wide')
        ignore_att = flag('--ignore-attached-pictures')
        dry = flag('--dry-run')
        if len(rest) != 3:
            print(__doc__)
            return 2
        return cmd_fill(rest[0], rest[1], rest[2], table, justify, margin, gap, mw, dry, force_wide, ignore_att)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
