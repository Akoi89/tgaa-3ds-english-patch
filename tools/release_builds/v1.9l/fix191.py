# #191 pink letter card: erase the JP-version handwriting + address on the JP texture with LaMa (thin glyph mask),
# then re-ink Capcom's Chronicles English (same layout, measured shift 0,0) in the JP ink colours.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import fixlib as F
import lama_inpaint as LM
I = 191
J = F.img(I)[..., :3].copy()
P = np.asarray(Image.open(os.path.join(F.WK, 'pc', '191_pc0.png')).convert('RGB')).astype(np.float32)
Pd = cv2.resize(P, (512, 512), interpolation=cv2.INTER_AREA)
Jf = J.astype(np.float32)
L = Jf.mean(-1); bg = cv2.medianBlur(J, 15).astype(np.float32).mean(-1)
LP2 = P.mean(-1); bgP2 = cv2.medianBlur(P.astype(np.uint8), 29).astype(np.float32).mean(-1)
EMB = {'letter': int(os.environ.get('EMB_L', '2')), 'addr': int(os.environ.get('EMB_A', '2'))}
LP = Pd.mean(-1); bgP = cv2.medianBlur(Pd.astype(np.uint8), 15).astype(np.float32).mean(-1)

regions = {   # (y0, y1, x0, x1), minus excluded art boxes
    'letter': ((272, 506, 14, 376), [(272, 340, 8, 84), (448, 506, 326, 380)]),
    'addr': ((205, 236, 95, 333), []),
}
out = J.copy()
alpha_all = np.zeros(L.shape, np.float32)
log = {}
for name, ((y0, y1, x0, x1), excl) in regions.items():
    reg = np.zeros(L.shape, bool); reg[y0:y1, x0:x1] = True
    for (a0, a1, b0, b1) in excl:
        reg[a0:a1, b0:b1] = False
    inkJ = reg & (bg - L > 10)
    core = reg & (bg - L > 50)
    inkcol = np.median(Jf[core], 0)
    m = cv2.dilate(inkJ.astype(np.uint8), np.ones((7, 7), np.uint8)) & reg   # 3 px grow: JP strokes carry a light rim
    if os.environ.get('FILL', 'smooth') == 'smooth':   # near-flat card paper: smooth continuation of its gradient
        import inkport as K
        out = K.smooth_fill(out, m)
    else:
        out = LM.inpaint(out, m, (x0, y0, x1, y1), scale=2)
    # Capcom ink darkness -> coverage
    coreP = reg & (bgP - LP > 50)
    D = float(np.median((bgP - LP)[coreP]))
    # coverage at PC resolution, thickened there to the JP stroke weight (EMB px at 1024), then area-downscaled
    a2 = np.clip((bgP2 - LP2) / D, 0, 1)
    a2[a2 < 0.08] = 0
    k = EMB[name]
    if k > 1:
        a2 = cv2.dilate(a2, np.ones((k, k), np.uint8))
    a = cv2.resize(a2, (512, 512), interpolation=cv2.INTER_AREA) * reg
    a[a < 0.08] = 0
    alpha_all = np.maximum(alpha_all, a)
    o = out.astype(np.float32)
    out = np.clip(o * (1 - a[..., None]) + inkcol * a[..., None] + 0.5, 0, 255).astype(np.uint8)
    log[name] = dict(mask_px=int(m.sum()), ink_rgb=[float(v) for v in inkcol], D=D, pc_px=int((a > 0).sum()))
print(json.dumps(log))
# coin rim strip (atlas island x>=494, y>=228): keep the shipped Capcom-ported rim lettering unchanged
S = F.img(I, 'sh')[..., :3]
out[228:512, 494:512] = S[228:512, 494:512]
new = np.dstack([out, np.full(L.shape, 255, np.uint8)])
Image.fromarray(new).save(os.path.join(F.WK, '191_pre.png'))
touch = cv2.dilate((np.abs(new.astype(int) - F.img(I).astype(int)).sum(-1) > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
r = F.finish(I, new, touch)
print(r)
json.dump(dict(log=log, **r), open(os.path.join(F.WK, '191_result.json'), 'w'))
