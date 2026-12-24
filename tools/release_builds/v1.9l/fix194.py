# #194 DLC menu icons: reuse the accepted clean plate (Capcom JP plate, JP glyphs erased, menuicon_rebuild.py
# 2026-09-15) and re-letter: same face (Blackford) and ink as shipped, but each label sized to keep the JP side
# margin and centred on the JP label's own centre line (JP glyph ink measured per tile).
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit'))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import fixlib as F
import menuicon_rebuild as MR
I = 194
J = F.img(I); SH = F.img(I, 'sh')
clean = np.asarray(Image.open((os.environ['TGAA_ROOT'] + r'\dlc_story_audit\_menuicon\dlc_menuicon_clean.png'))).copy()
assert (clean[..., 3] == J[..., 3]).all()
m = MR.glyph_mask(J[..., :3].copy(), grow=1)
S = 4
f0 = float(os.environ.get('PX', '12.75'))      # shipped size; only shrunk where a label would break the margin
MARG = None
geo = []
for r, y in enumerate(MR.YS):
    for c, x in enumerate(MR.XS):
        t = m[y:y + MR.T, x:x + MR.T]
        ys, xs = np.where(t)
        geo.append(dict(r=r, c=c, x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(ys.max())))
jp_margin = min(min(g['x0'], MR.T - 1 - g['x1']) for g in geo)
jp_cy = [ (g['y0'] + g['y1']) / 2 for g in geo]
print('JP label: min side margin', jp_margin, 'centre rows', sorted(set(jp_cy)), 'widths', sorted(set(g['x1'] - g['x0'] + 1 for g in geo)))
# frame inner edge: the plate's bevel line ~7 px in; JP labels keep >= jp_margin px from the tile edge
big = Image.new('L', (J.shape[1] * S, J.shape[0] * S), 0)
d = ImageDraw.Draw(big)
log = []
maxw = float(os.environ.get('MAXW', '52'))     # JP's widest label (編集後記) is 50 px: x177-226 on the ruler v/194rr.png
for g in geo:
    t = MR.LABELS[g['r']][g['c']]
    px = f0
    while True:
        f = ImageFont.truetype(MR.FONT, int(round(px * S)))
        l, tp, rr, b = d.textbbox((0, 0), t, font=f, anchor='ls')
        if (rr - l) / S <= maxw or px < 9:
            break
        px -= 0.25
    # vertical: centre the capital height on the JP label centre line
    capt = -d.textbbox((0, 0), 'H', font=f, anchor='ls')[1] / S
    cy = float(os.environ.get('CY', '54.5'))      # JP label centre row in the tile (ruler: rows 133-146 of tile y85)
    base = MR.YS[g['r']] + cy + capt / 2
    cx = MR.XS[g['c']] + float(os.environ.get('CXT', '36.5'))   # JP label centre column in the tile
    d.text((cx * S - (l + rr) / 2, base * S), t, font=f, fill=255, anchor='ls')
    log.append((t, px, round((rr - l) / S, 1), round(base, 1)))
a = np.asarray(big.resize((J.shape[1], J.shape[0]), Image.LANCZOS)).astype(np.float32)[..., None] / 255
rgb = clean[..., :3].astype(np.float32) * (1 - a) + np.array(MR.INK, np.float32) * a
new = np.dstack([np.clip(rgb + 0.5, 0, 255).astype(np.uint8), J[..., 3]])
print(json.dumps(log))
r = F.finish(I, new, alpha=True, scale=2)
print(r)
json.dump(dict(log=log, jp_margin=jp_margin, **r), open(os.path.join(F.WK, '194_result.json'), 'w'))
