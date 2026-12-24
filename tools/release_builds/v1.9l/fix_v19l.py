# -*- coding: utf-8 -*-
"""v1.9l ROUND 1 (SPEC _gaps/v19l/SPEC_v19l_r1.md): text fixes 1-4 + every staged picture fix, written as replacement
files into fix_<title>/contentN/... (only changed files; whole arcs where a member changed). Base for every edit: the
fresh extraction of the shipped CIAs (fresh_*), proven identical to _gaps/issue1_20261007/_trees (diff_fresh_vs_trees.txt).

Not here: the TGAA2 title atlas stamp (build_t2.py restamps 417 "ENG 1.0.26" -> "ENG 1.0.27"), the TGAA2 DLC costume
banner stamp and the TGAA1 DLC Episode 0 cover (219) stamp (their build scripts), the HOME banner (banner step).
So 417 and 219 are NOT written by this script; the build scripts take them from the staged files.

Arcs: parse the SHIPPED arc, assert build_arc_bytes(parsed) == shipped (null round trip), replace only the intended
members, re-parse and assert every other member is byte-identical (data, stored bytes, raw name).

ROUND 2 HOOKS (all empty / None in round 1; see BUILD_LOG "Hooks"):
  HOOK_UI_CMN_BASE[title]  a replacement UI_cmn_jpn.arc (Move list, from _gaps/issue1_20261007/build_gui/...) used as
                           the BASE arc instead of the shipped one; picture members (119 / 433) are then applied on top.
  HOOK_TEXT_EDITS          extra (title, rel, member-or-None, label, old, new) edits, e.g. place_jpn entries.
  HOOK_LOOSE_FILES         extra (title, rel, source path) whole-file replacements, e.g. juror-overlay script gmds
                           (TRIM or SIZE tree from build_text/).
  HOOK_PICTURES            extra (title, rel, member-or-None, staged .tex path) pictures, e.g. Dance plates.

    python -B fix_v19l.py [--write]   -> fix_v19l_log.txt, fix_v19l_text_rows.tsv
"""
import csv, hashlib, os, re, shutil, sys
G = os.environ['TGAA_ROOT']
sys.path.insert(0, G + '/dlc_icons/tgaa2-en-patch')
sys.path.insert(0, G + '/testimony_pipeline')
sys.stdout.reconfigure(encoding='utf-8')
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes   # noqa: E402
from dgs2tool.arc import parse_arc, build_arc_bytes         # noqa: E402
import pxwidth as P                                         # noqa: E402

W = G + '/Final/_new/v1.9l_work'
FX = G + '/_gaps/image_fix_20261009'
I1 = G + '/_gaps/issue1_20261007'
TRIM1 = I1 + '/build_text/TRIM/TGAA1/romfs'
WRITE = '--write' in sys.argv
MSG = 'content0/archive/msg_cmn_jpn.arc'
TITLES = ('t1upd', 't2upd', 't2dlc', 't1dlc')

# ---- round 2 hooks (empty in round 1) ----
HOOK_UI_CMN_BASE = {'t1upd': None, 't2upd': None}
HOOK_TEXT_EDITS = []
HOOK_LOOSE_FILES = []
HOOK_PICTURES = []

# pictures written by the build scripts (stamped there), not here
STAMPED_BY_BUILD = {('T2', '417'), ('PB', '219')}
SKIP = {('T2', '469')}               # HOME banner: banner step
EXTRA = {('T2', '443')}              # spec: stage 443_new.tex (option A)

R2 = '--r2' in sys.argv           # ROUND 2 (SPEC_v19l_r2.md): fill the hooks from hooks_r2.py; logs get an _r2 suffix
SFX = '_r2' if R2 else ''
log = open(W + '/fix_v19l%s_log.txt' % SFX, 'w', encoding='utf-8', newline='\n')
STOPS = []
if R2:
    import hooks_r2 as H
    HOOK_UI_CMN_BASE = H.HOOK_UI_CMN_BASE
    HOOK_TEXT_EDITS = H.HOOK_TEXT_EDITS
    STOPS += H.STOPS_R2


