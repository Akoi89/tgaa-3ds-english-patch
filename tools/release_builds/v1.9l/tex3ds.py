# -*- coding: utf-8 -*-
"""Minimal 3DS .tex decoders for LOOKING: fmt 14 A4 (8x8 Morton tiles, low nibble = first pixel),
fmt 12 LA44 and fmt 3 / 0x11 via tex_view. Header 20 B, dims via tex_view.dims3ds."""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
import tex_view  # noqa: E402

_MX = np.array([(i & 1) | ((i & 4) >> 1) | ((i & 16) >> 2) for i in range(64)])
_MY = np.array([((i & 2) >> 1) | ((i & 8) >> 2) | ((i & 32) >> 3) for i in range(64)])


def _untile(px, w, h):
    img = np.zeros((h, w), px.dtype)
    tiles = px.reshape(-1, 64)
    t = 0
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            img[ty + _MY, tx + _MX] = tiles[t]
            t += 1
    return img


def decode(b):
    fmt = b[13]
    w, h = tex_view.dims3ds(b)
    if fmt == 14:
        raw = np.frombuffer(b[20:20 + w * h // 2], np.uint8)
        px = np.empty(w * h, np.uint8)
        px[0::2] = raw & 15
        px[1::2] = raw >> 4
        a = _untile(px, w, h) * 17
        return Image.fromarray(np.dstack([np.full_like(a, 255)] * 3 + [a]).astype(np.uint8))
    return tex_view.preview(b)
