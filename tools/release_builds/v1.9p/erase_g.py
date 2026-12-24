import os
import sys, numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.environ['TGAA_WORK'] + '/_shared'); import lama_gpu
G = np.array(Image.open('g256_raw.png'))
L = G.astype(float).mean(2); pap = cv2.medianBlur(G, 31).astype(float).mean(2)
d = ((pap - L) > 16).astype(np.uint8)
m = np.zeros_like(d); m[250:, 0:50] = 1; d *= m
mask = cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
ys, xs = np.nonzero(mask); print('mask px', int(mask.sum()), 'bbox', xs.min(), ys.min(), xs.max(), ys.max())
out = lama_gpu.inpaint(G, mask, (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1), scale=2, clip=(0, 0, 256, 512))
print('changed outside mask', int((np.abs(out.astype(int) - G.astype(int)).max(2)[mask == 0] > 0).sum()))
np.save('g_erased.npy', out); np.save('g_mask.npy', mask)
