# venv python (LaMa GPU): erase the words 'Police' and 'Bureau' (line 1) from the G1b right half, paper behind them refilled
import os
import sys, numpy as np, cv2
sys.path.insert(0, os.environ['TGAA_WORK'] + '/_shared'); import lama_gpu
H = np.load('G1b.npy')[:, 256:].copy()
L = H.astype(float).mean(2); pap = cv2.medianBlur(H, 31).astype(float).mean(2)
d = ((pap - L) > 14).astype(np.uint8)
box = np.zeros_like(d)
box[309:365, 50:80] = 1      # Police
box[239:306, 50:80] = 1      # Bureau
d *= box
mask = cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) * box
ys, xs = np.nonzero(mask); print('mask px', int(mask.sum()), 'bbox', xs.min(), ys.min(), xs.max(), ys.max())
out = lama_gpu.inpaint(H, mask, (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1), scale=2, clip=(0, 0, 256, 512))
print('changed outside mask', int((np.abs(out.astype(int) - H.astype(int)).max(2)[mask == 0] > 0).sum()))
np.save('w_erased.npy', out); np.save('w_mask.npy', mask)
