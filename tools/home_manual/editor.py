#!/usr/bin/env python3
"""editor: in-place paragraph editor for the 3DS eManual (gameplay pages hold screenshots and must not be refilled).

  editor.py dump  <treedir> <large|small> <outdir>              one text file per layout, paragraph per line, highlight words as [[word]]
  editor.py rules <dumpdir> <rulesfile> <outdir> [--allow-delete]  `old => new` replacements over the dumps (case sensitive, in file order;
                                                                  an empty replacement is refused unless --allow-delete; ` @Page_001_large_0` restricts, ` @!Page_..` excludes, `\\@` is a literal @)
  editor.py apply <treedir> <size> <dumpdir> [--grow N] [--all-or-nothing] [--report FILE]   exit 2 on DOES_NOT_FIT, NEEDS_PANES, BAD_TEXT, SKIPPED_STALE, BAD_MARKUP
  editor.py check <treedir> <size> [--baseline <treedir>]       lines wider than the box, text outside the page, text over pictures
  editor.py wrapcheck <treedir> <size>                           re-wrap every UNCHANGED paragraph with the width table and compare line counts

Model (measured on both source manuals)
  * A layout is a stack of LINES (filler.group_lines); a line is one carrier pane plus one extra pane per highlighted run.
    A paragraph is a run of lines.  Break rule: the gap to the next line is more than 1.15 line steps (notes pages use 1.4), OR the line's last pane ends in a blank
    line ("\\n\\n"), OR the font size changes, OR the left margin moves by more than 4 px.
  * Highlight = a pane whose colour differs from the paragraph's own base colour (most characters).  Marker in the dumps: [[ ]] ('*' occurs in the
    manuals, '[' does not).  A highlight run that continues over a line break is one run.
  * Lines are joined with a single space, except after a hyphen that sits between two letters (Fast-/Forward, cross-/examination): joined without.
  * Edits keep the paragraph's own line slots (same y, same left x, same right edge), rewrite only from the line that holds the first change until a
    new break lands where the old one was, justify with character spacing 0..1 like the originals, last line ragged.
"""
import collections
import hashlib
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emtool as E  # noqa: E402
import filler as F  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ML, MR = '[[', ']]'
PUA = lambda c: 0xE000 <= ord(c) <= 0xF8FF  # noqa: E731
WIDE_TOL = 3.0          # px a line may exceed its limit by (width table error)
BREAK_GAP = 1.15        # a gap above this many line steps ends a paragraph (not 1.5: the notes pages use step+8 = 1.4 steps)
SLACK = 1.5            # px of tolerance when deciding where a line breaks (the width table is good to about 0.4 px, worst 2.7)
CS_MAX = 2.0            # justification spacing 0..2 px: the originals use up to 2.0 (790 of 3,371 panes are above 1.05), +-1 is not enough; the filler uses the same


# =====================================================================================================
# width table with measured private-use glyphs
# =====================================================================================================
class EdTable(F.WidthTable):
    def __init__(self, base, pua):
        super().__init__(base.em, base.fallback, base.seen, base.est)
        self.pua = pua
        self.pua_default = max(pua.values()) if pua else 1.2     # a button glyph that no pane in the manuals shows alone: widest measured one

    def adv(self, c):
        v = self.pua.get(c)
        if v is None and PUA(c):
            return self.pua_default
        return v if v is not None else super().adv(c)

    def unfitted(self, text):
        out = []
        for c in text:
            if c != '\n' and c not in self.em and c not in self.pua and c not in out:
                out.append(c)
        return out


def measure_pua(trees, base):
    """em advance of the button glyphs, by least squares over the panes that have a right neighbour (w = fs + sum(adv) + n*cs) of every layout."""
    import numpy as np
    rows = []
    for tree in trees:
        arcdir = os.path.join(tree, 'arcs')
        for arc in sorted(os.listdir(arcdir)):
            if not (arc.endswith('_large') or arc.endswith('_small')):
                continue
            bd = os.path.join(arcdir, arc, 'blyt')
            for fn in sorted(os.listdir(bd)):
                if not fn.endswith('.bclyt') or '_bg' in fn or '_info' in fn:
                    continue
                L = F.read_layout(open(os.path.join(bd, fn), 'rb').read())
                for ln in F.group_lines(L['panes']):
                    for p in ln['panes'][:-1]:          # exact rows only: panes with a right neighbour (w = fs + sum(adv) + n*cs)
                        t = p['text']
                        if any(PUA(c) for c in t) and '\n' not in t and p['fsx'] > 0:
                            rows.append((t, p['fsx'], p['cs'], p['w']))
    chars = sorted({c for r in rows for c in r[0] if PUA(c)})
    if not rows:
        return {}, {}
    A = np.zeros((len(rows), len(chars)))
    y = np.zeros(len(rows))
    for i, (t, fs, cs, w) in enumerate(rows):
        for c in t:
            if PUA(c):
                A[i, chars.index(c)] += 1
        known = sum(base.adv(c) for c in t if not PUA(c))
        y[i] = (w - fs - len(t) * cs) / fs - known
    # a row that implies more than 2 em per icon is not an icon advance (one small-text line 'By pressing <icon>, <icon>, and ' implies 3.1 em each)
    keep = [i for i in range(len(rows)) if y[i] / max(1, A[i].sum()) <= 2.0]
    dropped = len(rows) - len(keep)
    A, y = A[keep], y[keep]
    sol0, _, rank, _ = np.linalg.lstsq(A, y, rcond=None)
    prior = float(np.median(sol0))          # the glyph advances are all close; a direction the rows cannot decide falls back to the median
    lam = 1e-3
    sol = np.linalg.solve(A.T @ A + lam * np.eye(len(chars)), A.T @ y + lam * prior * np.ones(len(chars)))
    res = A @ sol - y
    info = dict(rows=len(keep), dropped=dropped, chars=len(chars), rank=int(rank), rms_em=round(float(np.sqrt((res ** 2).mean())), 4))
    return {c: float(v) for c, v in zip(chars, sol)}, info


