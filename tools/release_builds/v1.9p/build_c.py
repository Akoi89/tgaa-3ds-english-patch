import os
import numpy as np
from PIL import Image
import gaps
O = np.load((os.environ['TGAA_WORK'] + r'\pics\redraw\card\O.npy'))[..., :3]
H = np.load('G1b.npy')[:, 256:].astype(np.float32); E = np.load('w_erased.npy').astype(np.float32)
out = E.copy()
# (rows y0:y1, cols x0:x1 in picture frame, shift in picture y). Turned frame: moving left = picture y increasing.
for (y0, y1, x0, x1, dy) in ((309, 365, 50, 80, 1), (239, 306, 50, 80, 3)):
    r = np.clip(H[y0:y1, x0:x1] / np.maximum(E[y0:y1, x0:x1], 1), 0, 1.05)
    r = np.where(r.mean(2, keepdims=True) > 0.96, 1.0, r)
    out[y0 + dy:y1 + dy, x0:x1] = out[y0 + dy:y1 + dy, x0:x1] * r
half = np.clip(np.rint(out), 0, 255).astype(np.uint8)
full = O.copy(); full[:, 256:] = half
np.save('G1c.npy', full); Image.fromarray(full).save('cardG1c_512.png')
print('left half equals ours:', bool((full[:, :256] == O[:, :256]).all()))
print('word gaps BEFORE (G1b downscale) vs AFTER (G1c):')
gaps.analyse(np.array(Image.open('g256_used.png')), 'before')
gaps.analyse(half, 'after G1c')