def out(s=''):
    print(s)
    log.write(s + '\n')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fresh(title, rel):
    return open(os.path.join(W, 'fresh_' + title, *rel.split('/')), 'rb').read()


TAG = re.compile(r'<[^>]*>')

# fonts for row widths: font00 from the SHIPPED UI_cmn_jpn.arc of each title
ADV = {}
for t in ('t1upd', 't2upd'):
    gfd = os.path.join(W, '_font00_%s.gfd' % t)
    P.font_from_arc(os.path.join(W, 'fresh_' + t, 'content0', 'archive', 'UI_cmn_jpn.arc'), gfd)
    ADV[t] = P.advances(gfd)

# ------------------------------------------------------------------ text edits
# (item, title, rel, member, label, old, new); each old must occur exactly once in its entry
trim_arc = parse_arc(open(TRIM1 + '/archive/msg_cmn_jpn.arc', 'rb').read())
trim_t1 = {e.name: e.data for e in trim_arc['entries']}
trim_txtcut1 = {e['label']: e['text'] for e in parse_gmd_bytes(trim_t1['msg/txtcut1_jpn.gmd'])['entries']}
ship_t1_msg = parse_arc(fresh('t1upd', MSG))
ship_txtcut1 = {e['label']: e['text'] for e in parse_gmd_bytes(
    {e.name: e.data for e in ship_t1_msg['entries']}['msg/txtcut1_jpn.gmd'])['entries']}
item1_old, item1_new = ship_txtcut1['txtcut1_05_00_c0'], trim_txtcut1['txtcut1_05_00_c0']
EDITS = [
    (1, 't1upd', MSG, 'msg/txtcut1_jpn.gmd', 'txtcut1_05_00_c0', item1_old, item1_new),
    (2, 't1upd', MSG, 'msg/txtcut2_jpn.gmd', 'txtcut2_00_0_c0', 'Brickmaker\r\n\r\nTime and Cause', 'Brickmaker\r\nTime and Cause'),
    (2, 't1upd', MSG, 'msg/txtcut3_jpn.gmd', 'txtcut3_06_1_c0', 'Additional Notes\r\n\r\n- The victim', 'Additional Notes\r\n- The victim'),
    (4, 't2upd', MSG, 'msg/txtcut4_jpn.gmd', 'txtcut5_06_01_c2', 'body.\r\n\r\n\r\n\r\n<RGHT>', 'body.\r\n\r\n\r\n<RGHT>'),
] + [tuple([9] + list(h)) for h in HOOK_TEXT_EDITS]
EXPECT_ROWS = {'txtcut1_05_00_c0': (10, 9), 'txtcut2_00_0_c0': (10, 9), 'txtcut3_06_1_c0': (10, 9), 'txtcut5_06_01_c2': (10, 9)}

payload = {}      # (title, rel) -> bytes
member_repl = {}  # (title, rel) -> {member: bytes}
if R2:
    for s in H.LOG:
        out('round 2: ' + s)