_table_cache = {}


def get_table(tree):
    if tree not in _table_cache:
        base = F.WidthTable.load()
        pua, info = measure_pua([tree], base)
        _table_cache[tree] = (EdTable(base, pua), info)
    return _table_cache[tree]


# =====================================================================================================
# paragraphs
# =====================================================================================================
def sha8(text):
    return hashlib.sha1(text.encode('utf-8')).hexdigest()[:8]


def layout_files(tree, size):
    bd = os.path.join(tree, 'arcs')
    out = []
    for arc in sorted(os.listdir(bd)):
        if arc.endswith('_' + size):
            d = os.path.join(bd, arc, 'blyt')
            for fn in sorted(os.listdir(d)):
                if re.match(r'Page_\d+_%s_\d+\.bclyt$' % size, fn):
                    out.append((fn[:-6], os.path.join(d, fn)))
    return out


def build_lines(L):
    lines = F.group_lines(L['panes'])
    return lines


def _tail(s):
    return s[len(s.rstrip('\n')):]


ABUT_TOL = 1.0     # px: a pane that continues a line starts exactly where the previous one's text ends (x + w - fs)


def split_chains(lines):
    """A y-line can hold two columns (a button icon pane at the left, the text pane further right).  Panes of one chain abut
    (next.x = x + w - fsx, measured to 0.17 px on 171 of 201 pairs); a pane that does not abut starts a new chain = a new pseudo-line."""
    out = []
    for ln in lines:
        ps = ln['panes']
        cur = [ps[0]]
        chains = []
        for a, c in zip(ps, ps[1:]):
            if abs(c['ax'] - (a['ax'] + a['w'] - a['fsx'])) <= ABUT_TOL:
                cur.append(c)
            else:
                chains.append(cur)
                cur = [c]
        chains.append(cur)
        for ch in chains:
            out.append(dict(dy=ln['dy'], panes=ch, left=ch[0]['ax'], right=ch[-1]['ax'] + ch[-1]['w'], tail=_tail(ch[-1]['text']),
                            fsx=ch[0]['fsx'], fsy=ch[0]['fsy'], columns=len(chains)))
    return out


def parse_layout(b, table):
    """-> dict(L, P, paras, warn).  Paragraph rule: a chain (pseudo-line) continues the open paragraph of its column (left margin within
    4 px) when the gap is at most 1.15 line steps, the previous line did not end in a blank line, and the font size is the same."""
    L = F.read_layout(b)
    lines = F.group_lines(L['panes'])
    res = dict(L=L, P=None, paras=[], warn=collections.Counter(), examples=collections.defaultdict(list))
    if not lines:
        return res
    P = F.layout_params(L)
    res['P'] = P
    step = P['step']
    chains = split_chains(lines)
    res['multi_column_lines'] = sum(1 for c in chains if c['columns'] > 1) // 1
    if res['multi_column_lines']:
        res['warn']['y-lines split into several columns (icon + text), %d chains' % res['multi_column_lines']] += 1
    groups = []
    last_in_col = []          # (left, group) of the most recent line of every column
    for c in chains:
        cand = None
        for g in reversed(groups):
            if abs(g[-1]['left'] - c['left']) <= 4.0 and g[-1]['dy'] < c['dy'] + 0.5 * step:
                cand = g
                break
        join = False
        if cand is not None:
            a = cand[-1]
            gap = c['dy'] - a['dy']
            r_nl = len(a['tail']) >= 2
            r_gap = gap > BREAK_GAP * step
            r_font = abs(a['fsy'] - c['fsy']) > 0.5 or abs(a['fsx'] - c['fsx']) > 0.5
            r_same_row = gap < 0.5 * step
            join = not (r_nl or r_gap or r_font or r_same_row)
            if r_nl != r_gap and (r_nl or gap <= 1.5 * step):
                if r_nl and not r_gap:
                    res['warn']['blank-line ending but gap only %.0f%% of a step' % (100 * gap / step)] += 1
                elif r_gap and not r_nl and gap < 1.9 * step:
                    res['warn']['gap %.2f steps without a blank-line ending' % (gap / step)] += 1
            if 0.5 * step <= gap < 0.9 * step:
                res['warn']['tight gap (0.5-0.9 step): stacked lines kept in one paragraph'] += 1
            elif BREAK_GAP * step < gap <= 1.5 * step:
                res['warn']['gap of 1.15-1.5 steps: paragraph break by gap alone'] += 1
            if r_font and not (r_nl or r_gap):
                res['warn']['paragraph split only by font size change'] += 1
        if join:
            cand.append(c)
        else:
            groups.append([c])
    groups.sort(key=lambda g: (g[0]['dy'], g[0]['left']))
    for n, g in enumerate(groups):
        res['paras'].append(make_para(n, g, L, P, table, res))
    return res


