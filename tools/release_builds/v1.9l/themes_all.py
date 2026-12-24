# -*- coding: utf-8 -*-
"""All 8 theme pages: title glow closed across word gaps (close_px 14) + HOME Menu labels -> out/<id>_new_rgb.png"""
import json, os
import numpy as np
from PIL import Image
import themes, home
W = os.path.dirname(os.path.abspath(__file__))
IDS = {1: 229, 2: 239, 3: 249, 4: 259, 5: 269, 6: 279, 7: 289, 8: 211}
ref = np.asarray(Image.open(os.path.join(W, 'jp', '279.png')).convert('RGB'))
for n, i in IDS.items():
    a, res = themes.page_title('aoc%02d_theme' % n, 14)
    out, info = home.do(res, ref)
    vis = np.zeros(out.shape[:2], bool); vis[8:248, 24:424] = True
    out[~vis] = a[~vis]
    Image.fromarray(out).save(os.path.join(W, 'out', '%d_new_rgb.png' % i))
    open(os.path.join(W, 'out', '%d_log.txt' % i), 'w').write('title close_px 14 (theme_titles chain otherwise identical); home %s\n' % json.dumps(info, default=str))
    print(i, json.dumps(info, default=str), flush=True)
