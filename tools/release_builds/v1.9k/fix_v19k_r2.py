# -*- coding: utf-8 -*-
"""v1.9k ROUND 2 (SPEC_v19k.md "ROUND 2"): six more fixes applied ON TOP of the round-1 gmds.
Source per file: the round-1 fix_ copy if it exists, else the fresh (shipped) extraction. Each edit is an exact
substring replacement that must occur exactly once in its entry; the tag sequence of every edited entry must be
unchanged; row/page counts unchanged; changed rows measured (dialogue 345; BGM content: no wider than the widest
BGM*_CONTENT row already shipped in aoc00-aoc08; centred system rows only get shorter).
msg_cmn_jpn.arc is rebuilt FROM THE SHIPPED arc with every changed member (round 1 + round 2) and every other member
proven byte-identical. Round-1 fix dirs are snapshotted first to _r1_fix_<title>/.
    python -B fix_v19k_r2.py [--write]   -> fix_v19k_r2_log.txt, fix_v19k_r2_edits.tsv
"""
import os, re, shutil, sys
G = os.environ['TGAA_ROOT']
sys.path.insert(0, G + '/dlc_icons/tgaa2-en-patch')
sys.path.insert(0, G + '/testimony_pipeline')
sys.stdout.reconfigure(encoding='utf-8')
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes   # noqa: E402
from dgs2tool.arc import parse_arc, build_arc_bytes         # noqa: E402
import pxwidth as P                                         # noqa: E402

W = G + '/Final/_new/v1.9k_work'
WRITE = '--write' in sys.argv
ADV1 = P.advances(W + '/font00_built_t1.gfd')      # == shipped TGAA1 font00 (proof 4); DLC uses the base font
ADV2 = P.advances(W + '/font00_built_t2.gfd')
EN = '\u2013'
ARC = 'content0/archive/msg_cmn_jpn.arc'
# (fix#, title, rel file, arc member or None, label, old, new)
EDITS = [
    (1, 't2upd', ARC, 'msg/system_jpn.gmd', 'DLC_COSTUME_ERROR_CHR010', 'find Sherlock\r\n', 'find Herlock\r\n'),
    (1, 't2upd', ARC, 'msg/system_jpn.gmd', 'DLC_COSTUME_ERROR_CHR010_EJECTED', 'back to Sherlock\r\n', 'back to Herlock\r\n'),
    (2, 't1dlc', 'content15/script/sce07_c013_0001_jpn.gmd', None, 'L_START', 'seat of judgment<E003 4>', 'seat of judgement<E003 4>'),
    (3, 't1dlc', 'content2/script/sce07_c000_0000_jpn.gmd', None, 'L_EVENT_2', 'how you - and\r\n', 'how you ' + EN + ' and\r\n'),
    (3, 't1dlc', 'content2/script/sce07_c000_0000_jpn.gmd', None, 'L_EVENT_2', 'all of us - came', 'all of us ' + EN + ' came'),
    (3, 't1dlc', 'content15/script/sce07_c013_0001_jpn.gmd', None, 'L_START', 'something like that--\r\n', 'something like that' + EN + '\r\n'),
    (4, 't1dlc', 'content6/msg/aoc04_jpn.gmd', None, 'BGM1_CONTENT', "Iris's'Iris Wilson", "Iris's 'Iris Wilson"),
    (4, 't1dlc', 'content6/msg/aoc04_jpn.gmd', None, 'BGM1_CONTENT', "Biographer'theme", "Biographer' theme"),
    (4, 't1dlc', 'content8/msg/aoc06_jpn.gmd', None, 'BGM1_CONTENT', "Law'theme", "Law' theme"),
    (4, 't1dlc', 'content9/msg/aoc07_jpn.gmd', None, 'BGM1_CONTENT', "End'theme", "End' theme"),
    (5, 't1dlc', 'content15/script/sce07_c013_0003_jpn.gmd', None, 'L_FLASH_END_00_00', '<E007>(<E014> [<E005>', '<E007>(<E014>[<E005>'),
    (6, 't1upd', ARC, 'msg/system_jpn.gmd', 'BUY_SCENARIO', '<CNTR> This content can now be', '<CNTR>This content can now be'),
    (6, 't2upd', ARC, 'msg/system_jpn.gmd', 'BUY_SCENARIO', '<CNTR> This content can now be', '<CNTR>This content can now be'),
]
TAG = re.compile(r'<[^>]*>')
SPLIT = re.compile(r'(?=<E041)|<PAGE>')
log = open(W + '/fix_v19k_r2_log.txt', 'w', encoding='utf-8', newline='\n')
tsv = open(W + '/fix_v19k_r2_edits.tsv', 'w', encoding='utf-8', newline='')
tsv.write('fix\ttitle\tfile\tlabel\tpage\trow\tbefore\tafter\tpx_before\tpx_after\tlimit\n')
STOPS = []


def out(s=''):
    print(s)
    log.write(s + '\n')


def rows_of(text):
    return [[TAG.sub('', r) for r in p.split('\r\n')] for p in SPLIT.split(text)]


# BGM width gate: widest BGM*_CONTENT row already shipped in aoc00-aoc08 (TGAA1 DLC, fresh tree)
bgm_max = (0, '')
for dp, _, fs in os.walk(W + '/fresh_t1dlc'):
    for f in fs:
        m = re.match(r'aoc0([0-8])_jpn\.gmd$', f)
        if not m:
            continue
        for e in parse_gmd_bytes(open(os.path.join(dp, f), 'rb').read())['entries']:
            if re.match(r'BGM\d+_CONTENT$', e['label'] or '') and e['text']:
                for r in sum(rows_of(e['text']), []):
                    w = P.px(r.rstrip(), ADV1)
                    if w > bgm_max[0]:
                        bgm_max = (w, '%s %s %r' % (f, e['label'], r))
