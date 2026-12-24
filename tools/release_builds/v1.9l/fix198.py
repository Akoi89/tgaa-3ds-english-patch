# #198 title logo atlas: the logo_white sprite (title_top_main.gui rect 0,328-384,448) carries rows 335-341
# (x 92-291, alpha 1..84) that are byte-for-byte the fan logo's soft top edge; our silhouette starts at row 342, so
# they float as a faint bar over THE GREAT. Clear their alpha; nothing else changes. Built from the shipped file
# (the English logo is ours; the JP atlas holds the Japanese logo).
import sys, os, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import fixlib as F
I = 198
S = F.img(I, 'sh').copy(); Fn = F.img(I, 'fan')
band = np.zeros(S.shape[:2], bool); band[335:342, 0:400] = True
assert ((S[..., 3] == Fn[..., 3]) | ~band).all() and (S[..., 3][band] <= 90).all()
n = int((S[..., 3][band] > 0).sum())
new = S.copy(); new[..., 3][band] = 0
blob = F.encode(F.raw(I, 'sh'), new)
d1 = F.decode1(blob); d2 = F.decode2(blob)
open(os.path.join(F.T1, '198_new.tex'), 'wb').write(blob)
Image.fromarray(d1).save(os.path.join(F.T1, '198_new.png'))
J = F.img(I, 'jp')
F.sheet(os.path.join(F.T1, '198_cmp.png'), [J, S, d1], ['JP', 'shipped', 'new'], 2)
a = os.path.join(F.WK, '_b.png'); b = os.path.join(F.WK, '_w.png')
F.sheet(a, [S, d1], ['shipped / black', 'new'], 4, (0, 0, 0), box=(80, 326, 300, 352))
F.sheet(b, [S, d1], ['shipped / white', 'new'], 4, (255, 255, 255), box=(80, 326, 300, 352))
A_, B_ = Image.open(a), Image.open(b)
o = Image.new('RGB', (A_.width, A_.height + B_.height + 8), (255, 0, 255)); o.paste(A_, (0, 0)); o.paste(B_, (0, A_.height + 8))
o.save(os.path.join(F.T1, '198_cmp_bw.png'))
p2, m2 = F.psnr(d1, d2, vis=False)
r = dict(sha=hashlib.sha256(blob).hexdigest(), cleared=n, psnr_dec2=p2, maxerr_dec2=m2,
         identical_outside=bool((d1[~band] == S[~band]).all()))
print(r)
json.dump(r, open(os.path.join(F.WK, '198_result.json'), 'w'))
