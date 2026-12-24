# -*- coding: utf-8 -*-
"""SPEC_A_text build: TRIM and SIZE LayeredFS test trees (NOT A RELEASE).
Base = ../_trees/T1base/c0 and ../_trees/T2base/c0 (extracted from Final/_CURRENT TGAA1-base-3.3.12.cia and
TGAA2-base-1.0.26.cia; read-only). Output = build_text/{TRIM,SIZE}/{TGAA1,TGAA2}/romfs/<romfs path>.
Method copied from model_tests/_widgetsweep/probe/probe_build.py: null round-trip of every touched gmd first,
re-parse every output from disk and diff against base, changed (index,label) set == intended set, untouched arc
members byte-identical.
"""
import csv
import difflib
import hashlib
import os
import re
import shutil
import sys

BT = (os.environ['TGAA_ROOT'] + r'/_gaps/issue1_20261007/build_text/')
AUD = (os.environ['TGAA_ROOT'] + r'/_gaps/issue1_20261007/')
sys.path.insert(0, BT)
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/_gaps/spacing_audit_20261001'))
sys.stdout.reconfigure(encoding='utf-8')
import wlib  # noqa: E402
import importlib.util  # noqa: E402
_sp = importlib.util.spec_from_file_location('spacing_audit', (os.environ['TGAA_ROOT'] + r'/_gaps/spacing_audit_20261001/audit.py'))
SPACING = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(SPACING)
assert hasattr(SPACING, 'row_checks')
from edits_data import DECIDED, TRIM  # noqa: E402
from dgs2tool.arc import parse_arc, build_arc_bytes  # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes  # noqa: E402

SRC = {'TGAA1': AUD + '_trees/T1base/c0/', 'TGAA2': AUD + '_trees/T2base/c0/'}
G2 = {'T1': 'TGAA1', 'T2': 'TGAA2'}
CRLF = '\r\n'
LIM = 305
SUFFIX = '<E023><PAGE>\r\n<E001>'
TAG = re.compile(r'<[^>]*>')
SIZE_TAG = re.compile(r'</?SIZE[^>]*>')
OVR = re.compile(r'((?:<[^>]*>)+)([^<]*)(' + re.escape(SUFFIX) + r')', re.S)
LOG = []