rows_tsv = open(W + '/fix_v19l%s_text_rows.tsv' % SFX, 'w', encoding='utf-8', newline='')
rows_tsv.write('item\ttitle\tfile\tlabel\trow_before\trow_after\ttext\tpx\n')
counts = {}
gm_cache = {}
for item, title, rel, mem, label, old, new in EDITS:
    key = (title, rel, mem)
    if key not in gm_cache:
        if mem is None:
            raw = fresh(title, rel)
        else:
            raw = {e.name: e.data for e in parse_arc(fresh(title, rel))['entries']}[mem]
        g = parse_gmd_bytes(raw)
        assert build_gmd_bytes(g) == raw, 'gmd does not round-trip %s %s' % (rel, mem)
        gm_cache[key] = g
    g = gm_cache[key]
    ents = [e for e in g['entries'] if e['label'] == label]
    assert len(ents) == 1, (rel, mem, label)
    e = ents[0]
    t0 = e['text']
    n = t0.count(old)
    if n != 1:
        STOPS.append('item %d %s %s: old found %d times' % (item, mem or rel, label, n))
        continue
    t1 = t0.replace(old, new)
    if TAG.findall(t0) != TAG.findall(t1):
        STOPS.append('item %d %s tag sequence changed' % (item, label))
    r0, r1 = t0.split('\r\n'), t1.split('\r\n')
    if label in EXPECT_ROWS and (len(r0), len(r1)) != EXPECT_ROWS[label]:
        STOPS.append('item %d %s rows %d -> %d, expected %s' % (item, label, len(r0), len(r1), EXPECT_ROWS[label]))
    vis0 = re.sub(r'\s+', '', TAG.sub('', t0))
    vis1 = re.sub(r'\s+', '', TAG.sub('', t1))
    out('item %d %s %s :: %s: rows %d -> %d; visible non-space characters identical: %s'
        % (item, title, mem or rel, label, len(r0), len(r1), vis0 == vis1))
    if item in (2, 4) and vis0 != vis1:
        STOPS.append('item %d %s visible text changed' % (item, label))
    adv = ADV['t2upd' if title.startswith('t2') else 't1upd']
    for i, row in enumerate(r1):
        w = P.px(TAG.sub('', row).rstrip(), adv)
        rows_tsv.write('%d\t%s\t%s\t%s\t%s\t%d\t%s\t%d\n' % (item, title, mem or rel, label, '', i, row, w))
        if w > 365 and '<SIZE' not in row:
            STOPS.append('item %d %s row %d %d px > 365' % (item, label, i, w))
    out('  widest row after: %d px (txtcut gate 365)' % max(P.px(TAG.sub('', x).rstrip(), adv) for x in r1 if '<SIZE' not in x))
    for i, row in enumerate(r1):
        out('    %2d %3d  %r' % (i, P.px(TAG.sub('', row).rstrip(), adv) if '<SIZE' not in row else -1, row))
    e['text'] = t1
    counts[item] = counts.get(item, 0) + 1

# item 1 cross-check: our txtcut1 member == the TRIM tree's member, byte for byte
for (title, rel, mem), g in gm_cache.items():
    nb = build_gmd_bytes(g)
    if mem is None:
        payload[(title, rel)] = nb
    else:
        member_repl.setdefault((title, rel), {})[mem] = nb
if R2:
    # juror overlay cross-check: files with no ALT entry rebuilt at entry level == the TRIM file byte for byte;
    # the two ALT files differ from TRIM in exactly the ALT entry
    alt_files = {f for f, _ in H.ALT}
    for (title, rel), tb in sorted(H.OVL_TRIM_BYTES.items()):
        mine = payload.get((title, rel))
        f = rel.split('/')[-1][:-8]
        if mine is None:
            STOPS.append('overlay %s not rebuilt' % rel)
            continue
        if f in alt_files:
            ea, eb = parse_gmd_bytes(mine)['entries'], parse_gmd_bytes(tb)['entries']
            dl = [x['label'] for x, y in zip(ea, eb) if x['text'] != y['text']]
            ok = dl == [l for ff, l in H.ALT if ff == f]
            out('round 2 overlay %s %s: entries differing from TRIM %s (expected the ALT entry): %s' % (title, f, dl, ok))
        else:
            ok = mine == tb
            out('round 2 overlay %s %s: rebuilt == TRIM file byte for byte: %s' % (title, f, ok))
        if not ok:
            STOPS.append('overlay %s cross-check vs TRIM failed' % f)
nb1 = member_repl[('t1upd', MSG)]['msg/txtcut1_jpn.gmd']
out('item 1 cross-check: rebuilt txtcut1_jpn.gmd == TRIM tree member byte for byte: %s' % (nb1 == trim_t1['msg/txtcut1_jpn.gmd']))
if nb1 != trim_t1['msg/txtcut1_jpn.gmd']:
    STOPS.append('item 1 txtcut1 member differs from TRIM')
