# -*- coding: utf-8 -*-
"""v1.9k fix (SPEC _gaps/v19k/SPEC_v19k.md, Fix 1): remove the stray spaces the 2026-09-05 rejoin put into Capcom's
text. Surgical: driven by _gaps/spacing_audit_20261001/hits.tsv (verdict OURS, target classes), every site recomputed
with the audit's own code (audit.py imported read-only) so each hits.tsv row resolves to one stripped-text index, then
rechecked against the aligned Capcom gap before the raw gmd text is edited. Never re-wraps anything except the one
txtcut list entry (txtcut3_06_1_c0), and only if it fits in 10 rows at 365 px.

Inputs (read only): fresh_t1upd / fresh_t1dlc / fresh_t2upd (extractions of the SHIPPED Final/_CURRENT CIAs),
                    ../../../_gaps/scream_hyphen_20261001/_gmds.pkl (Chronicles corpus + shipped text, for the mapping).
Outputs: fix_t1upd/content0/..., fix_t1dlc/contentN/..., fix_t2upd/content0/... (only changed loose gmds and the
         rebuilt msg_cmn_jpn.arc), fix_v19k_log.txt, fix_v19k_edits.tsv, fix_v19k_sites.tsv.
    python -B fix_v19k.py [--write]
"""
import collections, csv, os, re, shutil, sys
G = os.environ['TGAA_ROOT']
AUD = G + '/_gaps/spacing_audit_20261001'
sys.path.insert(0, G + '/dlc_icons/tgaa2-en-patch')
sys.path.insert(0, G + '/testimony_pipeline')
sys.path.insert(0, G + '/_gaps/scream_hyphen_20261001')
sys.path.insert(0, AUD)
sys.stdout.reconfigure(encoding='utf-8')
import audit as A                                           # noqa: E402  (read-only import; main() not run)
import scan as S                                            # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes   # noqa: E402
from dgs2tool.arc import parse_arc, build_arc_bytes         # noqa: E402
import pxwidth as P                                         # noqa: E402

W = G + '/Final/_new/v1.9k_work'
WRITE = '--write' in sys.argv
TITLES = {  # (game, part) -> (pkl label, fresh tree, fix dir, font arc)
    ('TGAA1', 'base'): ('T1base', W + '/fresh_t1upd', W + '/fix_t1upd', W + '/fresh_t1upd/content0/archive/UI_cmn_jpn.arc'),
    ('TGAA1', 'dlc'): ('T1dlc', W + '/fresh_t1dlc', W + '/fix_t1dlc', W + '/fresh_t1upd/content0/archive/UI_cmn_jpn.arc'),
    ('TGAA2', 'base'): ('T2base', W + '/fresh_t2upd', W + '/fix_t2upd', W + '/fresh_t2upd/content0/archive/UI_cmn_jpn.arc'),
}
FONTS = {}
for k, v in TITLES.items():
    gfd = W + '/_font_%s_%s.gfd' % k
    P.font_from_arc(v[3], gfd)
    FONTS[k] = P.advances(gfd)
DIALOGUE_LIMIT, TXTCUT_LIMIT = 345, 365
TARGET = ('EXTRA_SPACE', 'SPACE_BEFORE_PUNCT', 'ELLIPSIS_SPACE_LC', 'SPACE_INSIDE_QUOTE', 'DOUBLE_SPACE',
          'ROW_STARTS_PUNCT', 'NEWLINE_TO_SPACE_ODD', 'HYPHEN_SPACE')
TXTCUT_KEY = ('TGAA1', 'base', 'c0/archive/msg_cmn_jpn.arc::msg/txtcut3_jpn.gmd', 'txtcut3_06_1_c0')
DASH_KEY = ('TGAA1', 'base', 'c0/archive/msg_cmn_jpn.arc::msg/evidence_caption_jpn.gmd', 'item1_14_00_c')
RUBY_RT = re.compile(r'<RT>.*?</RT>', re.S)
TAGS = re.compile(r'<[^>]*>')

