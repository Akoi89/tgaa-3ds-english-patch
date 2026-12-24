# system python: portrait icon tiles. JP icon is the base (tile, shadow, edge kept); the card face is replaced by the
# new 3D card front (decoded round-trip result) warped into the JP card quad.
import os
import sys, numpy as np, cv2
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T1\_work'))
import fixlib
from PIL import Image
R = (os.environ['TGAA_WORK'] + r'\pics\raw')
JI = fixlib.decode1(open(R + r'\jp\item0_04_10_BM_NOMIP_HQ.tex', 'rb').read())[..., :3]
OI = fixlib.decode1(open(R + r'\ours\item0_04_10_BM_NOMIP_HQ.tex', 'rb').read())[..., :3]
np.save('JI.npy', JI); np.save('OI.npy', OI)
# card mask: pale pixels (blue channel clearly above the yellow tile)
S = 8
big = cv2.resize(JI, (128 * S, 128 * S), interpolation=cv2.INTER_CUBIC)
m = (big[..., 2] > 168).astype(np.uint8)
m[:17 * S] = 0; m[111 * S:] = 0; m[:, :17 * S] = 0; m[:, 111 * S:] = 0
n, lab, st, _ = cv2.connectedComponentsWithStats(m)
i = 1 + np.argmax(st[1:, 4]); m = (lab == i).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
c = max(cnts, key=cv2.contourArea)
hull = cv2.convexHull(c)
for eps in (0.01, 0.015, 0.02, 0.03, 0.04):
    ap = cv2.approxPolyDP(hull, eps * cv2.arcLength(hull, True), True)
    if len(ap) == 4: break
quad = ap.reshape(-1, 2).astype(np.float32) / S
print('quad (icon px):', quad.round(1).tolist(), 'area', cv2.contourArea(quad))
# order TL, TR, BR, BL
s = quad.sum(1); d = quad[:, 0] - quad[:, 1]
tl = quad[np.argmin(s)]; br = quad[np.argmax(s)]; tr = quad[np.argmax(d)]; bl = quad[np.argmin(d)]
Q = np.array([tl, tr, br, bl], np.float32)
print('ordered', Q.round(1).tolist())
cen = Q.mean(0); inset = 0.9
Qi = Q + (cen - Q) / np.linalg.norm(cen - Q, axis=1, keepdims=True) * inset
# JP card illumination (glyph-free): dilate dark glyphs away, blur, normalise by its median
lumJ = JI.astype(np.float32).mean(2)
face = np.zeros((128, 128), np.uint8); cv2.fillConvexPoly(face, np.round(Q * 16).astype(np.int32), 255, lineType=cv2.LINE_AA, shift=4)
illum = cv2.GaussianBlur(cv2.dilate(lumJI := lumJ, np.ones((5, 5), np.uint8)), (0, 0), 2.0)
med = np.median(illum[face > 250]); shade = np.clip(illum / med, 0.9, 1.08)


def make(name):
    rt = np.load('rt_%s.npy' % name)[:, 256:]          # 512 x 256 x 3 decoded card front
    # pre-shrink with area filter to ~ 2x the destination, then warp
    w_dst = float(np.linalg.norm(Q[1] - Q[0])); h_dst = float(np.linalg.norm(Q[3] - Q[0]))
    pre = cv2.resize(rt, (int(round(w_dst * 3)), int(round(h_dst * 3))), interpolation=cv2.INTER_AREA).astype(np.float32)
    ph, pw = pre.shape[:2]
    src = np.array([[0, 0], [pw, 0], [pw, ph], [0, ph]], np.float32)
    # supersample the warp 4x then area-reduce for clean edges
    K = 4
    Mx = cv2.getPerspectiveTransform(src, Qi * K)
    war = cv2.warpPerspective(pre, Mx, (128 * K, 128 * K), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    msk = np.zeros((128 * K, 128 * K), np.uint8); cv2.fillConvexPoly(msk, np.round(Qi * K).astype(np.int32), 255)
    war = cv2.resize(war, (128, 128), interpolation=cv2.INTER_AREA)
    a = cv2.resize(msk, (128, 128), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255.0
    new = war * shade[..., None]
    core = a[..., 0] > 0.99
    gain = np.median(JI[core].astype(np.float32), axis=0) / np.median(new[core], axis=0)
    print('paper gain', gain.round(3))
    new = np.clip(new * gain, 0, 255)
    out = JI.astype(np.float32) * (1 - a) + new * a
    out = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    Image.fromarray(out).save('icon128_%s.png' % name)
    outside = (a[..., 0] == 0)
    print(name, 'icon: pixels outside inset card quad identical to JP:', bool((out[outside] == JI[outside]).all()), ' changed px', int((out != JI).any(2).sum()))
    return out


if __name__ == '__main__':
    make('G1')
