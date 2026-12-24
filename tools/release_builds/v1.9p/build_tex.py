import os, sys, time
import numpy as np
from PIL import Image
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T1\_work'))
import fixlib
W = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work')
OUT = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical')
R = (os.environ['TGAA_WORK'] + r'\pics\raw')
blob10 = open(R + r'\ours\item0_03_10_1_BM_NOMIP.tex', 'rb').read()
blob00 = open(R + r'\jp\item0_03_00_1_BM_NOMIP.tex', 'rb').read()
jpblob = open(R + r'\jp\item0_03_10_1_BM_NOMIP.tex', 'rb').read()
ship = fixlib.decode1(blob10)
jpd = fixlib.decode1(jpblob)
assert (jpd[..., 3] == 255).all() and (ship[..., 3] == 255).all()
emask = np.load(os.path.join(W, 'erase_mask.npy'))
H, Wd = emask.shape


def blockany(m):
    return m.reshape(H // 4, 4, Wd // 4, 4).any(axis=(1, 3)).repeat(4, 0).repeat(4, 1)


for opt in 'AB':
    final = np.array(Image.open(os.path.join(W, 'raw_%s.png' % opt)).convert('RGB'))
    rgba = np.dstack([final, np.full((H, Wd), 255, np.uint8)])
    cover = np.load(os.path.join(W, 'cover_%s.npy' % opt)) > 0
    # divider and junction pixels the lettering script wrote
    div = np.zeros((H, Wd), bool)
    div[265:321, 116] = True
    div[283:286, 114:119] = True
    div[302:305, 114:119] = True
    E = emask | cover | div
    # check 1: outside the edited area the PNG equals the JP base
    out_jp = int(((rgba != jpd).any(-1) & ~E).sum())
    out_ship = int(((rgba != ship).any(-1) & ~E).sum())
    ys, xs = np.where((rgba != ship).any(-1) & ~E)
    print('%s: pixels outside edit area that differ from JP base: %d ; from shipped texture: %d%s' % (
        opt, out_jp, out_ship, (' (bbox x %d-%d y %d-%d, Scarlet art)' % (xs.min(), xs.max(), ys.min(), ys.max())) if out_ship else ''))
    diff_ship = (rgba != ship).any(-1)
    touch = blockany(E)
    t = time.time()
    blob = fixlib.encode(jpblob, rgba, touch)
    d1 = fixlib.decode1(blob)
    d2 = fixlib.decode2(blob)
    print('  encode %.1f s; decode1 vs decode2 max diff %d; len %d == %d; header equal %s' % (
        time.time() - t, np.abs(d1.astype(int) - d2.astype(int)).max(), len(blob), len(jpblob), blob[:20] == jpblob[:20]))
    # round-trip error against the PNG
    err = np.abs(d1[..., :3].astype(int) - rgba[..., :3].astype(int))
    reg = blockany(E)
    print('  round trip error in redrawn blocks: max %d mean %.2f (RGB abs, %d px); over all touched blocks: max %d mean %.2f' % (
        err[reg].max(), err[reg].mean(), reg.sum(), err[touch].max(), err[touch].mean()))
    # on the text pixels only (cover coverage > 0)
    tp = cover | div
    print('  on lettering pixels only: max %d mean %.2f (%d px)' % (err[tp].max(), err[tp].mean(), tp.sum()))
    # outside touched blocks: decode equals shipped bytes
    print('  untouched blocks identical to the JP decode (Capcom bytes): %s ; touched block count %d of %d' % (
        bool((d1[~touch] == jpd[~touch]).all()), int(touch.sum() // 16), (H // 4) * (Wd // 4)))
    # outside edit area, decoded result vs JP base
    o = np.abs(d1[..., :3].astype(int) - jpd[..., :3].astype(int)).max(-1)
    print('  decoded result outside edit area vs JP base: differing px %d, max %d' % (int(((o > 0) & ~blockany(E)).sum()), int(o[~blockany(E)].max())))
    # same edit applied against the state-1 member
    blobb = fixlib.encode(blob00, rgba, touch)
    print('  state-1 member (00_1) decode equals state-2 result: %s' % bool((fixlib.decode1(blobb) == d1).all()))
    Image.fromarray(final).save(os.path.join(OUT, 'med%s_1_512.png' % opt))
    Image.fromarray(d1[..., :3]).save(os.path.join(OUT, 'RT_med%s.png' % opt))
    open(os.path.join(W, 'med%s_item0_03_10_1.tex' % opt), 'wb').write(blob)
    np.save(os.path.join(W, 'E_%s.npy' % opt), E)
