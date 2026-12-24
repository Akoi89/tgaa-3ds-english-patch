# -*- coding: utf-8 -*-
"""After apply_b.py: check all 66, copy them into final/, verify, write applied_report.txt and the
before/after sheets applied_<page>.png (3x nearest-neighbour).

    python finalize_b.py
Before = _bak_final_pre_tfix_20260927/ (byte copy of final/ as shipped in v1.9c, made 2026-09-27).
"""
import hashlib
import json
import os
import shutil

import numpy as np
from PIL import Image

import apply_b as AB
import sheets as S

HERE = AB.HERE
PB = AB.PB
FINAL = os.path.join(PB, 'final')
BAK = os.path.join(PB, '_bak_final_pre_tfix_20260927')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def rgb(p):
    return np.asarray(Image.open(p).convert('RGB'))


def main():
    com = AB.commentary()
    allp = sorted(f[:-4] for f in os.listdir(BAK) if f.endswith('.png'))
    assert len(allp) == 76
    other = [p for p in allp if p not in com]
    assert len(other) == 10, other
    infos = {}
    for p in com:
        j = json.load(open(os.path.join(AB.AW, p + '.json')))
        assert j['repro_diff_px'] == 0 and j['same_line_breaks'] and j['same_char_positions'] and j['outside_t_cell_reach3'] == 0, j
        assert j['changed_px'] > 0, p
        infos[p] = j
    # the 10 non-commentary pages must be untouched in final/ before and after
    for p in other:
        assert sha(os.path.join(FINAL, p + '.png')) == sha(os.path.join(BAK, p + '.png')), p
    for p in com:
        shutil.copyfile(os.path.join(AB.OUTP, p + '.png'), os.path.join(FINAL, p + '.png'))
    # verify
    lines = []
    n_same_other = sum(sha(os.path.join(FINAL, p + '.png')) == sha(os.path.join(BAK, p + '.png')) for p in other)
    n_copy = sum(sha(os.path.join(FINAL, p + '.png')) == sha(os.path.join(AB.OUTP, p + '.png')) for p in com)
    tot = dict(changed=0, strict=0, t=0)
    rows = []
    for p in com:
        a, b = rgb(os.path.join(BAK, p + '.png')), rgb(os.path.join(FINAL, p + '.png'))
        d = (a != b).any(-1)
        assert int(d.sum()) == infos[p]['changed_px'], p
        vis = np.zeros(d.shape, bool); vis[8:248, 24:424] = True
        assert not (d & ~vis).any(), p + ' changed outside the visible window'
        j = infos[p]
        tot['changed'] += j['changed_px']; tot['strict'] += j['outside_t_cell_strict']; tot['t'] += j['n_t']
        rows.append('%-16s %-9s %2d px  lhf %.2f  t %3d  changed px %5d  outside t advance cell %4d (max delta %2d)  outside t cell+3px %d  max delta %3d  lines same %s  positions same %s%s' % (
            p, j['kind'], j['px'], j['lhf'], j['n_t'], j['changed_px'], j['outside_t_cell_strict'], j['max_delta_outside_strict'],
            j['outside_t_cell_reach3'], j['max_delta_inside'], j['same_line_breaks'], j['same_char_positions'], '  (+labels.py)' if j['labels'] else ''))
    lines.append('Option B applied to final/ (2026-09-27). Before = _bak_final_pre_tfix_20260927/ (v1.9c shipped pages).')
    lines.append('Commentary pages re-rendered: %d; copied into final/ and hash-checked: %d; non-commentary pages byte-identical to backup: %d of %d (%s)' % (
        len(com), n_copy, n_same_other, len(other), ', '.join(other)))
    lines.append('Every page: shipped font through the same chain reproduces final/ with 0 differing px; B line breaks and all character positions identical;')
    lines.append('every changed px inside a t cell widened by the 3 px LANCZOS reach (x and y); nothing outside the visible window x 24..424, y 8..248.')
    lines.append('Totals: %d t, %d changed px, %d of them outside the t advance cell proper (the moved glyph ink and filter reach into the neighbours\' cells).' % (
        tot['t'], tot['changed'], tot['strict']))
    lines.append('labels.py LaMa fill noise outside the t reach, kept at the shipped value: %s' % (
        ', '.join('%s %d px' % (p, infos[p].get('label_lama_noise_kept_shipped', 0)) for p in com if infos[p]['labels'])))
    lines.append('')
    lines += rows
    open(os.path.join(HERE, 'applied_report.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines[:6]))
    # sheets: T_FIX's three pages (10/11/12 px) + the page with the most t
    by_t = max(com, key=lambda p: infos[p]['n_t'])
    picks = []
    for want, p in ((10, 'aoc08_design_01'), (11, 'aoc01_design_00'), (12, 'aoc07_design_00')):
        if infos[p]['px'] != want or p == by_t:
            p = max((q for q in com if infos[q]['px'] == want and q != by_t), key=lambda q: infos[q]['n_t'])
        picks.append(p)
    picks.append(by_t)
    for p in picks:
        j = infos[p]
        x0, y0, x1, y1 = j['box']
        crop = (max(24, x0 - 4), max(8, y0 - 4), min(424, x1 + 4), min(248, y1 + 4))
        a = Image.open(os.path.join(BAK, p + '.png')).convert('RGB')
        b = Image.open(os.path.join(FINAL, p + '.png')).convert('RGB')
        d = (np.asarray(a) != np.asarray(b)).any(-1)
        m = np.asarray(b).copy() // 3 + 170
        m[d] = (220, 0, 0)
        big = lambda im: im.crop(crop).resize(((crop[2] - crop[0]) * 3, (crop[3] - crop[1]) * 3), Image.NEAREST)
        sheet = S.vcat([S.label(big(a), 'BEFORE: shipped v1.9c page', S.LABEL_SMALL, 22),
                        S.label(big(b), 'AFTER: option B (t edited only)', S.LABEL_SMALL, 22),
                        S.label(big(Image.fromarray(m)), 'changed pixels in red (%d px)' % j['changed_px'], S.LABEL_SMALL, 22)], gap=10)
        sheet = S.label(sheet, '%s  %d px, %d t%s  -  3x nearest-neighbour, 1 block = 1 screen pixel' % (
            p, j['px'], j['n_t'], ', most t in the book' if p == by_t else ''), S.LABEL_FONT, 32)
        sheet.save(os.path.join(HERE, 'applied_%s.png' % p))
        print('sheet applied_%s.png (%d px, %d t)' % (p, j['px'], j['n_t']))


if __name__ == '__main__':
    main()
