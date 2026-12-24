# -*- coding: utf-8 -*-
"""Id 195: TGAA1 bookshelf p0101_10. Start from the JAPANESE 3DS texture (keeps the 3DS colours everywhere), erase
its title 'The Protocols' with LaMa on a thin glyph mask, and set Capcom's PC title 'Ship Protocols' (2:1 premultiplied
box downscale, integer aligned: Capcom's title sits on the same rows 147..155 as the JP one) recoloured to the 3DS
gold by a luminance-rank transfer from the JP title's own pixels (cream fill, navy outline). Underline, subtitle, compass
and everything else stay JP."""
import json
import numpy as np
from scipy import ndimage as ndi
from lib import *
from pcdown import down

cur_t = open(OUT + r'\src\195_cur.tex', 'rb').read()
jp_t = open(OUT + r'\src\195_jp.tex', 'rb').read()
jp = decode(jp_t); cur = decode(cur_t)
pc = down(load(OUT + r'\src\pc\place0101_eng__GO_place_p0101_p0101_10_BM_NOMIP_eng.png'), 2)
Y0, Y1, X0, X1 = 146, 156, 31, 91          # title band (rows 146..155); underline starts at row 156


def dist(a):
    ref = np.concatenate([a[139:145, 32:94, :3].reshape(-1, 3), a[163:167, 82:94, :3].reshape(-1, 3)]).astype(float)
    med = np.median(ref, 0)
    return np.sqrt(((a[..., :3].astype(float) - med) ** 2).sum(-1))


dj, dp = dist(jp), dist(pc)
band = np.zeros(dj.shape, bool); band[Y0:Y1, X0:X1] = True
mj = band & (dj > 30)
mj = ndi.binary_dilation(mj, np.ones((3, 3), bool)) & band          # 1 px grow, never into the underline
mp = band & (dp > 30)
tall = np.zeros(dj.shape, bool); tall[139:Y1, X0:X1] = True              # JP 'P' ascender reaches row 141
mj2 = ndi.binary_dilation(tall & (dj > 30), np.ones((3, 3), bool)) & tall
mjl = mj2 | (band & ndi.binary_dilation(mp, np.ones((3, 3), bool)))
plate = lama_run('195', jp[..., :3].copy(), mjl, (X0, 139, X1, Y1), scales=(4, 2))

# recolour Capcom title pixels to the JP title palette (quantile map per channel, on solid letter pixels)
sj = jp[..., :3][band & (dj > 60)].astype(float)
sp = pc[..., :3][band & (dp > 60)].astype(float)
qs = np.linspace(0, 100, 101)


def lum(c):
    return c[..., 0] * 0.299 + c[..., 1] * 0.587 + c[..., 2] * 0.114


sj = jp[..., :3][band & (dj > 30)].astype(float)
sp = pc[..., :3][band & (dp > 30)].astype(float)
jl = np.sort(lum(sj)); jord = sj[np.argsort(lum(sj))]
pl = np.sort(lum(sp))


def recol_rows():
    """luminance-rank transfer per row band (rows y-1..y+1), so the JP fill's top-to-bottom gold gradient carries
    over: a Capcom pixel at luminance quantile q takes the mean JP title colour at quantile q (window +-6 %)."""
    out = np.zeros(pc[..., :3].shape)
    for y in range(Y0, Y1):
        rows = np.zeros(band.shape, bool); rows[max(Y0, y - 1):min(Y1, y + 2)] = True
        sj = jp[..., :3][band & rows & (dj > 30)].astype(float)
        sp = pc[..., :3][band & rows & (dp > 30)].astype(float)
        if len(sj) < 5 or len(sp) < 5:
            continue
        jord = sj[np.argsort(lum(sj))]; pl = np.sort(lum(sp)); n = len(jord)
        for x in range(X0, X1):
            q = np.interp(lum(pc[y, x, :3].astype(float)), pl, np.linspace(0, 1, len(pl)))
            a0 = int(max(0, (q - 0.06) * n)); a1 = int(min(n, (q + 0.06) * n + 1))
            out[y, x] = jord[a0:a1].mean(0)
    return out


alpha = np.clip((dp - 15) / 20.0, 0, 1) * band
new = jp.copy()
rgb = plate.astype(float)
rc = recol_rows()
comp = alpha[..., None] * rc + (1 - alpha[..., None]) * rgb
new[..., :3] = np.where(band[..., None], comp, np.where(mjl[..., None], plate, jp[..., :3])).round().clip(0, 255).astype(np.uint8)
assert jp_t[:20] == cur_t[:20] and len(jp_t) == len(cur_t)
tex = encode_like(new, jp_t)            # JP blocks byte-for-byte except the re-lettered title blocks
m = finish(195, jp, cur, new, tex, (24, 136, 100, 176),
           extra=dict(erase_px=int(mjl.sum()), note='JP base, LaMa under JP title, Capcom title recoloured to JP gold'))
json.dump(m, open(OUT + r'\m195_metrics.json', 'w'), indent=1, default=float)
print(m)
dbg = jp.copy(); dbg[mjl] = (255, 0, 255, 255)
zoom_sheet([jp, dbg, np.dstack([plate, jp[..., 3]]), pc, new, decode(tex)], ['JP', 'erase mask', 'JP plate', 'Capcom/2', 'new', 'new decoded'],
           (28, 140, 96, 170), OUT + r'\tmp\195_dbg.png', scale=6)
