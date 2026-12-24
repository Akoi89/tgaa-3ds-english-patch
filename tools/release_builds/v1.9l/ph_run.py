# -*- coding: utf-8 -*-
"""Placeholder covers 9-13 (ids 212-216): cover_build/placeholders.retitle with PH_ERASE=lama, font switchable.
python ph_run.py repro|lnum"""
import os, sys
import numpy as np
from PIL import Image
W = os.path.dirname(os.path.abspath(__file__))
CB = (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\cover_build')
sys.path.insert(0, CB); sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_picturebook'))
os.environ['PH_ERASE'] = 'lama'
import placeholders as P
if sys.argv[1] == 'lnum':
    P.F = os.path.join(W, 'fonts', 'Candarab_lnum.ttf')
for issue, i in zip(range(9, 14), range(212, 217)):
    src = os.path.join(W, 'jp', '%d.png' % i)
    out = np.asarray(P.retitle(src, issue).convert('RGBA'))
    sh = np.asarray(Image.open(os.path.join(W, 'sh', '%d.png' % i)).convert('RGBA'))
    print(sys.argv[1], issue, i, 'diff vs shipped px', int((out != sh).any(-1).sum()), flush=True)
    if sys.argv[1] == 'lnum':
        Image.fromarray(out).save(os.path.join(W, 'out', '%d_new_rgba.png' % i))
