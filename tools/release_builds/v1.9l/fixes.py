# -*- coding: utf-8 -*-
"""Write PB/FIXES.tsv from work/out/<id>_check.json + the verdicts below."""
import json, os
W = os.path.dirname(os.path.abspath(__file__))
PB = os.path.dirname(W)
IDMAP = json.load(open(os.path.join(W, 'idmap.json')))
# Columns are the ones the readers use: id, container, member, verdict, sha256. Ids not listed are 'flag wrong'.
FIXED = {200, 201, 203, 204, 208, 209, 210, 211, 212, 213, 214, 215, 216, 218, 219, 220,
         227, 228, 229, 236, 237, 238, 239, 240, 244, 245, 247, 248, 249, 251, 253, 254,
         255, 256, 258, 259, 263, 264, 265, 266, 267, 268, 269, 270, 273, 274, 275, 276,
         277, 278, 279, 287, 288, 289}
LEFT = {202, 206, 230, 250, 260, 283, 284, 286}
rows = ['id\tcontainer\tmember\tverdict\tsha256']
for i in range(200, 290):
    info = IDMAP[str(i)]
    v = 'fixed' if i in FIXED else 'left' if i in LEFT else 'flag wrong'
    p = os.path.join(W, 'out', '%d_check.json' % i)
    chk = json.load(open(p)) if os.path.exists(p) and v == 'fixed' else {}
    rows.append('\t'.join([str(i), 'T1dlc ' + info['member'].split('/')[0], info['member'], v,
                           chk.get('sha256', '-')]))
open(os.path.join(PB, 'FIXES.tsv'), 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
print(len(rows) - 1, 'rows;', sum(1 for r in rows[1:] if '\tfixed\t' in r), 'fixed')
missing = [i for i in sorted(FIXED) if not os.path.exists(os.path.join(PB, '%d_new.tex' % i))]
print('fixed but no tex:', missing)
