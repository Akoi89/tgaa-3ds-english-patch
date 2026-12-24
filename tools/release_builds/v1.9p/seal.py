import os, sys
sys.path.insert(0, os.environ['TGAA_WORK'] + '/_shared')
import numpy as np, cv2
from PIL import Image
import lama_gpu
D = (os.environ['TGAA_WORK'] + r'\pics\redraw\gemini_fit\medical')
O = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical')
g = np.array(Image.open(os.path.join(D, 'g256_toned.png')).convert('RGB'))
gi = g.astype(int)
L = gi.mean(2)
x0, y0, x1, y1 = 150, 244, 232, 322
red = ((gi[:, :, 0] - gi[:, :, 1]) > 22) & ((gi[:, :, 0] - gi[:, :, 2]) > 45)
m = np.zeros(g.shape[:2], np.uint8)
m[y0:y1, x0:x1] = red[y0:y1, x0:x1]
pts = cv2.findNonZero(m)
hull = cv2.convexHull(pts)
m[:] = 0
cv2.fillConvexPoly(m, hull, 1)
m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
m[:, :162] = 0                       # lettering ends at x=161; never touch it
m[:, 230:] = 0
print('seal mask px', int(m.sum()))
out = lama_gpu.inpaint(g, m, (156, 248, 230, 320), scale=2, clip=(140, 236, 232, 326))
Image.fromarray(out).save(os.path.join(D, 'g256_noseal.png'))
Image.fromarray(m * 255).save(os.path.join(D, 'seal_mask.png'))
d = (np.abs(out.astype(int) - gi).sum(-1) > 0)
print('changed', int(d.sum()), 'outside mask', int((d & (m == 0)).sum()))
