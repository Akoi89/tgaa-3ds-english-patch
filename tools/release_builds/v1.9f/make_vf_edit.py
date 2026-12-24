# -*- coding: utf-8 -*-
"""Edit t (and optionally e) inside a copy of the VARIABLE bahnschrift.ttf, so every other glyph
renders byte-identically to the shipped pages (a static instance does not: fontTools rounds the
interpolated outlines, max 4-5 grey levels off on ~4-6k pixels per page).

The edit is a per-point offset added to the default master: offset = target - (t at SemiBold
SemiCondensed), where target is fontlab.make_variant's outline. gvar deltas are untouched, so the
SemiBold SemiCondensed instance gets exactly the target shape. hmtx lsb follows the new default xMin.

    python make_vf_edit.py NAME tL tR tB tShift [eB]
"""
import os
import sys

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

import fontlab as FL

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r'C:\Windows\Fonts\bahnschrift.ttf'
LOC = {'wght': 600, 'wdth': 87.5}


def build(name, t=None, e=None):
    target_path = FL.make_variant('_target_' + name, t=t, e=e)
    target = TTFont(target_path)['glyf']
    inst = TTFont(FL.STATIC)['glyf']
    vf = TTFont(SRC)
    glyf, hmtx = vf['glyf'], vf['hmtx']
    for gname, on in (('t', t), ('e', e)):
        if not on:
            continue
        g = glyf[gname]
        tc, ic = target[gname].coordinates, inst[gname].coordinates
        c = g.coordinates
        assert len(c) == len(tc) == len(ic)
        for i in range(len(c)):
            c[i] = (c[i][0] + tc[i][0] - ic[i][0], c[i][1] + tc[i][1] - ic[i][1])
        g.recalcBounds(glyf)
        hmtx[gname] = (hmtx[gname][0], g.xMin)
    out = os.path.join(FL.FONTS, name + '.ttf')
    vf.save(out)
    # proof: instancing the edited VF gives the target outline, and every other glyph is unchanged
    chk = instancer.instantiateVariableFont(TTFont(out), LOC)['glyf']
    ref = TTFont(FL.STATIC)['glyf']
    for gname in ('t', 'e'):
        a = [tuple(round(v) for v in q) for q in chk[gname].coordinates]; b = list(target[gname].coordinates)
        print('%s: instance vs target max |d| = %d units' % (gname, max(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for p, q in zip(a, b))))
    other = [n for n in TTFont(SRC).getGlyphOrder() if n not in ('t', 'e') and
             chk[n].numberOfContours > 0 and max(max(abs(round(p[0]) - q[0]), abs(round(p[1]) - q[1])) for p, q in zip(chk[n].coordinates, ref[n].coordinates)) > 1]
    print('other glyphs whose instance outline moved by more than 1 unit (rounding):', len(other))
    os.remove(target_path)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    t = dict(L=int(a[1]), R=int(a[2]), B=int(a[3]), shift=int(a[4]))
    e = dict(B=int(a[5])) if len(a) > 5 else None
    print(build(a[0], t, e))
