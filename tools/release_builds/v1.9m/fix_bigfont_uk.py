# British "Objection!" atlas (bigfont_uk_default, fmt 16 = 8bpp mask, 512x512, Morton-tiled): the shipped gui draws each band
# from x 0..400 (font 0,0-400,160; line 0,160-400,320; shadow 0,320-400,480), but the word's ink spans x 56..445, so the
# end of the "n" and the "!" are cut on screen (rig 2026-10-11, OBJ_british_002_1_word_3x.png). Fix: translate rows 0..479
# left by DX so the union ink (56..445) is centred in 0..400; vacated right columns take the row's own edge value.
# Pure translation of a lossless format: no resampling. Both games ship the same file (sha ff8844d5).
import sys, os, hashlib
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_audit_20261009'))
import numpy as np
from PIL import Image
import dec

SRC = (os.environ['TGAA_ROOT'] + r'\_gaps\image_pass2_20261010\_x\CUR1_upd\c0\UI\1_ig\12_cutin\tex\bigfont_uk_default_GSM_NOMIP.tex')
OUT = (os.environ['TGAA_ROOT'] + r'\_gaps\v19m\bigfont')
os.makedirs(OUT, exist_ok=True)
b = open(SRC, 'rb').read()
assert hashlib.sha256(b).hexdigest()[:8] == 'ff8844d5' and b[13] == 16 and len(b) == 20 + 512 * 512
pay = np.frombuffer(b[20:], np.uint8).reshape(-1, 1)
img = dec.untile(pay, 512, 512)[..., 0].copy()            # (512,512) linear
r = dec.decode(b); chk = np.asarray(r[0] if isinstance(r, tuple) else r)[..., 3]
assert (chk == img).all(), 'untile disagrees with decoder'

lo, hi = 56, 445
DX = int(round((lo + hi) / 2 - 200))                         # 50
new = img.copy()
rows = slice(0, 490)                                   # 480..489: the shadow j-tail continues below the band
band = img[rows]
# the columns that drop off the left edge must be pure background
for y0, y1 in ((0, 160), (160, 320), (320, 480)):
    seg = img[y0:y1, :DX]
    vals, cnt = np.unique(img[y0 + 8:y1 - 8], return_counts=True)
    bg = vals[cnt.argmax()]
    assert np.abs(img[y0 + 8:y1 - 8, :DX].astype(int) - bg).max() <= 4, ('ink in dropped columns', y0)
new[rows, :512 - DX] = band[:, DX:]
new[rows, 512 - DX:] = band[:, 511:512]                     # edge-replicate the row's right value
ink_after = []
for y0, y1 in ((0, 160), (164, 320), (327, 480)):
    seg = new[y0:y1].astype(int); vals, cnt = np.unique(seg, return_counts=True); bg = vals[cnt.argmax()]
    xs = np.where((np.abs(seg - bg) > 4).sum(0) > 0)[0]; ink_after.append((y0, int(xs.min()), int(xs.max())))
print('DX', DX, 'ink after (band, x0, x1):', ink_after)
assert all(x1 <= 399 and x0 >= 0 for _, x0, x1 in ink_after)

# re-tile (inverse of dec.untile) and write
H = W = 512
tiles = np.zeros((H // 8, W // 8, 64), np.uint8)
for i in range(64):
    tiles[:, :, i] = new.reshape(H // 8, 8, W // 8, 8)[:, dec.MY[i], :, dec.MX[i]]
out = b[:20] + tiles.reshape(-1).tobytes()
assert len(out) == len(b)
r2 = dec.decode(out); back = np.asarray(r2[0] if isinstance(r2, tuple) else r2)[..., 3]
assert (back == new).all(), 'round trip failed'
open(os.path.join(OUT, 'bigfont_uk_default_GSM_NOMIP.tex'), 'wb').write(out)
print('written', hashlib.sha256(out).hexdigest())
# preview: shipped vs new, with the 400 px window drawn
def prev(m):
    rgb = np.stack([m] * 3, -1).copy(); rgb[:480, 400] = [255, 0, 0]; return Image.fromarray(rgb)
p = Image.new('RGB', (1034, 512), (255, 0, 255)); p.paste(prev(img), (0, 0)); p.paste(prev(new), (522, 0))
p.save(os.path.join(OUT, 'bigfont_uk_before_after.png'))
