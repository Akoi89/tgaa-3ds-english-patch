# -*- coding: utf-8 -*-
"""Text rendering model for the fan's credit lettering: fill coverage m from Merriweather, shadow from a shifted,
blurred, gained copy of m. Composite = cream fill over black shadow, on transparency."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from cn import FONT

_fc = {}


def font(size, wght, wdth, opsz):
    k = (round(size * 100), wght, wdth, opsz)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_axes([wght, wdth, opsz])
        _fc[k] = f
    return _fc[k]


def text_width(text, size, wght, wdth, opsz, ss=4):
    f = font(size * ss, wght, wdth, opsz)
    return f.getlength(text) / ss


def render_fill(text, H, W, x, y, size, wght, wdth, opsz, ss=4, anchor='ls'):
    """Coverage (H, W) float 0..1 of text whose anchor point sits at float (x, y) in the canvas.
    ss>1: render at ss x and box-downsample (unhinted look); ss=1: native PIL render."""
    f = font(size * ss, wght, wdth, opsz)
    im = Image.new('L', (W * ss, H * ss), 0)
    ImageDraw.Draw(im).text((x * ss, y * ss), text, font=f, fill=255, anchor=anchor)
    a = np.asarray(im).astype(np.float64) / 255
    if ss > 1:
        a = a.reshape(H, ss, W, ss).mean((1, 3))
    return a


def shift(a, dx, dy):
    """Sub-pixel shift by bilinear interpolation (dx, dy may be fractional)."""
    from scipy.ndimage import shift as sh
    return sh(a, (dy, dx), order=1, mode='constant', cval=0)


def gauss(a, sigma):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(a, sigma, mode='constant') if sigma > 0 else a


def shadow(m, sh):
    """sh = dict(dx, dy, sigma, gain, op)"""
    s = gauss(shift(m, sh['dx'], sh['dy']), sh['sigma'])
    return np.clip(s * sh['gain'], 0, 1) * sh['op']


def composite(m, s, colour):
    """m fill coverage, s shadow coverage, colour (r,g,b) fill; shadow black. Returns float RGBA 0..255."""
    A = m + s * (1 - m)
    rgb = np.zeros(m.shape + (3,))
    nz = A > 1e-6
    for c in range(3):
        rgb[..., c][nz] = colour[c] * m[nz] / A[nz]
    return np.dstack([rgb, A * 255])


def over(base, top):
    """Porter-Duff over, float RGBA 0..255 (straight alpha)."""
    ba = base[..., 3:] / 255; ta = top[..., 3:] / 255
    oa = ta + ba * (1 - ta)
    rgb = np.where(oa > 1e-6, (top[..., :3] * ta + base[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-6), 0)
    return np.dstack([rgb, oa * 255])


def split(card, colour):
    """Measured layers from a decoded RGBA card: fill coverage f and shadow coverage s."""
    a = card.astype(np.float64)
    A = a[..., 3] / 255
    lum = a[..., :3].mean(2); clum = np.mean(colour)
    f = np.clip(A * lum / clum, 0, 1)
    s = np.where(f < 0.999, np.clip((A - f) / np.maximum(1 - f, 1e-6), 0, 1), 0)
    return f, s
