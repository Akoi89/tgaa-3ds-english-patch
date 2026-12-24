# -*- coding: utf-8 -*-
"""Resolve credit_second_part.gui tile placement -> texture member, build joined strips per group, score seams.
Usage: python roll.py [cur|jp]"""
import sys, os, struct, json
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\issue1_20261007\build_gui'))
from gui2 import Gui
from cn import *

tag = sys.argv[1] if len(sys.argv) > 1 else 'cur'
b = open(os.path.join(WORK, tag, 'credit_second_part.gui'), 'rb').read()
g = Gui(b)
TT = g.offs[19 - 1] if False else 0x5c70


def s(off):
    e = b.index(b'\0', g.o_str + off); return b[g.o_str + off:e].decode('ascii', 'replace')


# texture table: 48-byte records at offs[9] (0x5c70) ... up to offs[18]
t0 = g.offs[9]; n = (g.offs[18] - t0) // 48
texid = {}
for i in range(n):
    r = struct.unpack_from('<12I', b, t0 + i * 48)
    path = s(r[6]) if r[6] != 0xFFFFFFFF else None
    texid[r[0]] = (s(r[7]), path.split('\\')[-1] if path else None)
pool = g.offs[27]          # int/float pool used by type-7 props
groups = []; cur = None
for ob in g.objs:
    if ob['type'] == 'root':
        cur = dict(name=ob['name'], tiles=[]); groups.append(cur); continue
    if ob['type'] != 'tex':
        continue
    P = {p['name']: p['val'] for p in g.props_of(ob)}
    tid = struct.unpack_from('<I', b, pool + P['Texture'])[0]
    short, member = texid.get(tid, ('?', None))
    cur['tiles'].append(dict(obj=ob['name'], posx=P['PosX'], posy=P['PosY'], size=list(P['Size'][:2]),
                             rect=list(P['mTextureRect']), tex=member, texname=short, cp=P['ControlPoint']))
for gr in groups:
    print(gr['name'])
    for t in gr['tiles']:
        print('   %-8s x=%8.1f y=%5.1f size=%s rect=%s cp=%s %s' % (t['obj'], t['posx'], t['posy'], t['size'], t['rect'], t['cp'], t['tex']))
json.dump(groups, open(os.path.join(WORK, 'roll_%s.json' % tag), 'w'), indent=1)