logf = open(W + '/fix_v19k_log.txt', 'w', encoding='utf-8', newline='\n')
STOPS = []


def out(s=''):
    print(s)
    logf.write(s + '\n')


def stop(s):
    STOPS.append(s)
    out('STOP: ' + s)


# ------------------------------------------------------------------------------------------------ gmd access
def fresh_path(tree, key):
    """'c0/x/y.gmd' -> (abs file, member or None)"""
    f, _, mem = key.partition('::')
    m = re.match(r'c(\d+)/(.*)$', f)
    return os.path.join(tree, 'content%s' % m.group(1), *m.group(2).split('/')), (mem or None)


def entry_label(e, i):
    return e['label'] or '#%d' % i


# ------------------------------------------------------------------------------------------------ raw <-> stripped
def raw_map(text):
    """raw index of every non-whitespace visible char, in the same order as audit.mk(text).s"""
    skip = set()
    for m in RUBY_RT.finditer(text):
        skip.update(range(m.start(), m.end()))
    pos, i, n = [], 0, len(text)
    while i < n:
        if i in skip:
            i += 1
            continue
        c = text[i]
        if c == '<':
            j = text.find('>', i)
            if j > i:
                i = j + 1
                continue
        if not c.isspace():
            pos.append(i)
        i += 1
    return pos


def visible_rows(text):
    """[(page, [row text tags stripped, CRLF split, empty kept])] split like audit (E041 / <PAGE>)"""
    parts = S.SPLIT.split(text)
    segs = [parts[0]]
    for i in range(1, len(parts), 2):
        segs.append(parts[i + 1] if parts[i] == '<PAGE>' else parts[i] + parts[i + 1])
    return [[S.vis(r) for r in re.split(r'\r?\n', sg)] for sg in segs]


def row_of(text, rawpos):
    """visible text of the CRLF row holding raw index rawpos"""
    a = text.rfind('\n', 0, rawpos) + 1
    b = text.find('\r\n', rawpos)
    b = len(text) if b < 0 else b
    return S.vis(text[a:b]), (a, b)


