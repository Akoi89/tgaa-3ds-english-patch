# -*- coding: utf-8 -*-
"""Build the re-paced TGAA1 opdemo01 narration timeline.

Model (measured, see FINDINGS.md): the Japanese page k is voice-line a at S[2k], voice-line b at
S[2k+1], text fade-out at F[k]. Chronicles PC keeps every one of those page frames and plays ONE
English take per page from S[2k]. The 3DS English uses the same take split in two clips, and the
shipped v1.9 gui starts clip b at the JAPANESE line-b frame (lengthened only where clip a did not
fit), so clip b waits for the Japanese line a to "finish" -- that wait is the odd pause.

This script keeps every page frame (S[2k], F[k], all art and BGM keys, sequence length, SDL) at the
Japanese/PC value and moves only clip b's start to S[2k] + b_start_in_master, so the two clips
butt together with the master's own pause. Reads quality_src (the tree's own pre-edit gui/SDL),
measurements.json; writes out/.
"""
import json, math, os, struct, sys
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_sdl'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
from dgs2tool.arc import parse_arc, build_arc_bytes   # noqa: E402
import gui_parse                                     # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SDLD = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_sdl')
VARIANT = os.environ.get('T2_VARIANT', '')          # '' = primary (out/), 'alt_p10' = out_alt_p10/
GUI_SRC = os.path.join(SDLD, 'quality_src', 'opMessage01.gui')
SDL_SRC = os.path.join(SDLD, 'quality_src', 'opDemo01.4C0DB839')
ARC_SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.2-quality\content0\archive\UI_opdemo01_jpn.arc')
ARC_SHIPPED = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.3-pacing\content0\archive\UI_opdemo01_jpn.arc')
GUI_NAME = 'UI/2_doc/26_op/1/opMessage01.gui'
SDL_NAME = 'UI/2_doc/26_op/1/opDemo01.4C0DB839'
OUT = os.path.join(HERE, 'out' + ('_' + VARIANT if VARIANT else ''), 'archive')
FPS = 30
os.makedirs(OUT, exist_ok=True)

gui = open(GUI_SRC, 'rb').read()
sdl = open(SDL_SRC, 'rb').read()
meas = json.load(open(os.path.join(HERE, 'measurements%s.json' % ('_' + VARIANT if VARIANT else ''))))
pairs = meas['pairs']
assert len(pairs) == 10

P = gui_parse.parse(gui)
byname = {}
for p in P['params']:
    byname.setdefault((p['obj'], p['name']), p)
stream = byname[(29, 'StreamNo')]
playt = byname[(29, 'PlayType')]
col_a = byname[(27, 'Color')]
col_b = byname[(28, 'Color')]
msg_b = byname[(28, 'mMessageId')]
S = [k['frame'] for k in stream['keys']][2:]
assert len(S) == 20
F = [k['frame'] for k in col_a['keys']][4::4]
assert F == [506, 692, 909, 1066, 1276, 1468, 1672, 1825, 2045, 2224], F
assert S == [300, 415, 534, 615, 737, 819, 938, 976, 1110, 1199, 1306, 1397, 1498, 1598, 1702, 1777, 1870, 1971, 2075, 2176], S

# ---- new clip-b starts ------------------------------------------------------------------
remap = {}          # (param_off, key_off) -> new frame
rows = []
for k, pr in enumerate(pairs):
    Sa, Sb, Fk = S[2 * k], S[2 * k + 1], F[k]
    b_start = pr['b_start']                          # seconds into the trimmed master
    Sb_new = Sa + int(math.ceil(b_start * FPS - 1e-9))   # smallest frame at or after a's end + the master pause
    end_b = Sb_new + pr['eng_b'] * FPS               # frame where clip b's audio ends
    slack_frames = Fk - end_b
    assert Sb_new - 8 > Sa + 8, (k, Sa, Sb_new)
    assert slack_frames >= 2, 'clip b ends within 2 frames of the text fade on page %d: margin %.1f' % (k, slack_frames)
    # which keys sit on the old line-b frames inside this page
    hit = []
    for p in P['params']:
        for key in p['keys']:
            f = key['frame']
            if Sa < f < Fk:
                assert f in (Sb - 8, Sb), 'unexpected key inside page %d: %s %s @%d' % (k, p['obj'], p['name'], f)
                hit.append((p, key))
                remap[key['off']] = Sb_new - (Sb - f)
    names = sorted(set((p['obj'], p['name']) for p, _ in hit))
    # page 0 has no second-line mMessageId key (the id set at frame 270 already covers it)
    want = [(28, 'Color'), (29, 'PlayType'), (29, 'StreamNo')] if k == 0 else \
           [(28, 'Color'), (28, 'mMessageId'), (29, 'PlayType'), (29, 'StreamNo')]
    assert names == want, names
    assert len(hit) == (4 if k == 0 else 5), len(hit)
    rows.append(dict(page=k, first=pr['first'], second=pr['second'], Sa=Sa, Sb_old=Sb, Sb_new=Sb_new,
                     F=Fk, eng_a=pr['eng_a'], eng_b=pr['eng_b'], master_pause=pr['master_pause'],
                     gap_new=(Sb_new - Sa) / FPS - pr['eng_a'], end_b_frame=end_b,
                     text_after_voice=slack_frames / FPS))