ship_t1_members = {e.name: e.data for e in ship_t1_msg['entries']}
trim_other = [n for n in trim_t1 if n != 'msg/txtcut1_jpn.gmd' and trim_t1[n] != ship_t1_members[n]]
out('TRIM arc: other members that differ from shipped: %s' % trim_other)

# item 3: movie_subtitle entries 38 and 77 from the TRIM tree
rel_ms = 'content0/msg/movie_subtitle_jpn.gmd'
ship_ms = fresh('t1upd', rel_ms)
trim_ms = open(TRIM1 + '/msg/movie_subtitle_jpn.gmd', 'rb').read()
ga, gb = parse_gmd_bytes(ship_ms), parse_gmd_bytes(trim_ms)
assert build_gmd_bytes(ga) == ship_ms and build_gmd_bytes(gb) == trim_ms
assert len(ga['entries']) == len(gb['entries'])
chg = [(i, a['text'], b['text']) for i, (a, b) in enumerate(zip(ga['entries'], gb['entries'])) if a != b]
out('item 3 movie_subtitle_jpn.gmd: TRIM differs from shipped in entries %s' % [(i, x, y) for i, x, y in chg])
if [c[0] for c in chg] != [38, 77] or any(c[1] != 'Invalid Message' or c[2] != ' ' for c in chg):
    STOPS.append('item 3: TRIM movie_subtitle differs in more than entries 38/77 -> " "')
for k in ('version', 'labels', 'header'):
    pass
ga['entries'][38]['text'] = ' '
ga['entries'][77]['text'] = ' '
mine = build_gmd_bytes(ga)
out('item 3: shipped + entries 38/77 = " " rebuilt == TRIM file byte for byte: %s (%d -> %d bytes)'
    % (mine == trim_ms, len(ship_ms), len(mine)))
if mine != trim_ms:
    STOPS.append('item 3 rebuild != TRIM')
payload[('t1upd', rel_ms)] = mine
counts[3] = 2

for title, rel, src in HOOK_LOOSE_FILES:
    payload[(title, rel)] = open(src, 'rb').read()
    out('hook loose file %s %s <- %s' % (title, rel, src))

out('text edits per item: %s (expected 1:1, 2:2, 3:2, 4:1)' % dict(sorted(counts.items())))

# ------------------------------------------------------------------ pictures
pics = []
for share, title in (('T1', 't1upd'), ('T2', 't2upd'), ('PB', 't1dlc')):
    for r in csv.DictReader(open(os.path.join(FX, share, 'FIXES.tsv'), encoding='utf-8'), delimiter='\t'):
        k = (share, r['id'])
        if not (r['verdict'] == 'fixed' or k in EXTRA) or k in SKIP:
            continue
        path = os.path.join(FX, share, r['id'] + '_new.tex')
        b = open(path, 'rb').read()
        if sha(b) != r['sha256'].strip():
            STOPS.append('%s %s staged sha != FIXES.tsv' % k)
        loose = r['container'].strip() in ('-', '') or r['container'].startswith('T1dlc')
        cidx, rest = (r['member'] if loose else r['container']).split('/', 1)
        t = title if not (share == 'T2' and cidx != 'c0') else 't2dlc'
        rel = 'content%s/%s' % (cidx[1:], rest)
        pics.append(dict(share=share, id=r['id'], title=t, rel=rel, member=None if loose else r['member'],
                         path=path, data=b, sha=sha(b), stamped=k in STAMPED_BY_BUILD))
for t, rel, mem, path in HOOK_PICTURES:
    b = open(path, 'rb').read()
    pics.append(dict(share='HOOK', id=os.path.basename(path), title=t, rel=rel, member=mem, path=path, data=b,
                     sha=sha(b), stamped=False))
# the demo3 layout file (T1 #27)
gui_rel = 'content0/UI/2_doc/24_demo/demo3_00_00.gui'
gui_new = open(FX + '/T1/27_demo3_00_00.gui', 'rb').read()
gui_ship = fresh('t1upd', gui_rel)
GUI_BASE_SHA, GUI_NEW_SHA = '6d238b6cff00b0d946b682362e12182407e90aa287663ffb774e998fbdf99bac', \
    '19f1cb4b4f2a737c05ef861fffd3569272706025a96180a6115f9e73f0509f89'