# ------------------------------------------------------------------------------------------------ main
def main():
    out('v1.9k fix pass. WRITE=%s' % WRITE)
    rows = list(csv.DictReader(open(AUD + '/hits.tsv', encoding='utf-8'), delimiter='\t'))
    tgt = [x for x in rows if x['verdict'] == 'OURS' and x['class'] in TARGET and x['game'] + x['part'] != 'TGAA2dlc']
    out('hits.tsv rows %d; target rows (OURS, target classes, not TGAA2 DLC) %d' % (len(rows), len(tgt)))
    out('  by title/class: %s' % dict(sorted(collections.Counter((x['game'], x['part'], x['class']) for x in tgt).items())))
    by_entry = collections.defaultdict(list)
    for x in tgt:
        by_entry[(x['game'], x['part'], x['file'], x['label'])].append(x)

    outp, eng = S.load()
    mapping, _ = A.build_mapping(outp, eng)
    out('mapping rebuilt from _gmds.pkl (audit.build_mapping): %d keys' % len(mapping))

    sites_tsv = open(W + '/fix_v19k_sites.tsv', 'w', encoding='utf-8', newline='')
    sites_tsv.write('game\tpart\tfile\tlabel\tpage\trow\tclasses\tgap_index\taction\tship_before\tship_after\tcapcom\tcheck\n')
    edits_tsv = open(W + '/fix_v19k_edits.tsv', 'w', encoding='utf-8', newline='')
    edits_tsv.write('game\tpart\tfile\tlabel\tpage\trow\tclasses\tbefore_row\tafter_row\tpx_before\tpx_after\tgained\n')

    new_texts = collections.defaultdict(dict)     # (game, part, file) -> {label: new text}
    counts = collections.defaultdict(collections.Counter)   # title -> class -> n (per site, primary class)
    rowcounts = collections.defaultdict(collections.Counter)
    members = collections.defaultdict(collections.Counter)   # title -> class -> sites the class touches
    gained_rows = []

    for ek in sorted(by_entry):
        game, part, key, label = ek
        hrows = by_entry[ek]
        lab, tree, fixdir, _ = TITLES[(game, part)]
        adv = FONTS[(game, part)]
        text = outp[lab][key][label]
        # the fresh extraction must hold the same text as the audited tree
        fp, mem = fresh_path(tree, key)
        if mem:
            ae = [e for e in parse_arc(open(fp, 'rb').read())['entries'] if e.name == mem][0]
            g = parse_gmd_bytes(ae.data)
        else:
            g = parse_gmd_bytes(open(fp, 'rb').read())
        ftext = [e['text'] for i, e in enumerate(g['entries']) if entry_label(e, i) == label][0]
        assert ftext == text, 'fresh tree text differs from the audited text: %s' % (ek,)
        cap_ref, mt, sim = mapping[(lab, key, label)]
        assert cap_ref is not None, ek
        cap = A.mk(eng[cap_ref[0]][cap_ref[1]])
        shp = A.mk(text)
        pos = raw_map(text)
        assert len(pos) == len(shp.s) and ''.join(text[p] for p in pos) == shp.s, 'raw map mismatch %s' % (ek,)

        # recompute the audit's alignment hits and self-check hits with their indexes
        recs = []
        rw_, amap, eqm = A.classify_pair(cap, shp, lambda *a: recs.append(a), mt)
        cand = []    # (cls, page, row, matchkey, index, ci)
        for cls, vd, sj, ci, note, span in recs:
            if vd != 'OURS' or cls not in TARGET:
                continue
            pg, rw, _ = A.rowtext(shp, sj)
            gk = {'': 'N', ' ': 'S', 'R': 'R', 'P': 'P'}[shp.g[sj]]
            anchor = '%s|%s|%s' % (shp.s[max(sj - 6, 0):sj], gk, shp.s[sj:sj + 6])
            cand.append((cls, pg, rw, anchor, sj, ci, note))
        for cls, pg, rw, txt, sub, idx in A.entry_checks(shp):
            if cls not in TARGET:
                continue
            aj = idx + {'HYPHEN_SPACE': 1, 'ELLIPSIS_SPACE_LC': 3}.get(cls, 0)
            ci = amap[aj] if 0 <= aj < len(amap) else None
            cand.append((cls, pg, rw, txt.replace('|', '/'), idx, ci, sub))
        resolved = []
        used = set()
        for h in hrows:
            note = h['note']
            if h['class'] in ('EXTRA_SPACE', 'NEWLINE_TO_SPACE_ODD'):
                mk_ = re.search(r'anchor=([^|]*\|[NSRP]\|[^|]*?)(?: \||$)', note).group(1)
            else:
                mk_ = re.search(r'txt=(.*?)(?: \| ship_between=|$)', note).group(1)
            hits = [c for c in cand if c[0] == h['class'] and str(c[1]) == h['page'] and str(c[2]) == h['row']
                    and (c[3] == mk_ or c[3].replace('\t', ' ') == mk_)]
            hits = [c for c in hits if id(c) not in used]
            if not hits:
                stop('hits.tsv row not reproduced: %s %s p%s r%s %s %r' % (key, label, h['page'], h['row'], h['class'], mk_))
                continue
            used.add(id(hits[0]))
            resolved.append((h, hits[0]))

        # ---- plan sites: gap index -> action
        sites = collections.OrderedDict()    # key -> dict(action, classes, j, ...)

        def add(key_, action, cls, j, **kw):
            if key_ in sites:
                s = sites[key_]
                if s['action'] != action:
                    # a delete wins over collapse only if the collapse target is "none"
                    if {s['action'], action} == {'del', 'collapse'}:
                        cg = s.get('capgap', kw.get('capgap'))
                        if cg == '':
                            s['action'] = 'del'
                        else:
                            stop('conflicting actions at %s %s gap %d: %s vs %s' % (key, label, j, s['action'], action))
                    else:
                        stop('conflicting actions at %s %s gap %d: %s vs %s' % (key, label, j, s['action'], action))
                s['classes'].append(cls)
                s.update({k: v for k, v in kw.items() if k not in s})
            else:
                sites[key_] = dict(action=action, classes=[cls], j=j, **kw)

        quotes = sorted([c for h, c in resolved if c[0] == 'SPACE_INSIDE_QUOTE'], key=lambda c: c[4])
        qopen = {}
        for n, c in enumerate(quotes):
            qopen[c[4]] = (n % 2 == 0)
        for h, c in resolved:
            cls, pg, rw, mk_, idx, ci, note = c
            if (game, part, key, label) == TXTCUT_KEY and cls == 'HYPHEN_SPACE':
                add(('txtcut',), 'txtcut', cls, idx)
                continue
            if cls in ('EXTRA_SPACE', 'NEWLINE_TO_SPACE_ODD'):
                add(('gap', idx), 'del', cls, idx, ci=ci)
            elif cls == 'SPACE_BEFORE_PUNCT':
                add(('gap', idx), 'del', cls, idx, ci=amap[idx])
            elif cls == 'ELLIPSIS_SPACE_LC':
                add(('gap', idx + 3), 'del', cls, idx + 3, ci=amap[idx + 3])
            elif cls == 'HYPHEN_SPACE':
                if 'stutter_1letter' in h['note']:
                    add(('gap', idx + 1), 'del', cls, idx + 1, ci=amap[idx + 1])
                elif (game, part, key, label) == DASH_KEY:
                    # the alignment merges "'-" with Capcom's "’–" into one diff block: amap points at the quote
                    dci = amap[idx]
                    if cap.s[dci] != '–' and cap.s[dci + 1] == '–':
                        dci += 1
                    add(('dash', idx), 'dash', cls, idx, ci=dci)
                elif 'anti' in h['shipped_row_text']:
                    add(('gap', idx + 1), 'del', cls, idx + 1, ci=amap[idx + 1])
                else:
                    stop('unexpected HYPHEN_SPACE %s %s %s' % (key, label, h['shipped_row_text']))
            elif cls == 'DOUBLE_SPACE':
                cg = re.search(r'capcom_gap=(\w+)', h['note']).group(1)
                add(('gap', idx), 'collapse', cls, idx, ci=amap[idx], capgap={'none': '', 'space': ' ', 'newline': 'R'}[cg])
            elif cls == 'SPACE_INSIDE_QUOTE':
                if qopen[idx]:
                    add(('gap', idx + 1), 'del', cls + '_open', idx + 1, ci=amap[idx + 1])
                elif shp.g[idx] == ' ':
                    add(('gap', idx), 'del', cls + '_close', idx, ci=amap[idx])
                elif shp.g[idx] == 'R':
                    add(('move', idx), 'move', cls + '_close_rowstart', idx, ci=amap[idx])
                else:
                    stop('quote with gap %r at %s %s' % (shp.g[idx], key, label))
            elif cls == 'ROW_STARTS_PUNCT':
                add(('move', idx), 'move', cls, idx, ci=amap[idx])
        if len(quotes) % 2:
            stop('odd number of loose quote marks in %s %s' % (key, label))

        # ---- turn sites into raw edits
        edits = []      # (rawpos, order, kind, payload)   kind: del | ins | rep
        site_rows = []

        def spaces_in_gap(j):
            a, b = pos[j - 1] + 1, pos[j]
            span = text[a:b]
            assert '\n' not in span and '\r' not in span, ('row break in gap', key, label, j, span)
            sp = [a + k for k, ch in enumerate(TAGS.sub(lambda m: '\0' * len(m.group()), span)) if ch.isspace()]
            assert all(text[p] == ' ' for p in sp), ('non-ASCII space in gap', key, label, j, span)
            return sp

        for skey, s in sites.items():
            j, act = s['j'], s['action']
            ci = s.get('ci')
            check = ''
            if act == 'txtcut':
                continue
            if act == 'del':
                sp = spaces_in_gap(j)
                assert sp, ('no space at site', key, label, j)
                for p in sp:
                    edits.append((p, 0, 'del', None))
                # recheck against Capcom: the aligned Capcom gap must be none
                cgap = cap.g[ci] if ci is not None else '?'
                # anti-gravity (NEWLINE_TO_SPACE_ODD, spec: delete the space): Capcom has a row break after
                # "anti-", the shipped row keeps the compound whole, as the 8 REJOIN_HYPHEN cases do
                want = ('', 'R') if 'NEWLINE_TO_SPACE_ODD' in s['classes'] else ('',)
                ok = (ci is not None and cgap in want and A.nz(cap.s[ci]) == A.nz(shp.s[j])
                      and A.nz(cap.s[ci - 1]) == A.nz(shp.s[j - 1]))
                check = 'capcom_gap=%s, chars %r|%r match' % ({'': 'none', 'R': 'newline'}.get(cgap), shp.s[j - 1], shp.s[j]) if ok else 'CHECK FAILED cap gap %r chars %r|%r vs %r|%r' % (
                    cgap, cap.s[ci - 1] if ci else '?', cap.s[ci] if ci is not None else '?', shp.s[j - 1], shp.s[j])
                if not ok:
                    stop('Capcom recheck failed %s %s gap %d: %s' % (key, label, j, check))
            elif act == 'collapse':
                sp = spaces_in_gap(j)
                assert len(sp) >= 2, ('collapse needs 2+ spaces', key, label, j)
                cg = s['capgap']
                keep = None
                if cg in (' ', 'R'):
                    keep = sp[0]
                    capbt = cap.bt[ci] if ci is not None else ''
                    if cg == ' ' and TAGS.findall(capbt) == TAGS.findall(shp.bt[j]):
                        ntag = len(TAGS.findall(capbt.split('_')[0])) if '_' in capbt else None
                        for p in sp:
                            if ntag is not None and len(TAGS.findall(text[pos[j - 1] + 1:p])) == ntag:
                                keep = p
                                break
                for p in sp:
                    if p != keep:
                        edits.append((p, 0, 'del', None))
                ok = ci is not None and cap.g[ci] == cg and A.nz(cap.s[ci]) == A.nz(shp.s[j])
                check = 'capcom_gap=%r -> %s' % (cg, 'one space kept' if keep else 'no space') if ok else 'CHECK FAILED'
                if not ok:
                    stop('Capcom recheck failed (collapse) %s %s gap %d' % (key, label, j))
            elif act == 'move':
                # move the punctuation (quote + any punctuation glued to it) to the end of the previous row
                n = 1
                while j + n < len(shp.s) and shp.g[j + n] == '' and shp.s[j + n] in ",.!?;:'" and pos[j + n] == pos[j] + n:
                    n += 1
                assert all(pos[j + k] == pos[j] + k for k in range(n))
                gap = text[pos[j - 1] + 1:pos[j]]
                nl = gap.rfind('\r\n')
                assert nl >= 0, ('move without row break', key, label, j)
                crlf = pos[j - 1] + 1 + nl
                assert not TAGS.sub('', text[pos[j - 1] + 1:crlf]).strip(), 'whitespace before the row end'
                moved = text[pos[j]:pos[j] + n]
                edits.append((crlf, 1, 'ins', moved))
                for k in range(n):
                    edits.append((pos[j] + k, 0, 'del', None))
                if j + n < len(shp.s):
                    for p in spaces_in_gap(j + n):
                        edits.append((p, 0, 'del', None))
                s['moved'] = moved
                ok = ci is not None and A.nz(cap.s[ci]) in A.nz(moved) + "'" and cap.g[ci] == ''
                check = 'moved %r to the previous row end; Capcom has %r with gap none: %s' % (moved, cap.s[ci], ok)
                if not ok:
                    stop('Capcom recheck failed (move) %s %s %s' % (key, label, check))
            elif act == 'dash':
                assert text[pos[j]] == '-' and cap.s[ci] == '\u2013', (text[pos[j]], cap.s[ci])
                assert 0x2013 in adv and adv[0x2013] > 0, 'no U+2013 glyph in font00'
                edits.append((pos[j], 0, 'rep', '\u2013'))
                check = 'Capcom %r; font00 U+2013 advance %d (hyphen %d)' % (cap.s[ci], adv[0x2013], adv[ord('-')])
            site_rows.append((s, check))

        # ---- apply raw edits (from the end)
        new = text
        seen = set()
        for p, order, kind, pay in sorted(edits, key=lambda e: (-e[0], e[1])):
            if (p, kind) in seen and kind == 'del':
                continue
            seen.add((p, kind))
            if kind == 'del':
                new = new[:p] + new[p + 1:]
            elif kind == 'ins':
                new = new[:p] + pay + new[p:]
            elif kind == 'rep':
                new = new[:p] + pay + new[p + 1:]
        if ('txtcut',) in sites:
            new = txtcut_relay(new, adv, gained_rows, ek)
            if new is None:
                new = text
                out('  txtcut entry left as shipped')
        if new == text:
            continue
        new_texts[(game, part, key)][label] = new

        # ---- per-site report rows (shipped context before / after, Capcom context)
        shp2 = A.mk(new)
        for s, check in site_rows:
            j = s['j']
            pg, rw = shp.p[j]
            ctx_b = A.around(shp, j, j, 14, 14)
            fake = A.Ent()
            fake.s, fake.g = list(shp.s), list(shp.g)
            if s['action'] == 'del':
                fake.g[j] = ''
            elif s['action'] == 'collapse':
                fake.g[j] = ' ' if s['capgap'] else ''
            elif s['action'] == 'dash':
                fake.s[j] = '–'
            elif s['action'] == 'move':
                n = len(s['moved'])
                fake.g[j] = ''
                if j + n < len(fake.g):
                    fake.g[j + n] = 'R'
            fake.s = ''.join(fake.s)
            ctx_a = A.around(fake, j, j, 14, 14)
            ctx_c = A.around(cap, s['ci'], s['ci'], 14, 14) if s.get('ci') is not None else ''
            sites_tsv.write('\t'.join(str(x) for x in [game, part, key, label, pg, rw, '+'.join(s['classes']), j, s['action'],
                                                        ctx_b, ctx_a, ctx_c, check]) + '\n')
            prim = s['classes'][0]
            counts['%s %s' % (game, part)][prim] += 1
            for c in set(x.split('_open')[0].split('_close')[0] for x in s['classes']):
                members['%s %s' % (game, part)][c] += 1
        if ('txtcut',) in sites and new != text:
            counts['%s %s' % (game, part)]['TXTCUT_RELAY'] += 1
            members['%s %s' % (game, part)]['HYPHEN_SPACE (txtcut list items)'] += len(sites[('txtcut',)]['classes'])
        # ---- changed rows with widths
        vb, va = visible_rows(text), visible_rows(new)
        assert len(vb) == len(va), 'page count changed %s %s' % (key, label)
        for pi, (rb, ra) in enumerate(zip(vb, va)):
            if (game, part, key, label) == TXTCUT_KEY:
                continue
            if len(rb) != len(ra):
                stop('row count changed %s %s page %d' % (key, label, pi))
                continue
            for ri, (x, y) in enumerate(zip(rb, ra)):
                if x == y:
                    continue
                wx, wy = P.px(x.rstrip(), adv), P.px(y.rstrip(), adv)
                gained = len(y.strip()) > len(x.strip()) or (len(y.strip()) == len(x.strip()) and wy > wx)
                cls = '+'.join(sorted({c for s, _ in site_rows for c in s['classes']}))
                edits_tsv.write('\t'.join(str(v) for v in [game, part, key, label, pi, ri, cls, x, y, wx, wy, int(gained)]) + '\n')
                rowcounts['%s %s' % (game, part)]['rows_changed'] += 1
                if gained:
                    lim = TXTCUT_LIMIT if 'txtcut' in key else DIALOGUE_LIMIT
                    gained_rows.append((wy, wx, lim, game, part, key, label, pi, ri, y))
                    if wy > lim:
                        stop('ROW OVER LIMIT %d px > %d: %s %s p%d r%d %r' % (wy, lim, key, label, pi, ri, y))

    # ---- summary
    out()
    out('EDIT SITES per title and primary class (one edit per site; overlaps counted once):')
    for t in sorted(counts):
        out('  %s: total %d  %s' % (t, sum(counts[t].values()), dict(sorted(counts[t].items()))))
    out('class membership (a site counted under every class that flagged it; hits.tsv rows per class):')
    for t in sorted(members):
        out('  %s: %s' % (t, dict(sorted(members[t].items()))))
    out('rows changed: %s' % dict(rowcounts))
    out('rows that GAINED width (measured with the title font00):')
    for r in sorted(gained_rows, reverse=True):
        out('  %d px (was %d, limit %d) %s %s %s %s p%s r%s: %r' % r)
    out('entries changed: %d; gmds: %d' % (sum(len(v) for v in new_texts.values()), len(new_texts)))

    # ---- write gmds (loose) and the rebuilt arc
    written = collections.defaultdict(list)
    files = collections.defaultdict(dict)
    for (game, part, key), labs in new_texts.items():
        files[(game, part, key.split('::')[0])][key.partition('::')[2] or None] = labs
    payload = {}
    for (game, part, fkey), members in files.items():
        lab, tree, fixdir, _ = TITLES[(game, part)]
        fp, _ = fresh_path(tree, fkey)
        rel = os.path.relpath(fp, tree).replace(os.sep, '/')
        raw = open(fp, 'rb').read()
        if None in members:
            g = parse_gmd_bytes(raw)
            assert build_gmd_bytes(g) == raw, 'gmd writer does not round-trip %s' % rel
            for i, e in enumerate(g['entries']):
                if entry_label(e, i) in members[None]:
                    e['text'] = members[None][entry_label(e, i)]
            nb = build_gmd_bytes(g)
            g2 = parse_gmd_bytes(nb)
            assert [entry_label(e, i) for i, e in enumerate(g2['entries'])] == [entry_label(e, i) for i, e in enumerate(g['entries'])]
            payload[(fixdir, rel)] = nb
        else:
            arc = parse_arc(raw)
            assert build_arc_bytes(arc) == raw, 'arc does not round-trip %s' % rel
            repl = {}
            for e in arc['entries']:
                if e.name in members:
                    g = parse_gmd_bytes(e.data)
                    assert build_gmd_bytes(g) == e.data, 'member does not round-trip %s' % e.name
                    for i, x in enumerate(g['entries']):
                        if entry_label(x, i) in members[e.name]:
                            x['text'] = members[e.name][entry_label(x, i)]
                    repl[e.name] = build_gmd_bytes(g)
            assert set(repl) == set(members), (set(members) - set(repl))
            nb = build_arc_bytes(arc, repl)
            chk = parse_arc(nb)
            old = {e.name: e for e in arc['entries']}
            same = 0
            for e in chk['entries']:
                o = old[e.name]
                if e.name in repl:
                    assert e.data == repl[e.name]
                else:
                    assert e.data == o.data and e.stored_data == o.stored_data and e.raw_name == o.raw_name \
                        and e.extension_hash == o.extension_hash, 'arc member changed: %s' % e.name
                    same += 1
            assert [e.name for e in chk['entries']] == [e.name for e in arc['entries']]
            out('arc %s: %d members, %d replaced %s, %d byte-identical (data, stored bytes, name, type); %d -> %d bytes'
                % (rel, len(chk['entries']), len(repl), sorted(repl), same, len(raw), len(nb)))
            payload[(fixdir, rel)] = nb
    out('STOP conditions: %d' % len(STOPS))
    for s in STOPS:
        out('  ' + s)
    if WRITE and not STOPS:
        for d in {v[2] for v in TITLES.values()}:
            if os.path.isdir(d):
                shutil.rmtree(d)
        for (fixdir, rel), nb in sorted(payload.items()):
            p = os.path.join(fixdir, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(nb)
            written[os.path.basename(fixdir)].append(rel)
        for k, v in sorted(written.items()):
            out('wrote %s: %d files' % (k, len(v)))
    else:
        out('nothing written (%s)' % ('dry run' if not WRITE else 'STOPPED'))


# ------------------------------------------------------------------------------------------------ txtcut re-lay
def txtcut_relay(text, adv, gained_rows, ek):
    """txtcut3_06_1_c0: each '- ' item on its own row, word-wrapped at 365 px (balanced the way
    txtcut_fix/apply_txtcut_rewrap.py lays every other txtcut page), heading + blank row kept byte for byte.
    Applied only if the whole entry fits in 10 rows (row index 0-9)."""
    EOL = '\r\n'
    rows = text.split(EOL)
    head, blank, flow = rows[0], rows[1], rows[2:]
    assert blank == '' and not TAGS.search(text), 'unexpected txtcut shape'
    body = ' '.join(r.strip() for r in flow)
    items = re.split(r'(?<=[.!?]) (?=- )', body)
    out()
    out('TXTCUT re-lay %s %s: %d items' % (ek[2], ek[3], len(items)))

    def px(s):
        return P.px(s.rstrip(), adv)

    def greedy(words, limit):
        o, cur = [], ''
        for w in words:
            t = (cur + ' ' + w) if cur else w
            if px(t) <= limit or not cur:
                cur = t
            else:
                o.append(cur)
                cur = w
        if cur:
            o.append(cur)
        return o

    def balanced(words):
        n = len(greedy(words, TXTCUT_LIMIT))
        lo, hi = max(px(w) for w in words), TXTCUT_LIMIT
        while lo < hi:
            mid = (lo + hi) // 2
            if len(greedy(words, mid)) <= n:
                hi = mid
            else:
                lo = mid + 1
        return greedy(words, lo)

    new_rows = [head, blank]
    greedy_rows = [head, blank]
    for it in items:
        new_rows += balanced(it.split())
        greedy_rows += greedy(it.split(), TXTCUT_LIMIT)
    out('  rows: shipped %d (index 0-%d), re-laid %d (greedy at 365 would also be %d); budget 10'
        % (len(rows), len(rows) - 1, len(new_rows), len(greedy_rows)))
    for k, r in enumerate(new_rows):
        out('   %d %4d %r' % (k, px(r), r))
    assert ' '.join(' '.join(new_rows[2:]).split()) == ' '.join(body.split()), 'words changed'
    if len(new_rows) > 10 or max(px(r) for r in new_rows[2:]) > TXTCUT_LIMIT:
        out('  DOES NOT FIT: left as shipped')
        return None
    for k, r in enumerate(new_rows):
        if k >= 2:
            gained_rows.append((px(r), 0, TXTCUT_LIMIT, ek[0], ek[1], ek[2], ek[3], 0, k, r))
            if px(r) > TXTCUT_LIMIT:
                stop('txtcut row over 365')
    out('  FITS: applied')
    return EOL.join(new_rows)


if __name__ == '__main__':
    main()
