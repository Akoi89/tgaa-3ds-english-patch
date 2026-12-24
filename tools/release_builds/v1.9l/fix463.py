# -*- coding: utf-8 -*-
"""463: TGAA2 DLC story card 'The British Empire' (supplied generated art, title composited by banner_title.py,
mapped into the texture by banner_swap.py). Rebuild with the same recipe, writing only here:
  - title: same face (Harukaze), same ink/halo, same left edge and optical centre, but the span ends before
    Sholmes' hat brim (measured silhouette edge x 0.481 of the art at the title row) instead of 0.520;
  - body (option B only): see fix463_body.py.
Sanity check first: x1f = 0.520 must reproduce the shipped texture."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *

ART = (os.environ['TGAA_ROOT'] + r'\github_repo\dlc_banner_art\Gemini_Generated_Image_cqixacqixacqixac.jpg')
FACE = (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\_fontcheck\harukaze_full\Harukaze-Regular.ttf')
INK, HALO = (53, 17, 14), (209, 192, 153)
YMID, X0 = 0.2763, 0.075
SOLVED = (173, 71, 2438, 1410)
BOX = (6, 5, 400, 240)
VIS = (24, 8, 424, 248)


def title_on(im, title, x1f):
    im = im.copy()
    W, H = im.size
    x0, x1 = int(X0 * W), int(x1f * W)
    bw, ymid = x1 - x0, int(YMID * H)
    size = 10
    while True:
        f = ImageFont.truetype(FACE, size + 2)
        b = f.getbbox(title)
        if b[2] - b[0] > bw:
            break
        size += 2
    f = ImageFont.truetype(FACE, size)
    b = f.getbbox(title)
    ImageDraw.Draw(im).text((x0 - b[0], ymid - (b[1] + b[3]) // 2), title, font=f,
                            fill=INK, stroke_width=max(2, size // 30), stroke_fill=HALO)
    return im, size, (x0 - b[0] + b[2])


def to_tex(im, jp):
    cb = SOLVED; x0, y0, x1, y1 = BOX
    sx = (cb[2] - cb[0]) / float(x1 - x0); sy = (cb[3] - cb[1]) / float(y1 - y0)
    crop = im.crop((int(round(cb[0] - x0 * sx)), int(round(cb[1] - y0 * sy)),
                    int(round(cb[2] + (400 - x1) * sx)), int(round(cb[3] + (240 - y1) * sy))))
    full = np.asarray(crop.resize((400, 240), Image.LANCZOS))
    out = jp.copy()
    out[VIS[1]:VIS[3], VIS[0]:VIS[2], :3] = full
    return out


if __name__ == '__main__':
    jpb = raw('JP', 463); jp = decode(jpb); sh = decode(raw('SH', 463))
    art = Image.open(ART).convert('RGB')
    im, size, xend = title_on(art, 'The British Empire', 0.520)
    rep = to_tex(im, jp)
    d = np.abs(rep.astype(int) - sh.astype(int))
    print('sanity: rebuild at 0.520 vs shipped: max diff %d, mean %.3f (size %d)' % (d.max(), d.mean(), size))
    X1F = float(os.environ.get('X1F', 0.462))
    im, size, xend = title_on(art, 'The British Empire', X1F)
    print('title span 0.075..%.3f -> %d px, ends at art x %d (%.3f); hat edge at the title row 0.481' % (X1F, size, xend, xend / art.width))
    im.save(os.path.join(OUT, '_w', '463_titled_art.png'))
    new = to_tex(im, jp)
    r = finish(463, new, jpb)
    print('sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
    sheets(463, jp, sh, r['decoded'], alpha=True, crop=(24, 8, 424, 248), scale=2)
    sheet(os.path.join(OUT, '463_cmp_title.png'), [jp, sh, r['decoded']], ['JP', 'shipped', 'new (title refit)'], crop=(24, 8, 300, 80), scale=4)
