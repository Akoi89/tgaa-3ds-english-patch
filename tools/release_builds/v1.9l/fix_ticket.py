# #24 / #25 pawn tickets. Option A (relayout): keep the JP landscape ticket plate, erase the JP text with LaMa on a
# thin glyph mask, and set Capcom's own Chronicles lettering (title, ruled table, footer: cut from the PC ticket mask
# at full resolution) into the JP text area at a scale that gives the JP row pitch (28 px). Ink = JP text colour.
# Option B (comparison only): Capcom's portrait ticket scaled to fill the JP card height. Option A shipped for both.
# usage: fix_ticket.py <id> [B]
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import fixlib as F
import lama_inpaint as LM
I = int(sys.argv[1]); OPT = sys.argv[2] if len(sys.argv) > 2 else 'A'
J = F.img(I)[..., :3].copy(); Jf = J.astype(np.float32)
PC = np.asarray(Image.open(os.path.join(F.WK, 'pc', '%d_pc0.png' % I)))
A = PC[..., 3].astype(np.float32)                      # luminance (G = 255, A = L)
L = Jf.mean(-1); bg = cv2.medianBlur(J, 21).astype(np.float32).mean(-1)

# ---- erase JP text (between the ornament frame lines y 31..225)
reg = np.zeros(L.shape, bool); reg[34:224, 44:404] = True
inkJ = reg & (bg - L > 12)
core = reg & (bg - L > 60)
inkcol = np.median(Jf[core], 0)
# JP glyphs carry a light rim 1-2 px wide that a tight mask leaves as ghost outlines; the text sits on plain paper
# (no art between the frame lines), so grow the glyph mask by 3 px each side
m = cv2.dilate(inkJ.astype(np.uint8), np.ones((7, 7), np.uint8)) & reg
E = LM.inpaint(J, m, (44, 34, 404, 224), scale=2) if OPT == "A" else J
Image.fromarray(E).save(os.path.join(F.WK, "%d_erased.png" % I)); Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(F.WK, "%d_mask.png" % I))

# ---- Capcom coverage at PC resolution
bgP = cv2.medianBlur(PC[..., 3], 51).astype(np.float32)
inkP = float(np.median(A[(bgP - A > 100)]))
cov = np.clip((bgP - A) / np.maximum(bgP - inkP, 1), 0, 1)
cov[cov < 0.06] = 0
# pawnbroker's three-balls stamp under the footer (not lettering, not on the JP ticket): keep it out of the footer cut
ys_, xs_ = np.where(cov[700:900, 1000:1300] > 0.3)
cov[708:900, 1000:1300] = 0


def piece(box, s):
    x0, y0, x1, y1 = box
    c = cov[y0:y1, x0:x1]
    return cv2.resize(c, (int(round((x1 - x0) / s)), int(round((y1 - y0) / s))), interpolation=cv2.INTER_AREA)


def place(acc, p, cx, cy):
    h, w = p.shape
    x0 = int(round(cx - w / 2)); y0 = int(round(cy - h / 2))
    acc[y0:y0 + h, x0:x0 + w] = np.maximum(acc[y0:y0 + h, x0:x0 + w], p)
    return (x0, y0, x0 + w, y0 + h)


acc = np.zeros(L.shape, np.float32)
log = dict(ink_rgb=[float(v) for v in inkcol], ink_pc=inkP, mask_px=int(m.sum()))
if OPT == 'A':
    s = float(os.environ.get('TK_S', '2.68'))
    # boxes on the 2048x1024 PC ticket (measured from the ruler render v/24pcg.png)
    boxes = dict(title=(520, 135, 1250, 228), table=(495, 282, 1285, 628), footer=(505, 662, 1270, 724))
    cx = float(os.environ.get('TK_CX', '222'))
    pos = dict(title=(cx, 44.5), table=(cx, 117.0), footer=(cx, 214.0))
    for k, b in boxes.items():
        log[k] = place(acc, piece(b, s), *pos[k])
    log['scale'] = s
    out = np.clip(E.astype(np.float32) * (1 - acc[..., None]) + inkcol * acc[..., None] + 0.5, 0, 255).astype(np.uint8)
else:
    # whole Capcom ticket scaled to the JP card height (y 8..249), L mapped between JP ink and JP paper colours
    ys, xs = np.where(PC[..., 3] > 120)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    s = (y1 - y0) / 242.0
    Lc = cv2.resize(A[y0:y1, x0:x1], (int(round((x1 - x0) / s)), 242), interpolation=cv2.INTER_AREA)
    paperJ = np.median(Jf[reg & ~m.astype(bool)], 0); paperL = float(np.median(A[y0:y1, x0:x1]))
    t = np.clip((Lc - inkP) / (paperL - inkP), 0, 1.15)[..., None]
    col = inkcol * (1 - np.minimum(t, 1)) + paperJ * t
    out = J.copy(); out[8:250, :448] = 0
    h, w = Lc.shape; ox = int(round(224 - w / 2))
    out[8:250, ox:ox + w] = np.clip(col, 0, 255).astype(np.uint8)
    log['scale'] = s
print(json.dumps(log))
new = np.dstack([out, np.full(L.shape, 255, np.uint8)])
if OPT == 'A':
    r = F.finish(I, new)
    json.dump(dict(log=log, **r), open(os.path.join(F.WK, '%d_result.json' % I), 'w'))
    print(r)
else:
    Image.fromarray(new).save(os.path.join(F.T1, '%d_optB.png' % I))
