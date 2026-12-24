# -*- coding: utf-8 -*-
"""Dump JP / shipped (CUR) textures for the 10 ids, plus Capcom PC candidates, into imgfix/src."""
import os, json, glob
import numpy as np
from lib import *

IDS = {
    30: (1, 'CUR1_upd', 'c0/UI/3_mg/30_together/tex/together_topic00_BM_NOMIP.tex', False),
    31: (1, 'CUR1_upd', 'c0/UI/3_mg/30_together/tex/together_topic02_BM_NOMIP.tex', False),
    312: (2, 'CUR2_upd', 'c0/UI/3_mg/30_together/tex/together_topic00_BM_NOMIP.tex', False),
    313: (2, 'CUR2_upd', 'c0/UI/3_mg/30_together/tex/together_topic02_BM_NOMIP.tex', False),
    314: (2, 'CUR2_upd', 'c0/UI/3_mg/30_together/tex/together_topic03_BM_NOMIP.tex', False),
    187: (1, 'CUR1_upd', 'c0/archive/evi3d_0_03_00_jpn.arc::item/item0_03_00/model/item0_03_00_1_BM_NOMIP.tex', False),
    189: (1, 'CUR1_upd', 'c0/archive/evi3d_0_03_10_jpn.arc::item/item0_03_10/model/item0_03_10_1_BM_NOMIP.tex', False),
    195: (1, 'CUR1_upd', 'c0/archive/place0101_jpn.arc::place/p0101/p0101_10_BM_NOMIP.tex', False),
    234: (1, 'CUR1_dlc', 'c4/tex/aoc02_design_04_BM_NOMIP_HQ.tex', True),
    422: (2, 'CUR2_upd', 'c0/UI/5_guide/50_tutorial/tex/guide_sce3_jpn_BM_NOMIP.tex', False),
}
S = os.path.join(OUT, 'src')
info = {}
for i, (g, cur, mem, dlc) in IDS.items():
    cb = read_member(cur, mem)
    jt = jp_tree(g, mem, dlc)
    jb = read_member(jt, mem) if jt else None
    open(os.path.join(S, '%d_cur.tex' % i), 'wb').write(cb)
    save(decode(cb), os.path.join(S, '%d_cur.png' % i))
    rec = dict(member=mem, cur=cur, cur_sha=sha(cb), cur_info=tex_info(cb), jp_tree=jt)
    if jb is not None:
        open(os.path.join(S, '%d_jp.tex' % i), 'wb').write(jb)
        save(decode(jb), os.path.join(S, '%d_jp.png' % i))
        rec.update(jp_sha=sha(jb), jp_info=tex_info(jb))
    info[i] = rec
    print(i, jt, rec['cur_info'], rec.get('jp_info'))

# Capcom PC
import pctex_rgba
P = os.path.join(S, 'pc'); os.makedirs(P, exist_ok=True)


def dump_pc(blob, name):
    try:
        im = pctex_rgba.decode(blob)
        im.save(os.path.join(P, name + '.png'))
        print('PC', name, im.size, hex(blob[13]))
    except Exception as ex:
        print('PC FAIL', name, ex)


for f in glob.glob(PC + r'\UI\3_mg\30_together*\tex\*.tex') + glob.glob(PC + r'\UI\5_guide\50_tutorial*\tex\guide_sce3*.tex'):
    dump_pc(open(f, 'rb').read(), os.path.basename(os.path.dirname(os.path.dirname(f))) + '__' + os.path.basename(f)[:-4])
for arcp, pat in ((PC + r'\archive\UI_cmn_eng.arc', 'together'), (PC + r'\archive\GO\place0101_eng.arc', 'p0101_10'),
                  (PC + r'\archive\GO\evi3d_0_03_00_eng.arc', 'item0_03_00_1')):
    a = parse_arc(open(arcp, 'rb').read())
    for e in a['entries']:
        if pat in e.name and e.name.endswith('.tex'):
            dump_pc(e.data, os.path.basename(arcp)[:-4] + '__' + e.name.replace('/', '_')[:-4])
json.dump(info, open(os.path.join(S, 'info.json'), 'w'), indent=1)
