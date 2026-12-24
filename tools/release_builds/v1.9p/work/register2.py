import os
import numpy as np, cv2
from PIL import Image
from scipy.optimize import minimize
TEX = (os.environ['TGAA_WORK'] + r'\pics\tex')
W = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work')
icon = np.array(Image.open(os.path.join(TEX, 'item0_03_10_jp.png')).convert('RGB')).astype(np.float32).mean(2)
jpt = np.array(Image.open(os.path.join(TEX, 'item0_03_10_1_jp.png')).convert('RGB')).astype(np.float32).mean(2)
UP = 4
hp = lambda a, s=3: a - cv2.GaussianBlur(a, (0, 0), s)
ti = hp(icon)
src = np.float32([[262, 6], [506, 6], [506, 346], [262, 346]])
H0 = np.load(os.path.join(W, 'H_icon.npy'))
T = np.array([[1, 0, -UP], [0, 1, -UP], [0, 0, 1]], np.float32)
H1 = T @ H0
dst0 = cv2.perspectiveTransform(np.float32([src]), H1)[0]
ones = np.ones((512, 512), np.float32)


def warp(a, H):
    up = cv2.warpPerspective(a, H, (512, 512), flags=cv2.INTER_LINEAR)
    return cv2.resize(up, (128, 128), interpolation=cv2.INTER_AREA)


def score(p, ret=False):
    dst = (dst0 + p.reshape(4, 2) * UP).astype(np.float32)
    H = cv2.getPerspectiveTransform(src, dst)
    w = hp(warp(jpt, H))
    m = cv2.erode((warp(ones, H) > 0.99).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    a = w[m]; b = ti[m]
    r = float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))
    return (r, H) if ret else -r


best = None
rng = np.random.default_rng(3)
for k in range(10):
    s0 = np.zeros(8) if k == 0 else rng.uniform(-1.2, 1.2, 8)
    r = minimize(score, s0, method='Powell', options=dict(xtol=0.01, ftol=1e-6, maxiter=4000))
    if best is None or r.fun < best.fun:
        best = r
        print('NCC %.4f' % -r.fun, flush=True)
rho, H = score(best.x, True)
np.save(os.path.join(W, 'H_icon2.npy'), H)
print('final hp-luminance NCC %.4f' % rho, 'quad', (cv2.perspectiveTransform(np.float32([src]), H)[0] / UP).round(2).tolist())