out('BGM width gate: widest shipped BGM*_CONTENT row in aoc00-aoc08 = %d px (%s)' % bgm_max)

# group edits by file
files = {}
for ed in EDITS:
    files.setdefault((ed[1], ed[2]), []).append(ed)
payload = {}
counts = {}
for (title, rel), eds in sorted(files.items()):
    fresh = os.path.join(W, 'fresh_' + title, *rel.split('/'))
    r1 = os.path.join(W, 'fix_' + title, *rel.split('/'))
    adv = ADV2 if title == 't2upd' else ADV1
    shipped_raw = open(fresh, 'rb').read()
    cur_raw = open(r1, 'rb').read() if os.path.exists(r1) else shipped_raw
    out('== %s %s (source: %s)' % (title, rel, 'round-1 fix copy' if os.path.exists(r1) else 'shipped'))
    if rel.endswith('.arc'):
        ship_arc, cur_arc = parse_arc(shipped_raw), parse_arc(cur_raw)
        assert build_arc_bytes(ship_arc) == shipped_raw, 'shipped arc does not round-trip'
        members = {e.name: e.data for e in cur_arc['entries']}
    else:
        members = {None: cur_raw}
    new_members = {}
    for mem in sorted({ed[3] for ed in eds}, key=str):
        g = parse_gmd_bytes(members[mem])
        assert build_gmd_bytes(g) == members[mem], 'gmd does not round-trip %s %s' % (rel, mem)
        for ed in [x for x in eds if x[3] == mem]:
            fix, _, _, _, label, old, new = ed
            ents = [e for e in g['entries'] if e['label'] == label]
            assert len(ents) == 1, (rel, mem, label)
            e = ents[0]
            t0 = e['text']
            n = t0.count(old)
            if n != 1:
                STOPS.append('fix %d %s %s %s: %r found %d times' % (fix, rel, mem, label, old, n))
                continue
            t1 = t0.replace(old, new)
            assert TAG.findall(t0) == TAG.findall(t1), 'tag sequence changed'
            ra, rb = rows_of(t0), rows_of(t1)
            assert [len(p) for p in ra] == [len(p) for p in rb], 'row/page count changed'
            lim = bgm_max[0] if label.startswith('BGM') else (365 if 'system_jpn' in str(mem) else 345)
            for pi, (pa, pb) in enumerate(zip(ra, rb)):
                for ri, (x, y) in enumerate(zip(pa, pb)):
                    if x != y:
                        wx, wy = P.px(x.rstrip(), adv), P.px(y.rstrip(), adv)
                        tsv.write('%d\t%s\t%s%s\t%s\t%d\t%d\t%s\t%s\t%d\t%d\t%d\n' % (fix, title, rel, '::' + mem if mem else '', label,
                                                                                      pi, ri, x, y, wx, wy, lim))
                        out('  fix %d %s p%d r%d: %r (%d px) -> %r (%d px), limit %d' % (fix, label, pi, ri, x, wx, y, wy, lim))
                        if wy > lim and wy > wx:
                            STOPS.append('fix %d %s %s row over limit: %d > %d' % (fix, rel, label, wy, lim))
                        if 'system_jpn' in str(mem) and wy > wx:
                            STOPS.append('fix %d centred system row got wider' % fix)
            e['text'] = t1
            counts[fix] = counts.get(fix, 0) + 1
        new_members[mem] = build_gmd_bytes(g)
    if rel.endswith('.arc'):
        repl = {e.name: e.data for e in cur_arc['entries'] if e.data != {x.name: x.data for x in ship_arc['entries']}[e.name]}
        repl.update({k: v for k, v in new_members.items()})
        nb = build_arc_bytes(ship_arc, repl)
        chk = parse_arc(nb)
        same = 0
        for a, b in zip(ship_arc['entries'], chk['entries']):
            assert a.name == b.name
            if b.name in repl:
                assert b.data == repl[b.name]
            else:
                assert a.data == b.data and a.stored_data == b.stored_data and a.raw_name == b.raw_name
                same += 1
        out('  arc rebuilt from the SHIPPED arc: %d members, replaced %s, %d byte-identical' % (len(chk['entries']), sorted(repl), same))
        payload[(title, rel)] = nb
    else:
        payload[(title, rel)] = new_members[None]
out('edits applied per fix: %s (expected 1:2, 2:1, 3:3, 4:4, 5:1, 6:2)' % dict(sorted(counts.items())))
out('STOP conditions: %d' % len(STOPS))
for s in STOPS:
    out('  ' + s)
if WRITE and not STOPS:
    for t in ('t1upd', 't1dlc', 't2upd'):
        snap = os.path.join(W, '_r1_fix_' + t)
        if not os.path.isdir(snap):
            shutil.copytree(os.path.join(W, 'fix_' + t), snap)
    for (title, rel), nb in sorted(payload.items()):
        p = os.path.join(W, 'fix_' + title, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(nb)
        out('wrote fix_%s/%s' % (title, rel))
else:
    out('nothing written (%s)' % ('dry run' if not WRITE else 'STOPPED'))
