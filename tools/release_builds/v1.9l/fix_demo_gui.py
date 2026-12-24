# demo3_00_00.gui (loose, c0/UI/2_doc/24_demo/) for #27/#28: point the shop/lodging labels at the new Chronicles-lettered
# labels and size them to the art. ControlPoint 0 sprites are top-left anchored (JP evidence: name_boro00 spans
# x -38..26 and name_boro01 starts at 28), so each label keeps the visual CENTRE of the JP label it replaces:
# Pos = JP centre - Size/2.  Base = the SHIPPED gui (fan layout), read-only.
import sys, os, json, hashlib, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_placecard'))
import gui_edit as GE, gui2, guiparse
import fixlib as F
X = (os.environ['TGAA_ROOT'] + r'\_gaps\image_audit_20261009\_x')
base = open(os.path.join(X, 'SH1_upd', 'c0', 'UI', '2_doc', '24_demo', 'demo3_00_00.gui'), 'rb').read()
jp = open(os.path.join(X, 'JP1_base', 'c0', 'UI', '2_doc', '24_demo', 'demo3_00_00.gui'), 'rb').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
r27 = json.load(open(os.path.join(F.WK, '27_result.json')))['log']
r28 = json.load(open(os.path.join(F.WK, '28_result.json')))['log']
Gj, Gs = gui2.Gui(jp), gui2.Gui(base)
idx = {o['name']: o['i'] for o in Gs.objs if o['type'] == 'tex'}


def jp_centre(name):
    P = GE.props_of(Gj, Gj.objs[idx[name]])
    return P['PosX']['val'] + P['Size']['val'][0] / 2, P['PosY']['val'] + P['Size']['val'][1] / 2


def rect(ink, pad=2):
    x0, y0, x1, y1 = ink
    return (x0 - pad, y0 - pad, x1 + pad, y1 + pad)


plan = {}
# name_flat -> Mr Natsume's Lodgings ; name_bourbon -> Bourbon Books ; name_boro00 -> Yore Books (two lines, Capcom's
# own layout); name_boro01 (JP second half 古書堂) -> an empty corner of the atlas; name_flat0 (demo3_01_00) -> Natsume
for name, ink in (('name_flat', r27['natsume']['ink_box']), ('name_bourbon', r27['bourbon']['ink_box']),
                  ('name_boro00', r27['yore']['ink_box']), ('name_flat0', r28['natsume']['ink_box'])):
    rc = rect(ink)
    w, h = rc[2] - rc[0], rc[3] - rc[1]
    if name == 'name_boro00':      # centre of the JP two-sprite group ボロブック + 古書堂
        Pa = GE.props_of(Gj, Gj.objs[idx['name_boro00']]); Pb = GE.props_of(Gj, Gj.objs[idx['name_boro01']])
        gx0 = min(Pa['PosX']['val'], Pb['PosX']['val']); gx1 = max(Pa['PosX']['val'] + Pa['Size']['val'][0], Pb['PosX']['val'] + Pb['Size']['val'][0])
        gy0 = min(Pa['PosY']['val'], Pb['PosY']['val']); gy1 = max(Pa['PosY']['val'] + Pa['Size']['val'][1], Pb['PosY']['val'] + Pb['Size']['val'][1])
        cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
    else:
        cx, cy = jp_centre(name)
    plan[name] = dict(rect=rc, size=(w, h), pos=(round(cx - w / 2), round(cy - h / 2)), jp_centre=(cx, cy))
plan['name_boro01'] = dict(rect=(500, 500, 504, 504))
A27 = F.img(27)  # sanity: the empty corner really is transparent in the NEW #27 atlas
from PIL import Image
import numpy as np
n27 = np.asarray(Image.open(os.path.join(F.T1, '27_new.png')))
assert (n27[500:504, 500:504, 3] == 0).all()
edits = []
for name, p in plan.items():
    i = idx[name]
    edits.append((i, 'mTextureRect', tuple(float(v) for v in p['rect'])))
    if 'size' in p:
        edits.append((i, 'Size', (float(p['size'][0]), float(p['size'][1]), 0.0, 0.0)))
        edits.append((i, 'PosX', float(p['pos'][0])))
        edits.append((i, 'PosY', float(p['pos'][1])))
