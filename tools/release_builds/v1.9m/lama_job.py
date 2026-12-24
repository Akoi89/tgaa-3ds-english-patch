# -*- coding: utf-8 -*-
"""lama_job.py base box scales : base_rgb.npy + base_mask.npy -> base_out.npy (LaMa, GPU venv)."""
import os
import sys, ast
import numpy as np
sys.path.insert(0, os.environ['TGAA_WORK'] + '/_shared')
import lama_gpu

base, box, scales = sys.argv[1], ast.literal_eval(sys.argv[2]), ast.literal_eval(sys.argv[3])
clip = ast.literal_eval(sys.argv[4]) if len(sys.argv) > 4 else None
rgb = np.load(base + '_rgb.npy'); m = np.load(base + '_mask.npy')
out = rgb
for s in scales:
    out = lama_gpu.inpaint(out, m, box, scale=s, clip=clip)
np.save(base + '_out.npy', out)
print('lama', lama_gpu.DEVICE, box, scales, int(m.sum()))