def make_para(n, lns, L, P, table, res):
    # base colour: most characters
    cnt = collections.Counter()
    for ln in lns:
        for p in ln['panes']:
            cnt[p['color']] += len(p['text'].rstrip('\n'))
    base = cnt.most_common(1)[0][0]
    others = [c for c, k in cnt.most_common() if c != base]
    if len(others) > 1:
        res['warn']['paragraph with more than 2 colours'] += 1
    chars = []
    starts, ends, seps = [], [], []
    for j, ln in enumerate(lns):
        if j:
            prev_core = chars
            # separator between lines
            first = ln['panes'][0]['text'].lstrip('\n')
            hy = (len(chars) >= 2 and chars[-1][0] == '-' and chars[-2][0].isalnum() and first[:1].isalnum())
            if hy:
                seps.append(0)
            else:
                hl_sep = chars[-1][1] and (ln['panes'][0]['color'] != base)
                chars.append((' ', hl_sep))
                seps.append(1)
        else:
            seps.append(0)
        starts.append(len(chars))
        for p in ln['panes']:
            core = p['text'].rstrip('\n')
            hl = p['color'] != base
            for c in core:
                chars.append((c, hl))
        ends.append(len(chars))
    # ends[j] / starts[j+1] already consistent: the separator char sits between ends[j] and starts[j+1]
    pool = [p for ln in lns for p in ln['panes']]
    hlcol = others[0] if others else None
    para = dict(n=n, lines=lns, chars=chars, starts=starts, ends=ends, seps=seps, base=base, hlcol=hlcol, pool=pool,
                y=lns[0]['dy'], tail=lns[-1]['tail'])
    para['text'] = render(chars)
    para['hash'] = sha8(para['text'])
    return para


def render(chars):
    out = []
    on = False
    for c, hl in chars:
        if hl and not on:
            out.append(ML)
            on = True
        elif not hl and on:
            out.append(MR)
            on = False
        out.append(c)
    if on:
        out.append(MR)
    return ''.join(out)


def parse_marked(text):
    chars = []
    on = False
    i = 0
    while i < len(text):
        if text.startswith(ML, i):
            if on:
                raise ValueError('nested %s in %r' % (ML, text[:60]))
            on = True
            i += len(ML)
        elif text.startswith(MR, i):
            if not on:
                raise ValueError('unmatched %s in %r' % (MR, text[:60]))
            on = False
            i += len(MR)
        else:
            chars.append((text[i], on))
            i += 1
    if on:
        raise ValueError('unclosed %s in %r' % (ML, text[:60]))
    return chars


# =====================================================================================================
# dump
# =====================================================================================================
def para_header(p):
    return '#P%d y=%g lines=%d panes=%d hash=%s' % (p['n'], round(p['y'], 2), len(p['lines']), len(p['pool']), p['hash'])


