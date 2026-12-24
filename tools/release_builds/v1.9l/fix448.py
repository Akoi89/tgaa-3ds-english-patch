# -*- coding: utf-8 -*-
"""448: chr574 p1101_09 trunk panel. Capcom's PC English panel is a yellow grid with no lettering (no PC Japanese
copy of this chr574 texture exists to diff against; the place1101 p1101_09 is a different picture). Nothing
there needs translating, so the professional fix is the JP texture unchanged, byte for byte."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
IID = 448
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
open(os.path.join(OUT, '448_new.tex'), 'wb').write(jpb)
save_png(jp, os.path.join(OUT, '448_new.png'))
d2 = second_decode(jpb)
print('sha', sha(jpb), 'second decoder max diff', int(np.abs(d2.astype(int) - jp.astype(int)).max()))
sheets(IID, jp, sh, jp, alpha=False, crop=(112, 256, 208, 324), scale=6)
