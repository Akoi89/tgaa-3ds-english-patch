import os
import sys, numpy as np
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T1\_work'))
import fixlib
from PIL import Image
import fit
orig = open((os.environ['TGAA_WORK'] + r'\pics\raw\ours\item0_04_00_0_BM_NOMIP.tex'), 'rb').read()
O = fixlib.decode1(orig)
touch = np.zeros((512, 512), bool); touch[:, 256:] = True
print('seam in shipped (ours decoded): mean |col255-col256| = %.2f ; mean |col254-col255| = %.2f' % (np.abs(O[:, 255, :3].astype(int) - O[:, 256, :3].astype(int)).mean(), np.abs(O[:, 254, :3].astype(int) - O[:, 255, :3].astype(int)).mean()))
for n in sys.argv[1:] or ('G1', 'G1b'):
    comp = np.load(n + '.npy')
    rgba = np.concatenate([comp, np.full((512, 512, 1), 255, np.uint8)], 2)
    blob = fixlib.encode(orig, rgba, touch)
    d1 = fixlib.decode1(blob); d2 = fixlib.decode2(blob)
    print('== %s: len %d header equal %s dec1 vs dec2 max %d' % (n, len(blob), blob[:20] == orig[:20], np.abs(d1[..., :3].astype(int) - d2[..., :3].astype(int)).max()))
    print('LEFT half decoded == ours decoded:', bool((d1[:, :256] == O[:, :256]).all()))
    err = np.abs(d1[:, 256:, :3].astype(int) - comp[:, 256:].astype(int))
    print('right half error vs input: max %d mean %.3f PSNR %.2f' % (err.max(), err.mean(), 10 * np.log10(255 ** 2 / (err.astype(float) ** 2).mean())))
    ink = comp[:, 256:].astype(float).mean(2) < 100
    print('error on dark (ink) pixels: mean %.2f max %d' % (err[ink].mean(), err[ink].max()))
    Image.fromarray(d1[..., :3]).save('RT_%s.png' % n); np.save('rt_%s.npy' % n, d1[..., :3])
    dd = d1[..., :3].astype(int)
    print('seam decoded: mean |col255-col256| = %.2f, |col254-col255| = %.2f, |col256-col257| = %.2f ; mean RGB cols 250-255 %s | 256-261 %s' % (
        np.abs(dd[:, 255] - dd[:, 256]).mean(), np.abs(dd[:, 254] - dd[:, 255]).mean(), np.abs(dd[:, 256] - dd[:, 257]).mean(),
        dd[:, 250:256].reshape(-1, 3).mean(0).round(1), dd[:, 256:262].reshape(-1, 3).mean(0).round(1)))
    print('measure after ETC1 round trip:'); fit.bars(d1[:, 256:, :3], 'RT ' + n)
