# -*- coding: utf-8 -*-
"""Static Bahnschrift SemiBold SemiCondensed instance (option A0, must render like the variable font),
then print the outlines of t and e so the crossbar edit can be planned.

    python make_fonts.py            -> fonts/bahn_sbsc_static.ttf + glyph dump
"""
import os
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
SRC = r'C:\Windows\Fonts\bahnschrift.ttf'
STATIC = os.path.join(FONTS, 'bahn_sbsc_static.ttf')


def make_static():
    os.makedirs(FONTS, exist_ok=True)
    f = TTFont(SRC)
    inst = instancer.instantiateVariableFont(f, {'wght': 600, 'wdth': 87.5})
    inst.save(STATIC)
    return STATIC


def dump(path, names=('t', 'e')):
    f = TTFont(path)
    gs = f.getGlyphSet()
    glyf = f['glyf']
    for n in names:
        g = glyf[n]
        coords, ends, flags = g.getCoordinates(glyf)
        print('glyph', n, 'advance', f['hmtx'][n], 'bbox', (g.xMin, g.yMin, g.xMax, g.yMax), 'contours', len(ends))
        s = 0
        for ci, e in enumerate(ends):
            pts = [(tuple(coords[i]), flags[i] & 1) for i in range(s, e + 1)]
            print('  contour', ci, pts)
            s = e + 1
    print('OS/2 xHeight', f['OS/2'].sxHeight, 'capHeight', f['OS/2'].sCapHeight, 'ascender', f['hhea'].ascent, 'descender', f['hhea'].descent)


if __name__ == '__main__':
    p = make_static() if not os.path.exists(STATIC) else STATIC
    dump(p)