def cmd_dump(tree, size, outdir):
    table, info = get_table(tree)
    os.makedirs(outdir, exist_ok=True)
    idx = []
    for name, path in layout_files(tree, size):
        b = open(path, 'rb').read()
        r = parse_layout(b, table)
        lines = []
        for p in r['paras']:
            lines.append(para_header(p))
            lines.append(p['text'])
            lines.append('')
        with open(os.path.join(outdir, name + '.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines))
        warn = '; '.join('%s x%d' % kv for kv in sorted(r['warn'].items()))
        idx.append('%-24s paragraphs=%-3d%s' % (name, len(r['paras']), ('  WARN: ' + warn) if warn else ''))
    with open(os.path.join(outdir, '_INDEX.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('# dump of %s (%s); paragraph break = gap > 1.15 line steps OR last pane ends in a blank line OR font size change OR left margin (column) moves > 4 px; panes that do not abut start a new column\n'
                '# highlight words are written %sword%s (the manuals contain "*", so ** is not used); lines are joined with one space, '
                'except after a hyphen between two letters (no space)\n# button glyphs U+E000.. are kept as they are; measured widths: %s\n' % (tree, size, ML, MR, info))
        f.write('\n'.join(idx) + '\n')
    print('dumped %d layouts to %s' % (len(idx), outdir))
    return 0


def read_dump(path):
    """-> list of (n, header dict, text)"""
    raw = open(path, 'r', encoding='utf-8').read().replace('\r\n', '\n').split('\n')
    out = []
    i = 0
    while i < len(raw):
        m = re.match(r'#P(\d+) y=(\S+) lines=(\d+) panes=(\d+) hash=([0-9a-f]{8})$', raw[i])
        if m:
            text = raw[i + 1] if i + 1 < len(raw) else ''
            out.append(dict(n=int(m.group(1)), y=m.group(2), lines=int(m.group(3)), panes=int(m.group(4)), hash=m.group(5), text=text, header=raw[i]))
            i += 2
        else:
            i += 1
    return out


# =====================================================================================================
# rules
# =====================================================================================================
class RuleError(ValueError):
    pass


_LAYOUT = r'Page_\d+_[a-z]+_\d+'
# a trailing layout restriction: ` @Page_004_large_0 Page_005_large_1` (only these) or ` @!Page_004_large_0` (all except these).
# Only text that looks like layout names is taken as a restriction, so a replacement such as `a @ b` or `user@host` is safe;
# write `\@` to get a literal '@' that sits right before something that looks like a layout name.
_RESTRICT = re.compile(r'\s@(!?)(' + _LAYOUT + r'(?:[\s,@]+!?' + _LAYOUT + r')*)\s*$')


def parse_rules(path, allow_delete=False):
    rules = []
    for ln_no, ln in enumerate(open(path, encoding='utf-8').read().replace('\r\n', '\n').split('\n'), 1):
        s = ln.rstrip()
        if not s.strip() or s.lstrip().startswith('#'):
            continue
        only, excl = None, None
        m = _RESTRICT.search(s.replace('\\@', '\x01\x01'))      # same length, so the offsets stay valid
        if m and '=>' in s[:m.start()]:
            names = [x.lstrip('!') for x in re.split(r'[\s,@]+', m.group(2)) if x]
            if m.group(1):
                excl = set(names)
            else:
                only = set(names)
            s = s[:m.start()]
        s = s.replace('\\@', '@')
        if '=>' not in s:
            raise RuleError('rules line %d has no "=>": %r' % (ln_no, ln))
        old, new = s.split('=>', 1)
        old = old.strip()
        new = new.strip()
        word = False
        if old.startswith('\\b'):
            word = True
            old = old[2:]
        if not old:
            raise RuleError('rules line %d: empty pattern' % ln_no)
        if not new and not allow_delete:
            raise RuleError('rules line %d (%s): the replacement is empty or only spaces, which deletes text and leaves stray spaces; '
                            'refused (use --allow-delete if that is really wanted)' % (ln_no, ln.strip()))
        pat = re.escape(old)
        if word:
            pat = r'(?<!\w)' + pat + r'(?!\w)'
        rules.append(dict(old=old, new=new, rx=re.compile(pat), only=only, excl=excl, src=ln.strip(), count=0, paras=0, straddle=0))
    return rules


def apply_rules_to_chars(chars, rule):
    """-> (new chars, list of (old snippet, new snippet, straddles))"""
    plain = ''.join(c for c, _ in chars)
    out = []
    changes = []
    pos = 0
    for m in rule['rx'].finditer(plain):
        a, b = m.span()
        if a < pos:
            continue
        out.extend(chars[pos:a])
        flags = {chars[k][1] for k in range(a, b)}
        hl = chars[a][1]
        out.extend((c, hl) for c in rule['new'])
        ctx0, ctx1 = max(0, a - 14), min(len(plain), b + 14)
        old_s = render(chars[ctx0:ctx1])
        new_s = render(chars[ctx0:a] + [(c, hl) for c in rule['new']] + chars[b:ctx1])
        changes.append((old_s, new_s, len(flags) > 1))
        pos = b
    if not changes:
        return chars, []
    out.extend(chars[pos:])
    return out, changes


def cmd_rules(dumpdir, rulesfile, outdir, allow_delete=False):
    try:
        rules = parse_rules(rulesfile, allow_delete)
    except RuleError as e:
        print('ERROR: %s' % e)
        return 2
    os.makedirs(outdir, exist_ok=True)
    total_changed = 0
    for fn in sorted(os.listdir(dumpdir)):
        if not fn.endswith('.txt') or fn.startswith('_'):
            continue
        layout = fn[:-4]
        paras = read_dump(os.path.join(dumpdir, fn))
        lines = []
        for p in paras:
            chars = parse_marked(p['text'])
            changed = False
            for r in rules:
                if (r['only'] and layout not in r['only']) or (r['excl'] and layout in r['excl']):
                    continue
                new, ch = apply_rules_to_chars(chars, r)
                if ch:
                    changed = True
                    r['paras'] += 1
                    for old_s, new_s, strad in ch:
                        r['count'] += 1
                        r['straddle'] += strad
                        print('%s P%d: %s -> %s%s' % (layout, p['n'], old_s, new_s, '   [match straddles a highlight boundary: the replacement takes the highlight state of the first matched character]' if strad else ''))
                    chars = new
            total_changed += changed
            lines.append(p['header'])
            lines.append(render(chars) if changed else p['text'])
            lines.append('')
        with open(os.path.join(outdir, fn), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines))
    print('\nsummary: %d paragraphs changed' % total_changed)
    for r in rules:
        print('  %-44s %4d replacements in %3d paragraphs%s' % (r['src'], r['count'], r['paras'], ('  (%d straddled a highlight boundary)' % r['straddle']) if r['straddle'] else ''))
    return 0


# =====================================================================================================
# wrapping
# =====================================================================================================
def cum_widths(chars, table, fsx):
    cw = [0.0]
    for c, _ in chars:
        cw.append(cw[-1] + table.adv(c) * fsx)
    return cw


def next_line(chars, cw, s, limit):
    """greedy: -> (end, next_start).  Candidates: before a space; after a hyphen between two letters."""
    n = len(chars)
    best = None
    for e in range(s + 1, n + 1):
        if cw[e] - cw[s] > limit:
            break
        if e == n or chars[e][0] == ' ' or (chars[e - 1][0] == '-' and e - 2 >= s and chars[e - 2][0].isalnum() and chars[e][0].isalnum()):
            best = e
    if best is None:                         # no break opportunity fits: hard split
        e = s + 1
        while e < n and cw[e + 1] - cw[s] <= limit:
            e += 1
        best = min(e, n)
    e = best
    nxt = e
    if e < n and chars[e][0] == ' ':
        while nxt < n and chars[nxt][0] == ' ':
            nxt += 1
    return e, nxt


def wrap_all(chars, table, fsx, limit_for):
    cw = cum_widths(chars, table, fsx)
    out = []
    s = 0
    n = len(chars)
    k = 0
    while s < n:
        e, nxt = next_line(chars, cw, s, limit_for(k))
        out.append((s, e, nxt))
        s = nxt
        k += 1
    return out, cw


def slot_limit(para, j, fsx):
    ln = para['lines'][min(j, len(para['lines']) - 1)]
    return ln['right'] - ln['left'] - fsx + SLACK


def cmd_wrapcheck(tree, size, quiet=False):
    table, _ = get_table(tree)
    tot = same = fewer1 = more = 0
    bad = []
    for name, path in layout_files(tree, size):
        r = parse_layout(open(path, 'rb').read(), table)
        if not r['P']:
            continue
        for p in r['paras']:
            fsx = p['lines'][0]['fsx']
            tot += 1
            ws, _ = wrap_all(p['chars'], table, fsx, lambda k, p=p: slot_limit(p, k, fsx))
            d = len(ws) - len(p['lines'])
            if d == 0:
                same += 1
            elif d == -1:
                fewer1 += 1
            else:
                more += 1
                bad.append((abs(d), name, p['n'], len(p['lines']), len(ws), p['text'][:70]))
    ok = same + fewer1
    print('wrapcheck %s %s: %d paragraphs; same line count %d (%.1f%%), one fewer %d, within the rule (same or one fewer) %d = %.1f%%; more lines %d or two+ fewer %d' % (
        os.path.basename(tree.rstrip('\\/')), size, tot, same, 100.0 * same / tot, fewer1, ok, 100.0 * ok / tot, sum(1 for b in bad if b[3] < b[4]), sum(1 for b in bad if b[3] > b[4])))
    if not quiet:
        for b in sorted(bad, reverse=True)[:8]:
            print('   worst: %s P%d original %d lines, re-wrapped %d: %r' % (b[1], b[2], b[3], b[4], b[5]))
    return tot, ok, bad


# =====================================================================================================
# apply
# =====================================================================================================
def line_runs(chars, s, e):
    runs = []
    for c, hl in chars[s:e]:
        if runs and runs[-1][1] == hl:
            runs[-1][0].append(c)
        else:
            runs.append(([c], hl))
    return [(''.join(cs), hl) for cs, hl in runs]


def plan_paragraph(para, new_chars, L, P, table, grow, sibling, other_rects):
    """-> dict(status, ...).  On OK/REFLOWED: edits = list of pane updates {pane, text, ax, ay, w, h, color, cs}."""
    old = para['chars']
    n_old = len(para['lines'])
    fsx, fsy = para['lines'][0]['fsx'], para['lines'][0]['fsy']      # the paragraph's own font size (captions are smaller than the body)
    # common prefix / suffix
    cp = 0
    m = min(len(old), len(new_chars))
    while cp < m and old[cp] == new_chars[cp]:
        cp += 1
    suf = 0
    while suf < m - cp and old[len(old) - 1 - suf] == new_chars[len(new_chars) - 1 - suf]:
        suf += 1
    delta = len(new_chars) - len(old)
    # line holding the first change
    Lidx = 0
    for j in range(n_old):
        if para['starts'][j] <= cp:
            Lidx = j
    s0 = para['starts'][Lidx]
    cw = cum_widths(new_chars, table, fsx)
    # a one-line paragraph that is centred on the page (card titles) stays centred: x follows the new width, limit = the text column
    centred = False
    if n_old == 1:
        l0 = para['lines'][0]
        oldw = sum(table.width(p['text'], p['fsx'], p['cs']) for p in l0['panes'])
        centred = abs(l0['left'] + oldw / 2.0 - L['W'] / 2.0) <= 3.0 and l0['left'] > P['left'] + 4.0
    lines = []
    s = s0
    j = Lidx
    resync = None
    n = len(new_chars)
    while s < n:
        slot = min(j, n_old - 1)
        ln = para['lines'][slot]
        limit = (ln['right'] - P['left'] - fsx) if centred else (ln['right'] - ln['left'] - fsx)
        e, nxt = next_line(new_chars, cw, s, limit)      # strict: an edited line is never wider than the slot's own limit (SLACK is only for wrapcheck)
        lines.append((s, e, nxt, j))
        if j < n_old - 1 and e >= n - suf and (e - delta) == para['ends'][j] and (nxt - delta) == para['starts'][j + 1] and nxt < n:
            resync = j
            break
        s = nxt
        j += 1
    n_new_lines = lines[-1][3] + 1 if lines else Lidx
    extra = max(0, n_new_lines - n_old)
    res = dict(status='OK', first_line=Lidx, lines=lines, resync=resync, extra=extra)
    if extra > 0:
        if extra > grow:
            res.update(status='DOES_NOT_FIT', missing=extra, note='needs %d more line(s), --grow is %d' % (extra, grow))
            return res
        # free-space check for the extra slots
        last = para['lines'][-1]
        for k in range(1, extra + 1):
            y = last['dy'] + k * P['step']
            rect = (last['left'], last['right'] - fsx, y, y + fsy)
            if y + fsy > F.bottom_limit(L, 24.0, sibling)[0]:
                res.update(status='DOES_NOT_FIT', missing=extra, note='extra slot %d would pass the bottom limit %.0f' % (k, F.bottom_limit(L, 24.0, sibling)[0]))
                return res
            for q in L['pics']:
                if F._hits(rect[0], rect[1], rect[2], rect[3], q):
                    res.update(status='DOES_NOT_FIT', missing=extra, note='extra slot %d touches %s %s' % (k, q['kind'], q['name']))
                    return res
            for (x0, x1, y0, y1) in other_rects:
                if rect[0] < x1 and rect[1] > x0 and rect[2] < y1 + F.PIC_MARGIN and rect[3] > y0 - F.PIC_MARGIN:
                    res.update(status='DOES_NOT_FIT', missing=extra, note='extra slot %d would touch the next paragraph' % k)
                    return res
    # pane pool: panes of the old lines Lidx .. (resync or last)
    last_old = resync if resync is not None else n_old - 1
    pool = [p for ln in para['lines'][Lidx:last_old + 1] for p in ln['panes']]
    runs_per_line = [line_runs(new_chars, s_, e_) for (s_, e_, _, _) in lines]
    need = sum(len(r) for r in runs_per_line)
    if need > len(pool):
        res.update(status='NEEDS_PANES', note='needs %d panes, the paragraph has %d in lines %d-%d' % (need, len(pool), Lidx + 1, last_old + 1))
        return res
    hlcol = para['hlcol']
    if hlcol is None and any(hl for r in runs_per_line for _, hl in r):
        hlcol = P['heading_color']
        if hlcol is None:
            res.update(status='NEEDS_PANES', note='highlight wanted but the layout has no highlight colour')
            return res
    edits = []
    widest = 0.0
    warn_chars = []
    pi = 0
    final_line_index = len(lines) - 1 if resync is None else None
    for li, (s_, e_, nxt, j) in enumerate(lines):
        slot_ln = para['lines'][min(j, n_old - 1)]
        if j >= n_old:
            slot_ln = dict(slot_ln)
        x0 = slot_ln['left']
        if centred and len(lines) == 1:
            x0 = L['W'] / 2.0 - (cw[e_] - cw[s_]) / 2.0
        ay = -(slot_ln['dy'] if j < n_old else slot_ln['dy'] + (j - n_old + 1) * P['step'])
        right = slot_ln['right']
        limit = right - x0 - fsx
        if centred:
            limit = right - P['left'] - fsx
        runs = runs_per_line[li]
        seg_text = ''.join(t for t, _ in runs)
        unfit = table.unfitted(seg_text)
        warn_chars.extend(c for c in unfit if c not in warn_chars)
        natural = cw[e_] - cw[s_]
        is_last_of_para = (resync is None and li == len(lines) - 1)
        cs = 0.0
        if not is_last_of_para and not unfit and len(seg_text) > 1:
            cs = max(0.0, min(CS_MAX, (limit - natural) / len(seg_text)))
        widest = max(widest, natural + cs * len(seg_text))
        x = x0
        for k, (t, hl) in enumerate(runs):
            pane = pool[pi]
            pi += 1
            last_pane = k == len(runs) - 1
            nl = ''
            if last_pane:
                nl = para['tail'] if is_last_of_para else '\n'
                if is_last_of_para and para['tail'] == '' and False:
                    nl = ''
            tw = table.width(t, fsx, cs)
            w = (right - x) if last_pane else (fsx + tw)
            edits.append(dict(pane=pane, text=t + nl, ax=x, ay=ay, w=w, h=fsy * (1 + len(nl)), color=(hlcol if hl else para['base']), cs=cs))
            x += tw
    # blank unused pool panes
    for pane in pool[pi:]:
        edits.append(dict(pane=pane, text='', blank=True))
    res.update(edits=edits, widest=widest, unfitted=warn_chars, new_lines=n_new_lines)
    if resync is not None:
        res['status'] = 'REFLOWED %d lines' % len(lines)
    elif n_new_lines != n_old:
        res['status'] = 'REFLOWED %d lines' % len(lines)
    else:
        res['status'] = 'OK' if len(lines) == 1 else 'REFLOWED %d lines' % len(lines)
    return res


def write_edits(b, edits):
    out = b
    for ed in edits:
        p = ed['pane']
        out = E.set_text(out, p['i'], ed['text'])
        if ed.get('blank'):
            continue
        sec = E.txt_list(out)[p['i']]['section']
        out = F._patch_header(out, sec, x=ed['ax'] - p['par'][0], y=ed['ay'] - p['par'][1], w=ed['w'], h=ed['h'], color=ed['color'], cs=ed['cs'])
    return out


def text_defects(chars):
    """kinds of damage a text edit can leave behind: empty text, leading/trailing space, doubled space, a highlight run that starts or ends with a space"""
    plain = ''.join(c for c, _ in chars)
    k = set()
    if not plain.strip():
        k.add('the paragraph would be empty')
        return k
    if plain != plain.lstrip(' '):
        k.add('leading space')
    if plain != plain.rstrip(' '):
        k.add('trailing space')
    if '  ' in plain:
        k.add('doubled space')
    for t, hl in line_runs(chars, 0, len(chars)):
        if hl and (t.startswith(' ') or t.endswith(' ')):
            k.add('highlighted run starting or ending with a space')
    return k


FAILING = ('DOES_NOT_FIT', 'NEEDS_PANES', 'BAD_TEXT', 'SKIPPED_STALE', 'BAD_MARKUP')


def cmd_apply(tree, size, dumpdir, grow=0, all_or_nothing=False, report=None):
    table, info = get_table(tree)
    files = dict(layout_files(tree, size))
    results = []
    pending = {}
    problems = 0
    warned = collections.OrderedDict()
    for name in sorted(files):
        dpath = os.path.join(dumpdir, name + '.txt')
        if not os.path.isfile(dpath):
            continue
        b = open(files[name], 'rb').read()
        r = parse_layout(b, table)
        dump = read_dump(dpath)
        if not r['P']:
            continue
        P, L = r['P'], r['L']
        sibling = F.sibling_top(files[name])
        # rectangles of all lines (for grow): x0, x1, y0, y1 per paragraph
        rects = {p['n']: [(ln['left'], ln['right'] - P['fsx'], ln['dy'], ln['dy'] + P['fsy']) for ln in p['lines']] for p in r['paras']}
        edits_all = []
        for d in dump:
            if d['n'] >= len(r['paras']):
                results.append((name, d['n'], 'SKIPPED_STALE', d['text'], d['text'], 0, 'paragraph %d does not exist in the layout' % d['n']))
                problems += 1
                continue
            para = r['paras'][d['n']]
            if d['hash'] != para['hash']:
                results.append((name, d['n'], 'SKIPPED_STALE', para['text'], d['text'], 0, 'dump hash %s != layout hash %s' % (d['hash'], para['hash'])))
                problems += 1
                continue
            try:
                new_chars = parse_marked(d['text'])
            except ValueError as e:
                results.append((name, d['n'], 'BAD_MARKUP', para['text'], d['text'], 0, str(e)))
                problems += 1
                continue
            if new_chars == para['chars']:
                continue
            new_def = text_defects(new_chars)
            old_def = text_defects(para['chars'])
            if 'the paragraph would be empty' in new_def or (new_def - old_def):
                results.append((name, d['n'], 'BAD_TEXT', para['text'], d['text'], 0, ', '.join(sorted(new_def if 'the paragraph would be empty' in new_def else new_def - old_def))))
                problems += 1
                continue
            other = [x for n2, lst in rects.items() if n2 != para['n'] for x in lst]
            plan = plan_paragraph(para, new_chars, L, P, table, grow, sibling, other)
            if plan['status'] in ('DOES_NOT_FIT', 'NEEDS_PANES'):
                results.append((name, d['n'], plan['status'], para['text'], d['text'], 0, plan.get('note', '') + ((' (missing %d line(s))' % plan['missing']) if 'missing' in plan else '')))
                problems += 1
                continue
            # picture check on the new lines (never over a pic1/wnd1 that the old text did not touch already)
            bad = None
            for ed in plan['edits']:
                if ed.get('blank'):
                    continue
                pfsx, pfsy = para['lines'][0]['fsx'], para['lines'][0]['fsy']       # the paragraph's own font, not the layout's
                x1 = ed['ax'] + table.width(ed['text'].rstrip('\n'), pfsx, ed['cs'])
                for q in L['pics']:
                    if F._hits(ed['ax'], x1, -ed['ay'], -ed['ay'] + pfsy, q):
                        # did the OLD text of that line already touch this picture?  (its real text extent, not the whole slot)
                        old_touch = False
                        for ln in para['lines']:
                            if abs(ln['dy'] + ed['ay']) < 1:
                                ox1 = ln['left'] + sum(table.width(p['text'], p['fsx'], p['cs']) for p in ln['panes'])
                                if F._hits(ln['left'], ox1, ln['dy'], ln['dy'] + ln['fsy'], q):
                                    old_touch = True
                        if not old_touch:
                            bad = '%s %s' % (q['kind'], q['name'])
            if bad:
                results.append((name, d['n'], 'DOES_NOT_FIT', para['text'], d['text'], plan['widest'], 'would touch %s' % bad))
                problems += 1
                continue
            for c in plan['unfitted']:
                warned.setdefault(c, '%s P%d' % (name, d['n']))
            edits_all.extend(plan['edits'])
            results.append((name, d['n'], plan['status'], para['text'], d['text'], plan['widest'], ''))
        if edits_all:
            pending[name] = write_edits(b, edits_all)
    if all_or_nothing and problems:
        pending = {}
        print('--all-or-nothing: %d problem paragraph(s), nothing written' % problems)
        results = [(n_, p_, st if st in FAILING else 'NOT_WRITTEN', b_, a_, w_, note if st in FAILING else 'would have been %s' % st) for n_, p_, st, b_, a_, w_, note in results]
    for name, nb in pending.items():
        tmp = files[name] + '.edtmp'
        with open(tmp, 'wb') as f:
            f.write(nb)
        os.replace(tmp, files[name])
    lines = []
    for name, n, st, before, after, widest, note in results:
        lines.append('%s P%d %s%s%s\n    before: %s\n    after : %s' % (
            name, n, st, ('  widest line %.1f px' % widest) if widest else '', ('  [%s]' % note) if note else '', before, after))
    text = '\n'.join(lines)
    print(text)
    if warned:
        print('WARNING: characters whose width is only an estimate (not in the fitted table, not a measured button glyph): %s (first use: %s)' % (
            ' '.join('%s(U+%04X)' % (c, ord(c)) for c in warned), '; '.join(warned.values())))
    cnt = collections.Counter(re.sub(r' \d+ lines', '', st) for _, _, st, *_ in results)
    print('\napply %s %s: %d paragraphs changed or refused: %s; layouts written: %d' % (os.path.basename(tree.rstrip('\\/')), size, len(results), dict(cnt), len(pending)))
    if report:
        with open(report, 'w', encoding='utf-8') as f:
            f.write(text + '\n')
    bad = sum(1 for r_ in results if r_[2] in FAILING)
    return 2 if bad else 0, results


# =====================================================================================================
# check
# =====================================================================================================
def check_layout(b, table):
    """-> list of (kind, key, text): 'wide', 'outside', 'picture'"""
    L = F.read_layout(b)
    out = []
    lines = F.group_lines(L['panes'])
    if not lines:
        return out
    # the layout's max text width: the widest right edge that at least two lines share (one rogue stretched pane cannot raise it);
    # a line in a narrower card is also held to its own edge below ('wide-slot')
    edges = collections.Counter(round(l['panes'][-1]['ax'] + l['panes'][-1]['w'], 1) for l in lines)
    shared = [e for e, c in edges.items() if c >= 2]
    LP = dict(right=max(shared) if shared else max(edges))
    for ln in lines:
        ps = ln['panes']
        fsx, fsy = ps[0]['fsx'], ps[0]['fsy']
        right = ps[-1]['ax'] + ps[-1]['w']
        txt = ''.join(p['text'].rstrip('\n') for p in ps)
        # line width by panes: each pane's table width + the pane's cs
        wsum = sum(table.width(p['text'], p['fsx'], p['cs']) for p in ps)
        limit = LP['right'] - ps[0]['ax'] - fsx          # the layout's own max text width (right edge of the page text column), not the pane's edge
        if wsum > limit + WIDE_TOL:
            out.append(('wide', (round(ln['dy'], 1), txt), '%.1f > %.1f (layout limit): %s' % (wsum, limit, txt[:60])))
        slot = right - ps[0]['ax'] - fsx
        if slot < limit - 1.0 and wsum > slot + WIDE_TOL:             # a narrower slot (card): the line's own right edge also counts
            out.append(('wide-slot', (round(ln['dy'], 1), txt), '%.1f > %.1f (own slot): %s' % (wsum, slot, txt[:60])))
        x0, x1 = ps[0]['ax'], ps[0]['ax'] + wsum
        if x0 < -0.5 or x1 > L['W'] + 0.5 or ln['dy'] < -0.5 or ln['dy'] + fsy > L['H'] + 0.5:
            out.append(('outside', round(ln['dy'], 1), 'x %.0f..%.0f y %.0f of %gx%g: %s' % (x0, x1, ln['dy'], L['W'], L['H'], txt[:50])))
        for q in L['pics']:
            if F._hits(x0, x1, ln['dy'], ln['dy'] + fsy, q):
                out.append(('picture', (round(ln['dy'], 1), q['name']), '%s %s y %.0f..%.0f: %s' % (q['kind'], q['name'], q['dy'], q['dy'] + q['h'], txt[:50])))
    return out


def cmd_check(tree, size, baseline=None, quiet=False):
    table, _ = get_table(tree)
    btable = get_table(baseline)[0] if baseline else None
    totals = collections.Counter()
    newc = collections.Counter()
    listing = []
    for name, path in layout_files(tree, size):
        cur = check_layout(open(path, 'rb').read(), table)
        base = []
        if baseline:
            bp = os.path.join(baseline, os.path.relpath(path, tree))
            base = check_layout(open(bp, 'rb').read(), btable)
        bkeys = {(k, key) for k, key, _ in base}
        for k, key, t in cur:
            totals[k] += 1
            if baseline is None or (k, key) not in bkeys:
                newc[k] += 1
                listing.append('%s: %s %s' % (name, k, t))
    print('check %s %s: %s%s' % (os.path.basename(tree.rstrip('\\/')), size, dict(totals),
                                ('; NEW compared with the baseline: %s' % dict(newc)) if baseline else ''))
    if not quiet:
        for l in listing[:60]:
            print('  ' + l)
        if len(listing) > 60:
            print('  ... %d more' % (len(listing) - 60))
    return totals, newc, listing


def main(argv):
    a = argv[1:]
    if not a:
        print(__doc__)
        return 2

    def opt(name, default=None, conv=str):
        if name in a:
            i = a.index(name)
            v = a[i + 1]
            del a[i:i + 2]
            return conv(v)
        return default

    def flag(name):
        if name in a:
            a.remove(name)
            return True
        return False

    cmd = a[0]
    rest = a[1:]
    a[:] = rest
    if cmd == 'dump' and len(a) == 3:
        return cmd_dump(*a)
    if cmd == 'rules':
        ad = flag('--allow-delete')
        if len(a) != 3:
            print(__doc__)
            return 2
        return cmd_rules(a[0], a[1], a[2], ad)
    if cmd == 'apply':
        grow = opt('--grow', 0, int)
        aon = flag('--all-or-nothing')
        rep = opt('--report', None)
        if len(a) != 3:
            print(__doc__)
            return 2
        return cmd_apply(a[0], a[1], a[2], grow, aon, rep)[0]
    if cmd == 'check':
        base = opt('--baseline', None)
        if len(a) != 2:
            print(__doc__)
            return 2
        cmd_check(a[0], a[1], base)
        return 0
    if cmd == 'wrapcheck' and len(a) == 2:
        cmd_wrapcheck(a[0], a[1])
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
