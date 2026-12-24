# #27 / #28 demo maps (Episode 3 map, ETC1A4). Names as in our script and Chronicles: Meerschaum Street, Briar Road,
# Calabash Road, Bourbon Books, Yore Books, Mr Natsume's Lodgings (checked in the shipped gmds, names_grep.py).
# Map: JP katakana erased with LaMa (component masks), Capcom's map lettering (Chronicles demo3_0x_00_eng, same
# layout, shift 0,0) inked in the JP map ink. Labels: Capcom's label art (alpha = PC G, shade = PC A mapped onto the JP
# label colour ramp) put in the free atlas area x>=236, y>=384; demo3_00_00.gui is repointed to them (fix_demo_gui.py).
# The JP label pixels are left in place (no longer referenced).  usage: fix_demo.py 27|28
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import fixlib as F, kanjimask as KM
import lama_inpaint as LM
I = int(sys.argv[1])
J0 = F.img(I); J = J0[..., :3].copy(); A0 = J0[..., 3].copy()
PC = np.asarray(Image.open(os.path.join(F.WK, 'pc', '%d_pc0.png' % I))).astype(np.float32)
CFG = {
    27: dict(jp_boxes=[(150, 18, 246, 38), (188, 66, 210, 173), (364, 42, 418, 156)],
             pc_boxes=[(140, 16, 268, 40), (186, 84, 212, 168), (370, 56, 424, 150)], maparea=(0, 0, 512, 320),
             jp_label_reg=(0, 352, 152, 400),
             bands=[[(373, 35), (357, 50), (414, 113), (430, 98)], [(399, 104), (420, 104), (420, 158), (399, 158)]],
             band_boxes=[(364, 42, 418, 156)],
             labels={'bourbon': ((0, 704, 192, 752), (236, 384, 332, 408)),
                     'yore': ((52, 756, 144, 826), (236, 412, 284, 448)),
                     'natsume': ((268, 754, 452, 830), (292, 412, 384, 452))}),
    28: dict(jp_boxes=[(238, 14, 278, 208)], jp_label_reg=(216, 256, 296, 280), ramp_from=27, pc_boxes=[(232, 14, 290, 210)], maparea=(0, 0, 464, 240),
             labels={'natsume': ((466, 516, 650, 592), (240, 392, 332, 430))}),
}[I]
# ---- map: erase JP street names
m, kept = KM.comp_mask(J, CFG['jp_boxes'], thr=float(os.environ.get('KTHR', '14')), bgk=21)
# diagonal / bent street names: keep only components lying inside the text band (hatching is outside it)
band = np.zeros(m.shape, np.uint8)
for poly in CFG.get('bands', []):
    cv2.fillPoly(band, [np.int32(poly)], 1)
if CFG.get('bands'):
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    bandd = cv2.dilate(band, np.ones((3, 3), np.uint8)) > 0
    inbox = np.zeros(m.shape, bool)
    for (x0, y0, x1, y1) in CFG['band_boxes']:
        inbox[y0:y1, x0:x1] = True
    for i_ in range(1, n_):
        comp = lab_ == i_
        if (comp & inbox).any() and not (comp <= bandd).all():
            m[comp] = False
mg = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
E = J.copy()  # erased plate saved below
for (x0, y0, x1, y1) in CFG['jp_boxes']:
    sub = np.zeros_like(mg); sub[y0 - 3:y1 + 3, x0 - 3:x1 + 3] = mg[y0 - 3:y1 + 3, x0 - 3:x1 + 3]
    if sub.any():
        E = LM.inpaint(E, sub, (x0 - 3, y0 - 3, x1 + 3, y1 + 3), scale=2)