# ---- apply ------------------------------------------------------------------------------
g = bytearray(gui)
changes = []
for off, f2 in sorted(remap.items()):
    raw = struct.unpack_from('<I', g, off)[0]
    f, interp = raw & 0xffffff, raw >> 24
    if f2 != f:
        struct.pack_into('<I', g, off, (f2 & 0xffffff) | (interp << 24))
        changes.append((off, f, f2))
open(os.path.join(OUT, 'opMessage01.gui'), 'wb').write(g)
open(os.path.join(OUT, 'opDemo01.4C0DB839'), 'wb').write(sdl)     # unchanged, kept for the record

# ---- round-trip proof --------------------------------------------------------------------
P2 = gui_parse.parse(bytes(g))
assert len(P2['params']) == len(P['params']) and P2['counts'] == P['counts']
assert [s['frames'] for s in P2['sequences']] == [s['frames'] for s in P['sequences']]
diff_keys = 0
for pa, pb in zip(P['params'], P2['params']):
    assert (pa['name'], pa['obj'], len(pa['keys']), pa['value_off']) == (pb['name'], pb['obj'], len(pb['keys']), pb['value_off'])
    for ka, kb in zip(pa['keys'], pb['keys']):
        assert ka['val'] == kb['val'] and ka['interp'] == kb['interp']
        if ka['frame'] != kb['frame']:
            diff_keys += 1
            assert ka['off'] in remap
    # keys must stay in ascending frame order inside each param
    fr = [k['frame'] for k in pb['keys']]
    assert fr == sorted(fr), (pb['name'], fr)
assert diff_keys == len(changes)
# byte-level: only the changed u32 words differ
d = [i for i in range(len(gui)) if gui[i] != g[i]]
assert all(any(off <= i < off + 3 for off, _, _ in changes) for i in d), 'non-frame byte changed'

# ---- arc ---------------------------------------------------------------------------------
arc = parse_arc(open(ARC_SRC, 'rb').read())
new_arc = build_arc_bytes(arc, {GUI_NAME: bytes(g)})
open(os.path.join(OUT, 'UI_opdemo01_jpn.arc'), 'wb').write(new_arc)
chk = parse_arc(new_arc)
orig = {e.name: e.data for e in arc['entries']}
new = {e.name: e.data for e in chk['entries']}
shipped = {e.name: e.data for e in parse_arc(open(ARC_SHIPPED, 'rb').read())['entries']}
assert set(orig) == set(new) == set(shipped)
for name in orig:
    if name == GUI_NAME:
        assert new[name] == bytes(g)
    else:
        assert new[name] == orig[name], name
        assert shipped[name] == orig[name] or name == SDL_NAME, name
assert new[SDL_NAME] == sdl
assert build_arc_bytes(arc) == open(ARC_SRC, 'rb').read()

