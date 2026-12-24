# -*- coding: utf-8 -*-
"""Where each character lands on a page (same layout and baseline arithmetic as typeset.render).

char_boxes(text, box, fontfile, px, lhf) -> list of (line_no, char, x0, y0, x1, y1) in page pixels
(float; y0..y1 is the line cell).
"""
import numpy as np
from PIL import ImageFont

import harness as H

T = H.T


def char_boxes(text, box, fontfile, px, lhf):
    S = 4
    f = ImageFont.truetype(fontfile[0], px * S)
    if fontfile[1]:
        f.set_variation_by_name(fontfile[1])
    w = box[2] - box[0]
    lines = T.layout(text, f, w * S)
    lh = round(px * lhf) * S
    gap = lh // 2
    asc = f.getmetrics()[0]
    out, y, ln = [], 0, 0
    for l in lines:
        if l == '':
            y += gap
            continue
        top = y + (lh - px * S) // 2 - (asc - px * S * 0.78)
        base = top + asc                     # baseline, 4x space
        for i, ch in enumerate(l):
            xa, xb = f.getlength(l[:i]), f.getlength(l[:i + 1])
            out.append((ln, ch, box[0] + xa / S, box[1] + y / S, box[0] + xb / S, box[1] + (y + lh) / S, box[1] + base / S))
        y += lh
        ln += 1
    return out, lines


def words_with(boxes, word):
    """Start indices in boxes where `word` appears as a whole word."""
    s = ''.join(b[1] if i == 0 or b[0] == boxes[i - 1][0] else '\n' + b[1] for i, b in enumerate(boxes))
    # rebuild the index map (the joins added '\n' at line starts)
    idx, flat = [], []
    for i, b in enumerate(boxes):
        if i and b[0] != boxes[i - 1][0]:
            flat.append('\n'); idx.append(None)
        flat.append(b[1]); idx.append(i)
    s = ''.join(flat)
    hits, k = [], 0
    import re
    for m in re.finditer(r'(?<![A-Za-z])%s(?![A-Za-z])' % word, s):
        hits.append(idx[m.start()])
    return hits