def P(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    LOG.append(s)


def load_gmd_bytes(b, what):
    d = parse_gmd_bytes(b)
    assert build_gmd_bytes(d) == b, 'null round-trip failed ' + what
    return d


def set_text(doc, idx, new):
    e = doc['entries'][idx]
    old = e.get('text')
    e['text'] = new
    e.pop('text_hex', None)
    return old


def by_label(doc, label):
    idx = [i for i, e in enumerate(doc['entries']) if e.get('label') == label]
    assert len(idx) == 1, (label, idx)
    return idx[0]


def diff_docs(base, new):
    assert len(base['entries']) == len(new['entries'])
    out = []
    for i, (a, b) in enumerate(zip(base['entries'], new['entries'])):
        assert a.get('label') == b.get('label')
        if a.get('text') != b.get('text'):
            out.append((i, a.get('label')))
    return out


def word_delta(old, new):
    a, b = old.split(), new.split()
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    rem = add = 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal':
            rem += i2 - i1
            add += j2 - j1
    return rem, add


# ------------------------------------------------------------------ overlay set
rows_tsv = list(csv.DictReader(open(AUD + 'overlay_E541_rows.tsv', encoding='utf-8'), delimiter='\t'))
DEFECT = sorted({(r['game'], r['file'], r['label']) for r in rows_tsv if r['flag'] in ('WIDE', '3RD_ROW')})
P('defective overlay entries from overlay_E541_rows.tsv:', len(DEFECT))
assert len(DEFECT) == 46

script_docs = {}      # (game, file) -> (base bytes, base doc)
for g, f, l in DEFECT:
    if (g, f) not in script_docs:
        p = SRC[G2[g]] + 'script/_output/' + f + '_jpn.gmd'
        b = open(p, 'rb').read()
        script_docs[(g, f)] = (b, load_gmd_bytes(b, p))
P('null round-trip OK for', len(script_docs), 'script gmds')

# independent re-derivation of the defect set from the base gmds (not from the tsv)
mine = set()
all_e541 = 0
for (g, f), (b, d) in script_docs.items():
    for i, e in enumerate(d['entries']):
        t = e.get('text') or ''
        if '<E541' not in t:
            continue
        all_e541 += 1
        m = OVR.fullmatch(t)
        assert m, (f, e.get('label'), t)
        rows = m.group(2).split(CRLF)
        assert '\n' not in ''.join(rows) and '\r' not in ''.join(rows), 'bare LF/CR inside an overlay entry'
        if len(rows) > 2 or max(wlib.w(g, r) for r in rows) > 309:
            mine.add((g, f, e.get('label')))
P('re-derived from base gmds (rows>2 or a row>309, 3 width routes):', len(mine), 'of', all_e541, 'E541 entries in these 8 files; equal to tsv set:', mine == set(DEFECT))
assert mine == set(DEFECT)

plan = {}   # (g,f,l) -> dict
for g, f, l in DEFECT:
    b, d = script_docs[(g, f)]
    i = by_label(d, l)
    old = d['entries'][i]['text']
    m = OVR.fullmatch(old)
    pre, body, suf = m.group(1), m.group(2), m.group(3)
    old_rows = body.split(CRLF)
    words = ' '.join(old_rows).split()
    assert ' '.join(words) == ' '.join(old_rows), 'irregular spacing in ' + l
    sp = wlib.splits(g, words)
    fits = [x for x in sp if max(x[3], x[4]) <= LIM]
    best = min(sp, key=lambda x: (max(x[3], x[4]), x[0]))
    k0 = len(old_rows[0].split()) if len(old_rows) == 2 else None
    ent = dict(g=g, f=f, l=l, i=i, old=old, pre=pre, suf=suf, old_rows=old_rows, best=best)
    if fits:
        if k0 is not None:
            pick = min(fits, key=lambda x: (abs(x[0] - k0), max(x[3], x[4])))
            ent['moves'] = abs(pick[0] - k0)
        else:
            pick = min(fits, key=lambda x: (max(x[3], x[4]), x[0]))
            ent['moves'] = None
        ent['method'] = 'REBREAK'
        ent['trim_rows'] = [pick[1], pick[2]]
        ent['size_rows'] = [pick[1], pick[2]]
        ent['size_n'] = None
    else:
        key = (g, f, l)
        if key in DECIDED:
            ent['method'] = 'TRIM_DECIDED'
            ent['trim_rows'] = list(DECIDED[key])
            ent['alt'] = None
            ent['why'] = 'decided (spec / review reply), verbatim'
        else:
            assert key in TRIM, ('no trim wording for', key)
            ch_rows, alt, why = TRIM[key]
            ent['method'] = 'TRIM'
            ent['trim_rows'] = list(ch_rows)
            asp = wlib.splits(g, alt.split())
            af = [x for x in asp if max(x[3], x[4]) <= LIM]
            assert af, ('alt does not fit', key, alt)
            ap = min(af, key=lambda x: (max(x[3], x[4]), x[0]))
            ent['alt'] = [ap[1], ap[2]]
            ent['why'] = why
        rem, add = word_delta(' '.join(old_rows), ' '.join(ent['trim_rows']))
        ent['rem'], ent['add'] = rem, add
        ent['net'] = len(' '.join(old_rows).split()) - len(' '.join(ent['trim_rows']).split())
        # HARD = more than 4 words must go (net), decided wordings excluded (already taken)
        ent['hard'] = ent['method'] == 'TRIM' and ent['net'] > 4
        mx = max(best[3], best[4])
        ent['size_rows'] = [best[1], best[2]]
        if round(mx * 0.88, 1) <= LIM:
            ent['size_n'] = 12
        elif round(mx * 0.78, 1) <= LIM:
            ent['size_n'] = 11
        else:
            ent['size_n'] = 'HARD'
    plan[(g, f, l)] = ent

# every TRIM/DECIDED key is used, and nothing extra
used = {k for k, e in plan.items() if e['method'] != 'REBREAK'}
assert used == set(TRIM) | set(DECIDED), (used ^ (set(TRIM) | set(DECIDED)))


def overlay_text(ent, variant):
    if variant == 'TRIM':
        rows = ent['trim_rows']
        return ent['pre'] + CRLF.join(rows) + ent['suf']
    rows = ent['size_rows']
    if ent['size_n'] in (11, 12):
        rows = ['<SIZE %d>%s</SIZE>' % (ent['size_n'], r) for r in rows]
    return ent['pre'] + CRLF.join(rows) + ent['suf']


# ------------------------------------------------------------------ item 1 (txtcut1) and item 5 (movie_subtitle)
ITEM1_NEW_BODY = ['  Damage to the cervical vertebrae resulting',
                  "  in instant death. The victim's neck was almost",
                  '  certainly broken by a strong blow to the area.',
                  '  No obvious external injuries or traces of poison.']
arc_rel = 'archive/msg_cmn_jpn.arc'
arc_b = open(SRC['TGAA1'] + arc_rel, 'rb').read()
arc = parse_arc(arc_b)
assert build_arc_bytes(arc) == arc_b, 'arc shell round-trip'
members = {e.name: e.data for e in arc['entries']}
tx_b = members['msg/txtcut1_jpn.gmd']
td = load_gmd_bytes(tx_b, 'txtcut1')
i1 = by_label(td, 'txtcut1_05_00_c0')
old1 = td['entries'][i1]['text']
old1_rows = old1.split(CRLF)
assert len(old1_rows) == 10 and '\n' not in ''.join(old1_rows)
new1_rows = old1_rows[:5] + ITEM1_NEW_BODY
assert new1_rows[5] == old1_rows[5]
new1 = CRLF.join(new1_rows)
set_text(td, i1, new1)
new_tx_b = build_gmd_bytes(td)
new_arc_b = build_arc_bytes(arc, {'msg/txtcut1_jpn.gmd': new_tx_b})
P('item1: arc round-trip OK, txtcut1 null round-trip OK, entry', i1, 'rows', len(old1_rows), '->', len(new1_rows))

ms_rel = 'msg/movie_subtitle_jpn.gmd'
ms_b = open(SRC['TGAA1'] + ms_rel, 'rb').read()
md = load_gmd_bytes(ms_b, ms_rel)
for k in (38, 77):
    assert md['entries'][k]['text'] == 'Invalid Message', k
    set_text(md, k, ' ')
new_ms_b = build_gmd_bytes(md)
P('item5: movie_subtitle null round-trip OK; size', len(ms_b), '->', len(new_ms_b), '(expected -28)')
assert len(new_ms_b) == len(ms_b) - 28

# ------------------------------------------------------------------ write trees
EXPECT = {}   # (variant, game, rel or rel::member) -> set((idx,label))
for variant in ('TRIM', 'SIZE'):
    root = BT + variant + '/'
    if os.path.isdir(root):
        shutil.rmtree(root)
    for game in ('TGAA1', 'TGAA2'):
        os.makedirs(root + game + '/romfs', exist_ok=True)
    out = lambda game, rel: root + game + '/romfs/' + rel  # noqa: E731
    # item 1 + 5 (TGAA1 only, identical in both trees)
    os.makedirs(os.path.dirname(out('TGAA1', arc_rel)), exist_ok=True)
    open(out('TGAA1', arc_rel), 'wb').write(new_arc_b)
    EXPECT[(variant, 'TGAA1', arc_rel + '::msg/txtcut1_jpn.gmd')] = {(i1, 'txtcut1_05_00_c0')}
    os.makedirs(os.path.dirname(out('TGAA1', ms_rel)), exist_ok=True)
    open(out('TGAA1', ms_rel), 'wb').write(new_ms_b)
    EXPECT[(variant, 'TGAA1', ms_rel)] = {(38, '38'), (77, '77')}
    # overlay
    for (g, f), (b, d0) in script_docs.items():
        d = parse_gmd_bytes(b)
        exp = set()
        for (g2, f2, l), ent in plan.items():
            if (g2, f2) != (g, f):
                continue
            set_text(d, ent['i'], overlay_text(ent, variant))
            exp.add((ent['i'], l))
        rel = 'script/_output/' + f + '_jpn.gmd'
        os.makedirs(os.path.dirname(out(G2[g], rel)), exist_ok=True)
        open(out(G2[g], rel), 'wb').write(build_gmd_bytes(d))
        EXPECT[(variant, G2[g], rel)] = exp

# ------------------------------------------------------------------ verification 1: re-parse from disk, diff vs base
P('== V1 re-parse every output from disk and diff against base')
total_changed = {}
for variant in ('TRIM', 'SIZE'):
    n_entries = 0
    files = []
    for game in ('TGAA1', 'TGAA2'):
        r = BT + variant + '/' + game + '/romfs/'
        for dp, _dn, fn in os.walk(r):
            for x in fn:
                files.append((game, os.path.relpath(os.path.join(dp, x), r).replace('\\', '/')))
    exp_files = sorted({(k[1], k[2].split('::')[0]) for k in EXPECT if k[0] == variant})
    P(' ', variant, 'files on disk', len(files), 'expected', len(exp_files), 'equal:', sorted(files) == exp_files)
    assert sorted(files) == exp_files
    for game, rel in sorted(files):
        nb = open(BT + variant + '/' + game + '/romfs/' + rel, 'rb').read()
        bb = open(SRC[game] + rel, 'rb').read()
        if rel.endswith('.arc'):
            na, ba = parse_arc(nb), parse_arc(bb)
            assert [e.name for e in na['entries']] == [e.name for e in ba['entries']]
            changed = []
            for ne, be in zip(na['entries'], ba['entries']):
                if ne.data == be.data:
                    continue
                changed.append(ne.name)
                got = set(diff_docs(parse_gmd_bytes(be.data), parse_gmd_bytes(ne.data)))
                assert got == EXPECT[(variant, game, rel + '::' + ne.name)], (ne.name, got)
                n_entries += len(got)
                P('   %s %s %s::%s changed %s OK' % (variant, game, rel, ne.name, sorted(got)))
            P('   %s %s %s: %d members, %d changed, %d byte-identical' % (variant, game, rel, len(na['entries']), len(changed), len(na['entries']) - len(changed)))
            assert changed == ['msg/txtcut1_jpn.gmd']
        else:
            got = set(diff_docs(parse_gmd_bytes(bb), parse_gmd_bytes(nb)))
            assert got == EXPECT[(variant, game, rel)], (rel, got ^ EXPECT[(variant, game, rel)])
            n_entries += len(got)
            P('   %s %s %s changed %d entries, equal to intended set: True (%d entries in file)' % (variant, game, rel, len(got), len(parse_gmd_bytes(nb)['entries'])))
    total_changed[variant] = n_entries
    P('  ', variant, 'total changed entries', n_entries, '(46 overlay + 1 txtcut + 2 movie_subtitle = 49)')
    assert n_entries == 49

# ------------------------------------------------------------------ verification 2..5 on the strings read back from disk
P('== V2 widths of every changed row, 3 routes (A meas.py, B pxwidth.advances, C own GFD reader)')
readback = {}
for variant in ('TRIM', 'SIZE'):
    for (g, f), _ in script_docs.items():
        rel = 'script/_output/' + f + '_jpn.gmd'
        d = parse_gmd_bytes(open(BT + variant + '/' + G2[g] + '/romfs/' + rel, 'rb').read())
        for (g2, f2, l), ent in plan.items():
            if (g2, f2) == (g, f):
                readback[(variant, g, f, l)] = d['entries'][ent['i']]['text']
row_checks = 0
worst = {}
for (variant, g, f, l), t in readback.items():
    ent = plan[(g, f, l)]
    m = OVR.fullmatch(SIZE_TAG.sub('', t)) if variant == 'SIZE' else OVR.fullmatch(t)
    assert m, (variant, l)
    rows = m.group(2).split(CRLF)
    assert len(rows) == 2, (variant, l, rows)
    factor = 1.0
    if variant == 'SIZE' and ent['size_n'] == 12:
        factor = 0.88
    elif variant == 'SIZE' and ent['size_n'] == 11:
        factor = 0.78
    for r in rows:
        a, b, c = wlib.widths3(g, r)
        assert a == b == c, (r, a, b, c)
        assert not wlib.missing(g, r), (r, wlib.missing(g, r))
        mod = a * factor
        assert mod <= LIM, (variant, l, r, a, mod)
        row_checks += 1
        worst[variant] = max(worst.get(variant, 0), mod)
P('  overlay rows checked', row_checks, '(2 variants x 46 entries x 2 rows = 184); all three routes equal; every row <=', LIM,
  'modelled; widest TRIM %.1f, widest SIZE (modelled) %.1f' % (worst['TRIM'], worst['SIZE']))
assert row_checks == 184

# item 1 widths (T1 font, limit 373)
td_r = parse_gmd_bytes(parse_arc(open(BT + 'TRIM/TGAA1/romfs/' + arc_rel, 'rb').read())['entries'][[e.name for e in arc['entries']].index('msg/txtcut1_jpn.gmd')].data)
t1 = td_r['entries'][i1]['text']
r1 = t1.split(CRLF)
P('  item1 rows', len(r1), '; rows 1-6 unchanged:', r1[:6] == old1_rows[:6])
assert len(r1) == 9 and r1[:6] == old1_rows[:6]
for k, r in enumerate(r1):
    a, b, c = wlib.widths3('T1', r)
    assert a == b == c and a <= 373
    P('    row %d  %3d/%3d/%3d  %r' % (k + 1, a, b, c, r))
ms_r = parse_gmd_bytes(open(BT + 'TRIM/TGAA1/romfs/' + ms_rel, 'rb').read())
P('  item5 entries 38/77 now', repr(ms_r['entries'][38]['text']), repr(ms_r['entries'][77]['text']))
raw = open(BT + 'TRIM/TGAA1/romfs/' + ms_rel, 'rb').read()
P('  item5 raw bytes around 38:', raw[raw.index(b'building before.'):raw.index(b'building before.') + 24])
P('  item5 raw bytes around 77:', raw[raw.index(b'Of course there will.'):raw.index(b'Of course there will.') + 30])
assert b'building before.\x00 \x00And look' in raw and b'Of course there will.\x00 \x00But whatever' in raw
for v in ('TRIM', 'SIZE'):
    assert open(BT + v + '/TGAA1/romfs/' + ms_rel, 'rb').read() == raw
    assert open(BT + v + '/TGAA1/romfs/' + arc_rel, 'rb').read() == new_arc_b

P('== V4 decided wordings byte-exact; control tags unchanged')
for key, rows in DECIDED.items():
    t = readback[('TRIM',) + key]
    want = plan[key]['pre'] + CRLF.join(rows) + plan[key]['suf']
    P('  ', key[2], 'byte-exact:', t.encode('utf-8') == want.encode('utf-8'), '| rows', [r for r in OVR.fullmatch(t).group(2).split(CRLF)])
    assert t.encode('utf-8') == want.encode('utf-8')
tag_ok = 0
for (variant, g, f, l), t in readback.items():
    old = plan[(g, f, l)]['old']
    new_tags = TAG.findall(t)
    if variant == 'SIZE':
        sz = [x for x in new_tags if SIZE_TAG.fullmatch(x)]
        n = plan[(g, f, l)]['size_n']
        assert sz == ([] if n is None else ['<SIZE %d>' % n, '</SIZE>'] * 2), (l, sz)
        new_tags = [x for x in new_tags if not SIZE_TAG.fullmatch(x)]
    assert new_tags == TAG.findall(old), (variant, l)
    mo, mn = OVR.fullmatch(old), OVR.fullmatch(SIZE_TAG.sub('', t))
    assert mo.group(1) == mn.group(1) and mo.group(3) == mn.group(3), 'prefix/suffix moved ' + l
    tag_ok += 1
P('  tag sequence identical (SIZE tags aside) and prefix/suffix byte-identical in', tag_ok, 'overlay entries (92)')
assert TAG.findall(t1) == TAG.findall(old1) == []
assert tag_ok == 92

P('== V5 dashes, double spaces, row-edge spaces, spacing-audit row_checks (new hits only)')
DASH = ('\u2013', '\u2014', '\u2012', '\u2015', '\u2212')
issues = []
def scan_rows(label, old_rows, new_rows, allow_lead=False):
    for r in new_rows:
        if any(c in r for c in DASH) and not any(c in ''.join(old_rows) for c in DASH):
            issues.append((label, 'dash', r))
        if '  ' in r.strip():
            issues.append((label, 'double space', r))
        if r != r.rstrip():
            issues.append((label, 'trailing space', r))
        if r != r.lstrip() and not (allow_lead and r.startswith('  ') and not r.startswith('   ')):
            issues.append((label, 'leading space', r))
    old_hits = sorted((h[0], h[4]) for r in old_rows for h in SPACING.row_checks(r))
    new_hits = sorted((h[0], h[4]) for r in new_rows for h in SPACING.row_checks(r))
    extra = list((collections_counter(new_hits) - collections_counter(old_hits)).elements())
    if extra:
        issues.append((label, 'spacing-audit new hits', extra))
import collections  # noqa: E402
collections_counter = collections.Counter
for (variant, g, f, l), t in readback.items():
    m = OVR.fullmatch(SIZE_TAG.sub('', t))
    scan_rows('%s %s %s' % (variant, f, l), plan[(g, f, l)]['old_rows'], m.group(2).split(CRLF))
    # doubled words / balance through the audit's entry_checks on the visible text
scan_rows('item1', old1_rows, r1, allow_lead=True)
P('  issues:', issues if issues else 'none')

# ------------------------------------------------------------------ tables
def wrow(g, rows):
    return '/'.join(str(wlib.w(g, r)) for r in rows)

with open(BT + 'edits_trim.tsv', 'w', encoding='utf-8', newline='\n') as fh:
    fh.write('game\tfile\tlabel\tindex\tmethod\tbefore\tbefore_widths\tchosen\tchosen_widths\talt\talt_widths\twords_net_dropped\twords_in_changed_spans_old/new\tHARD\twhy\n')
    for k in sorted(plan):
        e = plan[k]
        if e['method'] == 'REBREAK':
            continue
        fh.write('\t'.join(map(str, [e['g'], e['f'], e['l'], e['i'], e['method'], ' | '.join(e['old_rows']), wrow(e['g'], e['old_rows']),
                                     ' | '.join(e['trim_rows']), wrow(e['g'], e['trim_rows']),
                                     ' | '.join(e['alt']) if e.get('alt') else '', wrow(e['g'], e['alt']) if e.get('alt') else '',
                                     e['net'], '%d/%d' % (e['rem'], e['add']), 'HARD' if e['hard'] else '', e['why']])) + '\n')
with open(BT + 'edits_rebreak.tsv', 'w', encoding='utf-8', newline='\n') as fh:
    fh.write('game\tfile\tlabel\tindex\tbefore\tbefore_widths\tafter\tafter_widths\tword_moves\n')
    for k in sorted(plan):
        e = plan[k]
        if e['method'] != 'REBREAK':
            continue
        fh.write('\t'.join(map(str, [e['g'], e['f'], e['l'], e['i'], ' | '.join(e['old_rows']), wrow(e['g'], e['old_rows']),
                                     ' | '.join(e['trim_rows']), wrow(e['g'], e['trim_rows']), e['moves']])) + '\n')
with open(BT + 'edits_size.tsv', 'w', encoding='utf-8', newline='\n') as fh:
    fh.write('game\tfile\tlabel\tindex\tmethod\tbefore\tbefore_widths\tafter_rows\tafter_raw_widths\tfactor\tafter_modelled_widths\n')
    for k in sorted(plan):
        e = plan[k]
        n = e['size_n']
        fac = {12: 0.88, 11: 0.78, None: 1.0}.get(n, 1.0)
        raw_w = [wlib.w(e['g'], r) for r in e['size_rows']]
        fh.write('\t'.join(map(str, [e['g'], e['f'], e['l'], e['i'], 'REBREAK' if n is None else ('SIZE%s' % n if n != 'HARD' else 'HARD'),
                                     ' | '.join(e['old_rows']), wrow(e['g'], e['old_rows']), ' | '.join(e['size_rows']),
                                     '/'.join(map(str, raw_w)), fac, '/'.join('%.1f' % (x * fac) for x in raw_w)])) + '\n')

cnt = collections.Counter(e['method'] for e in plan.values())
cnt_size = collections.Counter(('SIZE%s' % e['size_n']) if e['size_n'] else 'REBREAK' for e in plan.values())
hard = [k for k, e in plan.items() if e.get('hard')]
P('== counts')
P('  TRIM tree:', dict(cnt), 'HARD:', hard)
P('  SIZE tree:', dict(cnt_size))
P('  net words dropped per trimmed entry:', sorted(((e['net'], k[1], k[2]) for k, e in plan.items() if 'net' in e), reverse=True))
P('== output hashes (sha256)')
for variant in ('TRIM', 'SIZE'):
    for game in ('TGAA1', 'TGAA2'):
        r = BT + variant + '/' + game + '/romfs/'
        for dp, _dn, fn in os.walk(r):
            for x in sorted(fn):
                p = os.path.join(dp, x)
                P('  %s %s %s %s' % (variant, game, os.path.relpath(p, r).replace('\\', '/'), hashlib.sha256(open(p, 'rb').read()).hexdigest()))
open(BT + 'build.log', 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')

# intended strings for the independent verifier (verify2.py)
import json  # noqa: E402
intended = []
for (variant, g, f, l), _t in readback.items():
    ent = plan[(g, f, l)]
    intended.append([variant, G2[g], 'script/_output/' + f + '_jpn.gmd', None, ent['i'], overlay_text(ent, variant)])
for variant in ('TRIM', 'SIZE'):
    intended.append([variant, 'TGAA1', arc_rel, 'msg/txtcut1_jpn.gmd', i1, new1])
    for k in (38, 77):
        intended.append([variant, 'TGAA1', ms_rel, None, k, ' '])
json.dump(intended, open(BT + 'intended.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
