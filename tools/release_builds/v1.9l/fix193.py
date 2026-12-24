# #193 music box disk: keep every JP pixel (holes stay solid dark brown); only the big paper label changes:
# JP "To Megundal" erased with LaMa inside the paper, Capcom's "For McGilded" handwriting inked in the JP ink colour.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import fixlib as F
import inkport as K
I = 193
J0 = F.img(I); J = J0[..., :3].copy()
P = np.asarray(Image.open(os.path.join(F.WK, 'pc', '193_pc0.png')).convert('RGB')).astype(np.float32)
Pd = cv2.resize(P, (J.shape[1], J.shape[0]), interpolation=cv2.INTER_AREA)
print('shift', K.shift(J, Pd, (40, 130, 215, 225)))
# label paper = bright cream area inside the label box, eroded 2 px so the label edge is never touched
box = (56, 143, 203, 217)
L = J.astype(np.float32).mean(-1)
paper = np.zeros(L.shape, bool); paper[box[1]:box[3], box[0]:box[2]] = True
reg = paper.copy()
reg[:box[1] + 2] = False; reg[box[3] - 2:] = False; reg[:, :box[0] + 2] = False; reg[:, box[2] - 2:] = False
E, m, inkcol = K.erase(J, reg, thr=12, grow=5, core_thr=45, bgk=15, dark_pct=10)
regP = cv2.resize(reg.astype(np.uint8), (P.shape[1], P.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
R = K.ratio(P, regP, L.shape)
D = 0
out = np.clip(E.astype(np.float32) * R + 0.5, 0, 255).astype(np.uint8)
Image.fromarray(E).save(os.path.join(F.WK, '193_erased.png'))
new = np.dstack([out, np.full(L.shape, 255, np.uint8)])
touch = cv2.dilate((np.abs(new.astype(int) - J0.astype(int)).sum(-1) > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
r = F.finish(I, new, touch)
log = dict(mask_px=int(m.sum()), ink_rgb=[float(v) for v in inkcol], D=D)
print(log, r)
json.dump(dict(log=log, **r), open(os.path.join(F.WK, '193_result.json'), 'w'))
