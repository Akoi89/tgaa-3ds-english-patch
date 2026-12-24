# #184 chr022 body: keep the JP atlas everywhere; port only Capcom's paper (the one localisation change, x114-160,
# y0-62), graded into this atlas's sepia palette with per-channel curves learned from the pixels the two versions share.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import fixlib as F
I = 184
J0 = F.img(I); J = J0[..., :3].astype(np.float32)
P = np.asarray(Image.open(os.path.join(F.WK, 'pc', '184_pc1.png')).convert('RGB')).astype(np.float32)
Pd = cv2.resize(P, (256, 256), interpolation=cv2.INTER_AREA)
# learn PC->JP per-channel curve on matching pixels (exclude the paper and the areas Capcom repainted)
paper = np.zeros((256, 256), bool); paper[0:64, 110:164] = True
r0 = np.median(J / np.maximum(Pd, 1), axis=(0, 1))
d = np.abs(Pd * r0 - J).sum(-1)
train = (cv2.GaussianBlur(d, (0, 0), 2) < 40) & ~paper
lut = np.zeros((3, 256), np.float32)
for c in range(3):
    x = Pd[..., c][train]; y = J[..., c][train]
    bins = np.clip(x.astype(int), 0, 255)
    med = np.full(256, np.nan)
    for v in range(256):
        s = y[bins == v]
        if s.size >= 8:
            med[v] = np.median(s)
    idx = np.where(~np.isnan(med))[0]
    full = np.interp(np.arange(256), idx, med[idx])
    full = np.maximum.accumulate(cv2.GaussianBlur(full.reshape(1, -1).astype(np.float32), (0, 0), 3).ravel())
    lut[c] = full
graded = np.stack([np.interp(Pd[..., c], np.arange(256), lut[c]) for c in range(3)], -1)
err_train = float(np.abs(graded - J)[train].mean())
# paper region: where Capcom's art differs from JP after grading, inside the paper box, closed and feathered 1 px
diff = np.abs(graded - J).sum(-1)
m = (diff > 45) & paper
m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(m)
keep = np.zeros_like(m, bool)
for i in range(1, n):
    if st[i][4] > 40:
        keep |= lab == i
keep = cv2.morphologyEx(keep.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) > 0
ys, xs = np.where(keep)
box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
box = tuple(int(v) for v in os.environ.get('BOX', '128,0,158,51').split(','))   # object footprint read off v/184r.png (same in JP and PC)
# port the whole rectangle of the paper (art edges are straight), feather 1 px at the rectangle border
rect = np.zeros((256, 256), np.float32); rect[box[1]:box[3], box[0]:box[2]] = 1
w = cv2.GaussianBlur(rect, (3, 3), 0.7) * (rect > 0) if os.environ.get('FEATHER') else rect
out = J * (1 - w[..., None]) + graded * w[..., None]
out = np.clip(out + 0.5, 0, 255).astype(np.uint8)
new = np.dstack([out, np.full((256, 256), 255, np.uint8)])
Image.fromarray(np.clip(graded, 0, 255).astype(np.uint8)).save(os.path.join(F.WK, '184_pc_graded.png'))
touch = cv2.dilate((np.abs(new.astype(int) - J0.astype(int)).sum(-1) > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
r = F.finish(I, new, touch)
log = dict(box=box, err_train=err_train, train_px=int(train.sum()))
print(log, r)
json.dump(dict(log=log, **r), open(os.path.join(F.WK, '184_result.json'), 'w'))
