# Seating-plan labels for #15 (approved option B), carried to #16 (big cut-in) and #190 (3D evidence texture):
# JP plate, 厨房/入口 erased with LaMa (component mask grown 2 px), "Kitchen"/"Entrance" in Ink Free at the pen weight
# chosen on #15 (18.5 px, +0.75 stroke, kanji ink colour). The lettering is laid out once in #15 coordinates and
# mapped to the other textures with the affine fitted on the four kanji centroids, so it sits on each plan the same
# way.  usage: plan_letters.py 15|16|190
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import fixlib as F, kanjimask as KM, handletter as HL
import lama_inpaint as LM
T = int(sys.argv[1])
PB, SB = 18.5, 0.75
POS_K, POS_E = (109, 125), (173, 192)
B15 = {'chu': (88, 86, 126, 123), 'bo': (100, 121, 138, 166), 'iri': (150, 176, 188, 207), 'kuchi': (178, 166, 205, 194)}
BOX = {
    15: B15,
    16: {k: (int(1.98 * a + 12) - 3, int(1.98 * b + 4) - 3, int(1.98 * c + 12) + 3, int(1.98 * d + 4) + 3) for k, (a, b, c, d) in B15.items()},
    190: {'chu': (44, 408, 99, 471), 'bo': (98, 412, 162, 474), 'iri': (180, 360, 234, 442), 'kuchi': (184, 320, 218, 370)},
}


def kanji(J, boxes, thr, bgk=21):
    m_all = np.zeros(J.shape[:2], bool); cents = {}
    for k, b in boxes.items():
        m, kept = KM.comp_mask(J, [b], thr=thr, bgk=bgk)
        ys, xs = np.where(m)
        cents[k] = (xs.mean(), ys.mean()); m_all |= m
    return m_all, cents


J15 = F.img(15)[..., :3].copy()
_, c15 = kanji(J15, BOX[15], 35)
J0 = F.img(T); J = J0[..., :3].copy()
m, cT = kanji(J, BOX[T], 35 if T != 190 else 22, bgk=41 if T == 16 else 21)
CLIP = {16: [(215, 296, 272, 338)]}   # 房's last sweep touches the kitchen wall line on #16: take its dark pixels above the line
for (a, b, c, d) in CLIP.get(T, []):
    Lc = J.astype(np.float32).mean(-1); bgc = cv2.medianBlur(J, 41).astype(np.float32).mean(-1)
    part = np.zeros(m.shape, bool); part[b:d, a:c] = True
    m |= part & ((bgc - Lc) > 35)
src = np.float32([c15[k] for k in B15]); dst = np.float32([cT[k] for k in B15])
M, inl = cv2.estimateAffine2D(src, dst, method=cv2.LMEDS)
if T == 16:   # same art at ~2x: refine a full affine on the whole picture (ECC), far steadier than 4 centroids
    g15 = cv2.cvtColor(J15, cv2.COLOR_RGB2GRAY).astype(np.float32)
    g16 = cv2.cvtColor(J, cv2.COLOR_RGB2GRAY).astype(np.float32)
    A0 = np.float32([[1.98, 0, 12], [0, 1.98, 4]])
    W0 = cv2.invertAffineTransform(A0).astype(np.float32)
    _, W = cv2.findTransformECC(g16, g15, W0, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
    M = cv2.invertAffineTransform(W)
resid = float(np.abs((np.c_[src, np.ones(4)] @ M.T) - dst).max())
s = float(np.sqrt(abs(np.linalg.det(M[:, :2]))))
L = J.astype(np.float32).mean(-1); bg = cv2.medianBlur(J, 21).astype(np.float32).mean(-1)
inkcol = np.median(J[m & ((bg - L) > (80 if T != 190 else 60))], 0)
grow = (max(5, int(round(2 * 2 * s / 2)) * 2 + 1) if T != 15 else 5) if T != 190 else 9
mg = cv2.dilate(m.astype(np.uint8), np.ones((grow, grow), np.uint8)) > 0
ys, xs = np.where(mg)
pad = 6
box = (max(0, xs.min() - pad), max(0, ys.min() - pad), min(J.shape[1], xs.max() + pad), min(J.shape[0], ys.max() + pad))
E = LM.inpaint(J, mg, box, scale=2 if s < 1.5 else 1)
# lettering at k x the #15 coordinates, then the fitted affine (k chosen so the warp is ~1:1)
k = max(1, int(round(s)))
kw = HL.word('Kitchen', 'inkfree', PB * k, 90 + 17, stroke=SB * k)
ew = HL.word('Entrance', 'inkfree', PB * k, 15, stroke=SB * k)
canvas = np.maximum(HL.place((256 * k, 512 * k), kw, POS_K[0] * k, POS_K[1] * k),
                    HL.place((256 * k, 512 * k), ew, POS_E[0] * k, POS_E[1] * k))
Mk = M.copy(); Mk[:, :2] = M[:, :2] / k
acc = cv2.warpAffine(canvas, Mk, (J.shape[1], J.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
if T == 190:   # the 3D plan is drawn turned 90 deg with 厨房 written upright and 入口 reading bottom-to-top, untilted:
    # same hand and weight, scaled by the kanji size ratio (厨 46x57 here vs 31x33 on #15 -> 1.6)
    R = float(os.environ.get('R190', '1.6'))
    kw = HL.word('Kitchen', 'inkfree', PB * R, 0, stroke=SB * R)
    ew = HL.word('Entrance', 'inkfree', PB * R, 90, stroke=SB * R)
    acc = np.maximum(HL.place(J.shape, kw, float(os.environ.get('KX', '100')), float(os.environ.get('KY', '440'))),
                     HL.place(J.shape, ew, float(os.environ.get('EX', '205')), float(os.environ.get('EY', '376'))))
out = np.clip(E.astype(np.float32) * (1 - acc[..., None]) + inkcol * acc[..., None] + 0.5, 0, 255).astype(np.uint8)
if T == 190:   # card half: kept as shipped until the business-card question is settled (see FIXES #13)
    S = F.img(T, 'sh')[..., :3]
    out[:, 256:] = S[:, 256:]
new = np.dstack([out, np.full(J.shape[:2], 255, np.uint8)])
Image.fromarray(E).save(os.path.join(F.WK, '%d_erased.png' % T))
touch = cv2.dilate((np.abs(new.astype(int) - J0.astype(int)).sum(-1) > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
r = F.finish(T, new, touch)
log = dict(affine=M.tolist(), resid=resid, scale=s, ink=[float(v) for v in inkcol], mask_px=int(mg.sum()), grow=grow, k=k)
print(log, r)
json.dump(dict(log=log, **r), open(os.path.join(F.WK, '%d_result.json' % T), 'w'))
