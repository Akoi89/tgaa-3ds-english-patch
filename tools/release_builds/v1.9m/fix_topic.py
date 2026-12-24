# -*- coding: utf-8 -*-
"""Ids 30/31/312/313/314: Dance topic atlases.
- flavour slot 2 (280,440,424,456) and slot 4 (280,472,400,488) replaced by Capcom's PC lettering
  (together_topic00_eng / topic02_eng for TGAA1, BB together_topic03_eng for TGAA2 topic03), 4:1 box downscale,
  integer aligned (Capcom's lines sit in the same slots, measured by m30.py).
- blackletter F of 'Deduction Failed' (sprite rect 390..420 x 348..381, half-open): the hairline tip in column 420
  folded into column 419 (max alpha) and the glyph raised 1 px so its bottom row 381 is inside the rect.
- ALT variant (not the deliverable): all four flavour slots from Capcom, written as <id>_alt4_*.png for review.
"""
import json, os
import numpy as np
from lib import *
from pcdown import down

SLOTS = {1: (280, 424, 424, 440), 2: (280, 440, 424, 456), 3: (280, 456, 368, 472), 4: (280, 472, 400, 488)}
PCS = OUT + r'\src\pc'
PC00 = PCS + r'\UI_cmn_eng__UI_3_mg_30_together_tex_together_topic00_BM_NOMIP_eng.png'
PC02 = PCS + r'\30_together__together_topic02_BM_NOMIP_eng.png'
PC03 = PCS + r'\30_together_BB__together_topic03_BM_NOMIP_eng.png'
SRC = {30: PC00, 312: PC00, 31: PC02, 313: PC02, 314: PC03}
FR = (390, 348, 420, 381)          # F sprite rect, half-open


def put_slot(img, pcd, s):
    x0, y0, x1, y1 = SLOTS[s]
    blk = pcd[y0:y1, x0:x1].copy()
    blk[blk[..., 3] == 0, :3] = 255
    img[y0:y1, x0:x1] = blk


def fix_F(img):
    x0, y0, x1, y1 = FR
    reg = img[y0:y1 + 1, x0:x1 + 1].copy()              # rows 348..381, cols 390..420
    assert reg[0, :, 3].max() == 0, 'row 348 not empty'
    tip = reg[:, -1, 3].astype(int)
    reg[:, -2, 3] = np.maximum(reg[:, -2, 3], tip).astype(np.uint8)   # fold column 420 into 419
    reg[:, -1, 3] = 0
    shifted = np.zeros_like(reg); shifted[..., :3] = 255
    shifted[:-1] = reg[1:]                               # raise 1 px
    img[y0:y1 + 1, x0:x1 + 1] = shifted
    return int((tip > 0).sum())


def build(i, alt=False):
    cur_t = open(OUT + r'\src\%d_cur.tex' % i, 'rb').read()
    cur = decode(cur_t)
    pcd = down(load(SRC[i]), 4)
    new = cur.copy()
    # clear the old slot ink first (flat transparent plate: alpha-only element, no LaMa needed)
    for s in ((1, 2, 3, 4) if alt else (2, 4)):
        put_slot(new, pcd, s)
    n = fix_F(new)
    new = q4(new)
    # ink must stay inside slots / F rect
    for s in (2, 4):
        x0, y0, x1, y1 = SLOTS[s]
        assert new[y0:y1, x0:x1, 3].any()
    assert new[348:381, 420, 3].max() == 0 and new[381, 390:421, 3].max() == 0
    tex = encode_like(new, cur_t)
    return cur_t, cur, new, tex, n


if __name__ == '__main__':
    res = {}
    built = {}
    for i in (30, 31, 312, 313, 314):
        cur_t, cur, new, tex, n = build(i)
        built[i] = tex
        jp = load(OUT + r'\src\%d_jp.png' % i)
        res[i] = finish(i, jp, cur, new, tex, (276, 340, 476, 492),
                        extra=dict(F_tip_px_folded=n, capcom_src=os.path.basename(SRC[i])))
        _, _, newa, texa, _ = build(i, alt=True)
        save(newa, OUT + r'\%d_alt4_new.png' % i)
        zoom_sheet([cur, new, newa], ['%d shipped' % i, '%d new (lines 2+4 Capcom)' % i, '%d ALT all 4 Capcom' % i],
                   (276, 418, 428, 492), OUT + r'\%d_alt4_zoom.png' % i, scale=4)
        print(i, res[i])
    res['twins'] = {'30==312 tex': built[30] == built[312], '31==313 tex': built[31] == built[313],
                    '30==312 shipped': open(OUT + r'\src\30_cur.tex', 'rb').read() == open(OUT + r'\src\312_cur.tex', 'rb').read(),
                    '31==313 shipped': open(OUT + r'\src\31_cur.tex', 'rb').read() == open(OUT + r'\src\313_cur.tex', 'rb').read()}
    print(res['twins'])
    json.dump(res, open(OUT + r'\topic_metrics.json', 'w'), indent=1, default=int)