# ---- summary -----------------------------------------------------------------------------
with open(os.path.join(OUT, 'EDIT_SUMMARY.txt'), 'w', encoding='utf-8') as fh:
    fh.write('TGAA1 opdemo01 narration re-pacing (30 fps frames). Page frames S_a, F and the SDL are the\n'
             'Japanese/Chronicles-PC values; only clip b starts move.\n\n')
    fh.write('page  clip_a  clip_b   S_a  Sb_old  Sb_new   F   eng_a  master_pause  gap_new  eng_b  clip_b_end  text_after_voice\n')
    for r in rows:
        fh.write('%4d  %s  %s  %4d  %6d  %6d  %4d  %6.3f  %12.3f  %7.3f  %5.3f  %10.1f  %16.3f\n' % (
            r['page'], r['first'][6:11], r['second'][6:11], r['Sa'], r['Sb_old'], r['Sb_new'], r['F'],
            r['eng_a'], r['master_pause'], r['gap_new'], r['eng_b'], r['end_b_frame'], r['text_after_voice']))
    fh.write('\nopMessage01.gui: %d u32 frame words changed of %d keys; size %d unchanged; sequence length %d unchanged\n' % (
        len(changes), P['counts'][10], len(g), P['sequences'][0]['frames']))
    for off, a, b in changes:
        fh.write('  @%04x %5d -> %5d\n' % (off, a, b))
    fh.write('\nopDemo01.4C0DB839: unchanged (byte-identical to quality_src == base)\n')
    # ---- section 1: against the shipped v1.9 arc ------------------------------------------
    g19 = shipped[GUI_NAME]; s19 = shipped[SDL_NAME]
    P19 = gui_parse.parse(g19)
    assert len(g19) == len(g) and len(s19) == len(sdl)
    dg = [(i, struct.unpack_from('<I', g19, i)[0] & 0xffffff, struct.unpack_from('<I', g, i)[0] & 0xffffff)
          for i in range(0, len(g19), 4) if g19[i:i + 4] != g[i:i + 4]]
    ds = [(i, struct.unpack_from('<I', s19, i)[0] & 0xffffff, struct.unpack_from('<I', sdl, i)[0] & 0xffffff)
          for i in range(0, len(s19), 4) if s19[i:i + 4] != sdl[i:i + 4]]
    S19 = [k['frame'] for k in [q for q in P19['params'] if q['name'] == 'StreamNo'][0]['keys']][2:]
    Snew = [k['frame'] for k in [q for q in P2['params'] if q['name'] == 'StreamNo'][0]['keys']][2:]
    fh.write('\n==== SECTION 1: against the SHIPPED v1.9a arc (%s) ====\n' % ARC_SHIPPED)
    fh.write('v1.9a already has the Japanese/PC page frames (2270 / 2348). This edit keeps them and moves only the\n'
             'clip b start on the re-split pages (3, 8, 10), so against v1.9a the scheduler is byte-identical.\n')
    fh.write('gui: %d u32 words differ (%d key-frame words + the sequence length %d -> %d)\n' % (
        len(dg), len(dg) - 1, P19['sequences'][0]['frames'], P2['sequences'][0]['frames']))
    fh.write('scheduler: %d u32 words differ (total frames %d -> %d)\n' % (
        len(ds), struct.unpack_from('<I', s19, 0x0c)[0], struct.unpack_from('<I', sdl, 0x0c)[0]))
    fh.write('StreamNo keys v1.9a -> new:        %s\n' % ' '.join('%d->%d' % ab for ab in zip(S19, Snew)))
    fh.write('StreamNo keys quality_src -> new: %s\n' % ' '.join('%d->%d' % ab for ab in zip(S, Snew)))
    for off, a, b in dg:
        fh.write('  gui @%04x %5d -> %5d\n' % (off, a, b))
    for off, a, b in ds:
        fh.write('  sdl @%04x %5d -> %5d\n' % (off, a, b))
    fh.write('\n==== SECTION 2: against quality_src (the tree\'s own pre-edit gui/SDL = Japanese timing) ====\n')
    fh.write('gui: %d u32 frame words changed of %d keys; sequence length %d unchanged; SDL byte-identical\n' % (
        len(changes), P['counts'][10], P['sequences'][0]['frames']))
    fh.write('source gui: %s\nsource sdl: %s\nsource arc: %s\n' % (GUI_SRC, SDL_SRC, ARC_SRC))
    fh.write('rebuilt arc: %d bytes (source %d); %d other members byte-identical to the source arc\n' % (
        len(new_arc), os.path.getsize(ARC_SRC), len(orig) - 1))
json.dump(rows, open(os.path.join(OUT, 'timeline_rows.json'), 'w'), indent=1)
print(open(os.path.join(OUT, 'EDIT_SUMMARY.txt'), encoding='utf-8').read())