# 1) null round-trip
nb0, rows0, ins0 = GE.edit(base, [])
assert nb0 == base and not rows0
# 2) edit
new, rows, ins = GE.edit(base, edits)
# 3) re-parse with both readers; every prop equal to base except the edited ones, edited ones carry the new values
G0, G1 = gui2.Gui(base), gui2.Gui(new)
assert G0.n_prop == G1.n_prop and G0.n_obj == G1.n_obj
assert all(G0.objs[i]['raw'] == G1.objs[i]['raw'] for i in range(G0.n_obj))
want = {}
for i, pn, v in edits:
    want[GE.props_of(G1, G1.objs[i])[pn]['k']] = v
d1 = []
for k in range(G0.n_prop):
    a, c = G0.prop(k), G1.prop(k)
    if (a['type'], a['name'], a['val']) != (c['type'], c['name'], c['val']):
        d1.append(k)
assert sorted(d1) == sorted(k for k in want if G0.prop(k)['val'] != want[k]), (d1, sorted(want))
for k, v in want.items():
    got = G1.prop(k)['val']
    assert (abs(got - v) < 1e-6) if isinstance(v, float) else all(abs(x - y) < 1e-6 for x, y in zip(got, v)), (k, got, v)
g0, g1 = guiparse.parse(base), guiparse.parse(new)
d2 = [k for k, (x, y) in enumerate(zip(g0['params'], g1['params'])) if x != y]
assert sorted(d2) == sorted(d1), (d2, d1)
# tracks unchanged (decoded values)
assert GE.tracks(G0, base) == GE.tracks(G1, new)
# 4) byte-diff table vs base with the inserted blocks taken out
aligned = bytearray(new)
for at, n, _ in sorted(ins, reverse=True):
    del aligned[at:at + n]
assert len(aligned) == len(base)
runs = []
i = 0
while i < len(base):
    if base[i] != aligned[i]:
        j = i
        while j < len(base) and base[j] != aligned[j]:
            j += 1
        runs.append((i, j - i, base[i:j].hex(), bytes(aligned[i:j]).hex()))
        i = j
    else:
        i += 1
dst = os.path.join(F.T1, '27_demo3_00_00.gui')
open(dst, 'wb').write(new)
assert open(dst, 'rb').read() == new
rep = dict(base_sha=sha(base), base_len=len(base), new_sha=sha(new), new_len=len(new), inserts=ins,
           plan={k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()} for k, v in plan.items()},
           change_rows=[[r[0], r[1].hex(), r[2].hex(), r[3]] for r in rows],
           byte_runs_vs_base=runs, gui2_prop_diffs=d1, guiparse_prop_diffs=d2)
json.dump(rep, open(os.path.join(F.WK, 'demo_gui_report.json'), 'w'), indent=1)
with open(os.path.join(F.T1, '27_demo3_00_00_gui_diff.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# demo3_00_00.gui base (shipped) sha256 %s len %d -> new sha256 %s len %d\n' % (sha(base), len(base), sha(new), len(new)))
    f.write('# null round-trip identical; gui2 and guiparse re-parse: %d props differ, all intended; object records and tracks identical\n' % len(d1))
    for at, n, hx in ins:
        f.write('# inserted %d bytes at new-file offset %d: %s\n' % (n, at, hx))
    f.write('offset_in_new\told\tnew\tmeaning\n')
    for r in rows:
        f.write('%d\t%s\t%s\t%s\n' % (r[0], r[1].hex(), r[2].hex(), r[3]))
    f.write('# byte runs vs base after removing inserted blocks (offset, len, old, new)\n')
    for r in runs:
        f.write('%d\t%d\t%s\t%s\n' % r)
print(json.dumps(plan, indent=0)); print('inserts', ins); print('prop diffs', d1); print('sha', sha(new), len(base), '->', len(new))