out('demo3_00_00.gui: shipped sha %s (diff.tsv base %s: %s), staged sha %s (diff.tsv new: %s), %d -> %d bytes'
    % (sha(gui_ship)[:16], GUI_BASE_SHA[:8], sha(gui_ship) == GUI_BASE_SHA, sha(gui_new)[:16],
       sha(gui_new) == GUI_NEW_SHA, len(gui_ship), len(gui_new)))
if sha(gui_ship) != GUI_BASE_SHA or sha(gui_new) != GUI_NEW_SHA:
    STOPS.append('demo3 gui sha mismatch')
payload[('t1upd', gui_rel)] = gui_new

for p in pics:
    if p['stamped']:
        out('picture %s %s -> %s: stamped and written by the build script' % (p['share'], p['id'], p['rel']))
        continue
    if p['member'] is None:
        ship = fresh(p['title'], p['rel'])
        if (p['title'], p['rel']) in payload:
            STOPS.append('two writers for %s' % p['rel'])
        payload[(p['title'], p['rel'])] = p['data']
    else:
        ship = {e.name: e.data for e in parse_arc(fresh(p['title'], p['rel']))['entries']}[p['member']]
        member_repl.setdefault((p['title'], p['rel']), {})
        if p['member'] in member_repl[(p['title'], p['rel'])]:
            STOPS.append('two writers for %s::%s' % (p['rel'], p['member']))
        member_repl[(p['title'], p['rel'])][p['member']] = p['data']
    if len(ship) != len(p['data']) or ship[:20] != p['data'][:20] or ship == p['data']:
        STOPS.append('picture %s %s: length/header/unchanged check failed' % (p['share'], p['id']))
    out('picture %s %-4s %s %s%s  fmt %d  %d B  sha %s' % (p['share'], p['id'], p['title'], p['rel'],
        '::' + p['member'] if p['member'] else '', p['data'][13], len(p['data']), p['sha'][:16]))

# ------------------------------------------------------------------ arcs
for (title, rel), repl in sorted(member_repl.items()):
    ship_raw = fresh(title, rel)
    base_path = HOOK_UI_CMN_BASE.get(title) if rel.endswith('/UI_cmn_jpn.arc') else None
    base_raw = open(base_path, 'rb').read() if base_path else ship_raw
    base = parse_arc(base_raw)
    assert build_arc_bytes(base) == base_raw, 'arc does not round-trip: %s %s' % (title, rel)
    nb = build_arc_bytes(base, repl)
    chk = parse_arc(nb)
    same = 0
    assert len(chk['entries']) == len(base['entries'])
    for a, b in zip(base['entries'], chk['entries']):
        assert a.name == b.name and a.raw_name == b.raw_name and a.extension_hash == b.extension_hash
        if b.name in repl:
            assert b.data == repl[b.name] and b.compressed == a.compressed
        else:
            assert a.data == b.data and a.stored_data == b.stored_data
            same += 1
    out('arc %s %s: base %s, null round trip OK, %d members, replaced %s, %d byte-identical'
        % (title, rel, base_path or 'SHIPPED', len(chk['entries']), sorted(repl), same))
    payload[(title, rel)] = nb

out('')
out('replacement files per title:')
for t in TITLES:
    fl = sorted(r for (tt, r) in payload if tt == t)
    out('  %s: %d %s' % (t, len(fl), fl))
out('STOP conditions: %d' % len(STOPS))
for s in STOPS:
    out('  ' + s)
if WRITE and not STOPS:
    for t in TITLES:
        d = os.path.join(W, 'fix_' + t)
        if os.path.isdir(d):
            shutil.rmtree(d)
    for (title, rel), b in sorted(payload.items()):
        p = os.path.join(W, 'fix_' + title, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(b)
    out('wrote %d files into fix_*/' % len(payload))
else:
    out('nothing written (%s)' % ('dry run' if not WRITE else 'STOPPED'))