Image.fromarray(E).save(os.path.join(F.WK, '%d_erased.png' % I)); Image.fromarray((mg * 255).astype(np.uint8)).save(os.path.join(F.WK, '%d_mask.png' % I))
Jf = J.astype(np.float32); L = Jf.mean(-1); bg = cv2.medianBlur(J, 21).astype(np.float32).mean(-1)
dk = (bg - L)[m]
inkcol = np.median(Jf[m & ((bg - L) >= np.percentile(dk, 85))], 0)   # JP katakana ink: the darkest 15% of their strokes
# ---- map: Capcom lettering = PC dark pixels that are not JP map art (JP dark, katakana excluded, grown 2 px)
Lp = PC[..., 3]
Lp512 = cv2.resize(Lp, (512, 512), interpolation=cv2.INTER_AREA)
jpdark = ((bg - L) > 18) & ~mg
jpdark = cv2.dilate(jpdark.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
bgP = cv2.medianBlur(np.clip(Lp, 0, 255).astype(np.uint8), 31).astype(np.float32)
d = np.clip(bgP - Lp, 0, None)
allow_hi = np.zeros(Lp.shape, bool)
for (x0, y0, x1, y1) in CFG['pc_boxes']:
    allow_hi[2 * y0:2 * y1, 2 * x0:2 * x1] = True
D = float(np.percentile(d[allow_hi & (d > 30)], 80))
cov_hi = np.clip(d / D, 0, 1) * allow_hi
cov = cv2.resize(cov_hi, (512, 512), interpolation=cv2.INTER_AREA)
textm = (cov > 0.25) & ~jpdark
textm = cv2.dilate(textm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
cov = cov * textm
cov[cov < 0.08] = 0
out = np.clip(E.astype(np.float32) * (1 - cov[..., None]) + inkcol * cov[..., None] + 0.5, 0, 255).astype(np.uint8)
alpha = A0.copy()
# ---- labels
lab_px = (A0 > 200)
lx0, ly0, lx1, ly1 = CFG['jp_label_reg']   # where the JP labels are: their colour ramp is reused
lab_reg = np.zeros(A0.shape, bool); lab_reg[ly0:ly1, lx0:lx1] = True
RJ = F.img(CFG.get('ramp_from', I)).astype(np.float32)   # #28's one JP label is small; use #27's label ramp (same style)
if CFG.get('ramp_from'):
    lab_reg = np.zeros(A0.shape, bool); lab_reg[352:400, 0:152] = True
jl = lab_reg & (RJ[..., 3] > 200)
jL = RJ[..., :3][jl].mean(-1); jRGB = RJ[..., :3][jl]
order = np.argsort(jL)
q = np.linspace(0, 1, len(order))
log = dict(ink=[float(v) for v in inkcol], map_mask_px=int(mg.sum()), map_ink_px=int((cov > 0).sum()), D=D)
for name, (src, dst) in CFG['labels'].items():
    sx0, sy0, sx1, sy1 = src; dx0, dy0, dx1, dy1 = dst
    g = PC[sy0:sy1, sx0:sx1, 1] / 255.0
    lum = PC[sy0:sy1, sx0:sx1, 3]
    h2, w2 = (sy1 - sy0) // 2, (sx1 - sx0) // 2
    ga = cv2.resize(g, (w2, h2), interpolation=cv2.INTER_AREA)
    gl = cv2.resize(lum * g, (w2, h2), interpolation=cv2.INTER_AREA) / np.maximum(ga, 1e-3)
    ys, xs = np.where(ga > 0.03)
    ga = ga[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; gl = gl[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = ga.shape
    assert w <= dx1 - dx0 and h <= dy1 - dy0, (name, w, h, dst)
    # shade: quantile-map Capcom's luminance (alpha-weighted pixels) onto the JP label colour ramp
    sel = ga > 0.5
    pq = np.searchsorted(np.sort(gl[sel]), gl, side='left') / max(sel.sum(), 1)
    idx = np.clip((pq * (len(order) - 1)).astype(int), 0, len(order) - 1)
    rgb = jRGB[order[idx]]
    ox = dx0 + ((dx1 - dx0) - w) // 2; oy = dy0 + ((dy1 - dy0) - h) // 2
    region = (slice(dy0, dy1), slice(dx0, dx1))
    assert (A0[region] == 0).all(), ('target area not free', name)
    out[oy:oy + h, ox:ox + w] = np.clip(rgb, 0, 255).astype(np.uint8)
    alpha[oy:oy + h, ox:ox + w] = np.clip(ga * 255 + 0.5, 0, 255).astype(np.uint8)
    log[name] = dict(rect=[dx0, dy0, dx1, dy1], ink_box=[ox, oy, ox + w, oy + h])
new = np.dstack([out, alpha])
touch = cv2.dilate((np.abs(new.astype(int) - J0.astype(int)).sum(-1) > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
r = F.finish(I, new, touch, alpha=True)
print(json.dumps(log), r)
json.dump(dict(log=log, **r), open(os.path.join(F.WK, '%d_result.json' % I), 'w'))
