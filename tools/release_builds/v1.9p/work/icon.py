import os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, (os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work'))
import letter
W = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work')
OUT = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical')
TEX = (os.environ['TGAA_WORK'] + r'\pics\tex')
icon = np.array(Image.open(os.path.join(TEX, 'item0_03_10_jp.png')).convert('RGB')).astype(np.float32)
UP = 4
icon_up = cv2.resize(icon, (128 * UP, 128 * UP), interpolation=cv2.INTER_CUBIC)
jpt = letter.jp                      # JP texture RGB (512x512 float)

Htot = np.load(os.path.join(W, 'H_icon2.npy'))


def warp_to_icon(a, flags=cv2.INTER_LINEAR):
    """texture-space float image -> icon space (area-filtered via 4x then box down)."""
    up = cv2.warpPerspective(a.astype(np.float32), Htot, (128 * UP, 128 * UP), flags=flags)
    return cv2.resize(up, (128, 128), interpolation=cv2.INTER_AREA)


# registration check: warped JP texture luminance vs icon luminance on the card face
lt = warp_to_icon(cv2.GaussianBlur(jpt.mean(2), (0, 0), 1.0))
cov = warp_to_icon(np.ones(jpt.shape[:2], np.float32))
face = cv2.erode((cov > 0.999).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0   # well inside the card
li = icon.mean(2)
# compare after removing a global gain/offset
a = lt[face]; b = li[face]
A = np.vstack([a, np.ones_like(a)]).T
g, o = np.linalg.lstsq(A, b, rcond=None)[0]
res = b - (g * a + o)
print('registration: face px %d, gain %.2f offset %.1f, residual std %.2f, corr %.3f' % (face.sum(), g, o, res.std(), np.corrcoef(a, b)[0, 1]))
quad = cv2.perspectiveTransform(np.float32([[[262, 6], [506, 6], [506, 346], [262, 346]]]), Htot)[0] / UP
print('card quad in icon px', quad.round(1).tolist())

# old lettering mask (texture space -> icon space)
emask = np.load(os.path.join(W, 'erase_mask.npy'))
mo = np.zeros(emask.shape, np.float32)
mo[:, 296:] = emask[:, 296:]
mo[:30, :] = 0
mo[250:, 414:] = 0          # old ink under the seal strip stays (not separable at 128 px; the seal must not be painted over)
mi = warp_to_icon(mo) > 0.04
mi = cv2.dilate(mi.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
# smooth fill of the old lettering on the icon (face pixels only, away from the frame, rule, seal and name text)
Hh, Ww = 128, 128
face_in = cv2.erode((cov > 0.999).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
# frame lines, ornament rule and seal in the texture: keep them out of the fill source
keep = np.zeros(emask.shape, np.float32)
keep[:, :] = 0
# frame = outer 24 px of the cover half
fr = np.zeros(emask.shape, np.float32); fr[:40, :] = 1; fr[318:, :] = 1; fr[:, :288] = 1; fr[:, 482:] = 1
rule = np.zeros(emask.shape, np.float32); rule[108:126, :] = 1
seal = np.zeros(emask.shape, np.float32); seal[248:322, 408:490] = 1
bad = cv2.dilate(((warp_to_icon(fr) + warp_to_icon(rule) + warp_to_icon(seal)) > 0.05).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
valid = face_in & ~mi & ~bad
filled = np.zeros((Hh, Ww), bool)
erased = icon.copy()
for sg in (1.5, 2.5, 4, 7, 12, 20, 32):
    V = valid.astype(np.float32)
    den = cv2.GaussianBlur(V, (0, 0), sg)
    ok = mi & ~filled & (den > 0.02)
    for c in range(3):
        num = cv2.GaussianBlur(icon[:, :, c] * V, (0, 0), sg)
        erased[:, :, c][ok] = (num / np.maximum(den, 1e-6))[ok]
    filled |= ok
print('old lettering px on icon %d, filled %d' % (mi.sum(), filled.sum()))

# tone map: texture ink colour -> icon (card face in the icon is lighter and hazier)
tex_face = np.median(jpt[40:100, 300:470].reshape(-1, 3), 0)
ico_face = np.median(erased[face & face_in].reshape(-1, 3), 0)
print('texture paper', tex_face.round(0), 'icon paper', ico_face.round(0))
gain = ico_face / tex_face


def make_icon(opt):
    layers = letter.build(opt)
    out = erased.copy()
    for cv, col, op in layers:
        # box text (left half, back box) is not on the cover
        a = cv.a.copy(); a[:, :260] = 0
        if a.max() == 0:
            continue
        ac = np.clip(warp_to_icon(a * op), 0, 1)[:, :, None]
        ink = np.array(col, np.float32) * gain * 0.92
        out = out * (1 - ac) + ink[None, None, :] * ac
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


if __name__ == '__main__':
    for opt in 'AB':
        ic = make_icon(opt)
        Image.fromarray(ic).save(os.path.join(OUT, 'icon128_%s.png' % opt))
        # outside the card (and its shadow) the icon must equal the shipped JP pixels
        shadow = cv2.dilate((cov > 0.001).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        ji = icon.astype(np.uint8)
        diff = (ic != ji).any(-1)
        print(opt, 'pixels differing from the JP icon: %d, all inside the card quad: %s' % (diff.sum(), bool((diff & ~shadow).sum() == 0)))
