# -*- coding: utf-8 -*-
"""Decode JP and shipped textures for ids 200-289 into work/jp, work/sh; map id -> page; check
dlc_picturebook/final/<page>.png == shipped decode."""
import csv, os, sys, json, hashlib
import numpy as np
from PIL import Image
ROOT = os.environ['TGAA_ROOT']
AUD = os.path.join(ROOT, '_gaps', 'image_audit_20261009')
sys.path.insert(0, AUD)
import dec
W = os.path.dirname(os.path.abspath(__file__))
SH = os.path.join(ROOT, '_gaps', 'issue1_20261007', '_trees', 'T1dlc')
JP = os.path.join(AUD, '_x', 'JP1_dlc')
FINAL = os.path.join(ROOT, 'dlc_picturebook', 'final')
os.makedirs(os.path.join(W, 'jp'), exist_ok=True); os.makedirs(os.path.join(W, 'sh'), exist_ok=True)
rows = [r for r in csv.DictReader(open(os.path.join(AUD, 'INVENTORY.tsv'), encoding='utf-8'), delimiter='\t')
        if 200 <= int(r['id']) <= 289]
idmap = {}
for r in rows:
    i = int(r['id']); mem = r['member']
    page = os.path.basename(mem).replace('_BM_NOMIP_HQ.tex', '')
    out = {}
    for tag, base in (('jp', JP), ('sh', SH)):
        b = open(os.path.join(base, *mem.split('/')), 'rb').read()
        a, note = dec.decode(b)
        Image.fromarray(a).save(os.path.join(W, tag, '%d.png' % i))
        out[tag] = a
    fp = os.path.join(FINAL, page + '.png')
    fin = 'n/a'
    if os.path.exists(fp):
        f = np.asarray(Image.open(fp).convert('RGB'))
        fin = 'eq' if np.array_equal(f, out['sh'][:, :, :3]) else 'DIFF %d px' % (f != out['sh'][:, :, :3]).any(-1).sum()
    idmap[i] = dict(page=page, member=mem, fmt=r['format'], final=fin,
                    alpha_min=int(out['sh'][:, :, 3].min()), jp_alpha_min=int(out['jp'][:, :, 3].min()))
    print(i, page, r['format'], fin, idmap[i]['alpha_min'], idmap[i]['jp_alpha_min'])
json.dump(idmap, open(os.path.join(W, 'idmap.json'), 'w'), indent=1)
