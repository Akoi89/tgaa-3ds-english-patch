# -*- coding: utf-8 -*-
"""python covers_run.py VARIANT [n,n..]   env COVER_FONT / COVER_OUTLINE / COVER_SHADOW / COVER_GLOW
Builds covers with PB/src/covers_pb.py (copy of cover_build/simple.py with style knobs), run from the
read-only cover_build folder; Ep 0 gets COVER_ERASE=lama and the shipped stamp 'DLC 1.0.21'.
Writes work/cov/<VARIANT>/<id>.png and prints the diff against the shipped cover."""
import os, sys
import numpy as np
from PIL import Image
W = os.path.dirname(os.path.abspath(__file__))
CB = (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\cover_build')
sys.path.insert(0, os.path.join(CB, 'lib'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_picturebook'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
sys.path.insert(0, os.path.join(W, '..', 'src'))
os.chdir(CB)
os.environ['COVER_ERASE'] = 'lama'
import covers_pb as C          # noqa: E402
import stamp_dlc_covers as SC  # noqa: E402
IDS = {0: 219, 1: 228, 2: 238, 3: 248, 4: 258, 5: 268, 6: 278, 7: 288, 8: 210}
var = sys.argv[1]
ns = [int(v) for v in sys.argv[2].split(',')] if len(sys.argv) > 2 else list(range(9))
out = os.path.join(W, 'cov', var)
os.makedirs(out, exist_ok=True)
for n in ns:
    im = np.asarray(C.build(n).convert('RGBA'))
    if n == 0:
        im = SC.draw_stamp(im, 'DLC 1.0.21')
    Image.fromarray(im).save(os.path.join(out, '%d.png' % IDS[n]))
    sh = np.asarray(Image.open(os.path.join(W, 'sh', '%d.png' % IDS[n])).convert('RGBA'))
    print(var, n, IDS[n], 'diff vs shipped px', int((im != sh).any(-1).sum()), flush=True)
