# -*- coding: utf-8 -*-
"""Common helpers for the v1.9m credits re-letter job (read-only on sources)."""
import sys, os
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_audit_20261009'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import dec
from dgs2tool.arc import parse_arc

X = (os.environ['TGAA_ROOT'] + r'\_gaps\image_pass2_20261010\_x')
CUR = os.path.join(X, r'CUR1_upd\c0\archive')
JP = os.path.join(X, r'JP1_base\c0\archive')
OUT = (os.environ['TGAA_ROOT'] + r'\_gaps\v19m\credits_new')
WORK = os.path.join(OUT, 'work')
FONT = (os.environ['TGAA_ROOT'] + r'\_gaps\v19m\fonts\Merriweather.ttf')
BG = (30, 30, 40)


def members(root, which):
    """which = 'f' or 's' -> {short_name: (full_member_name, bytes)}"""
    p = os.path.join(root, 'UI_credit_%s_jpn.arc' % which)
    res = {}
    for e in parse_arc(open(p, 'rb').read())['entries']:
        n = e.name.replace('\\', '/')
        short = n.split('/')[-1]
        res[short] = (e.name, e.data, e)
    return res


def decode(b):
    r = dec.decode(b)
    a = r[0] if isinstance(r, tuple) else r
    return np.asarray(a, np.uint8)


def on_bg(rgba, scale=1):
    im = Image.fromarray(rgba, 'RGBA')
    bg = Image.new('RGBA', im.size, BG + (255,)); bg.alpha_composite(im)
    bg = bg.convert('RGB')
    if scale != 1:
        bg = bg.resize((im.width * scale, im.height * scale), Image.NEAREST)
    return bg


def font(size, wght=600, wdth=112, opsz=18):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([wght, wdth, opsz])
    return f
