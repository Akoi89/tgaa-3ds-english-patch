# -*- coding: utf-8 -*-
"""Re-letter the f_ cards. Unchanged lines are moved as exact pixel blocks (integer dy) or left in place; changed
lines are erased (they sit on transparency, so erasing = alpha 0) and rendered with the calibrated style.
Writes png/<member>.png and work/f_layout.json. Fan pitches (baseline to baseline, measured by fit_f_all.py):
title->title 20, title->name 32, name->name 32, name->next block's first line 38."""
import json, sys
from cn import *
from style import render_fill, shadow, composite, over
from calib_f import load

C = json.load(open(os.path.join(WORK, 'calib_f.json')))
AX = tuple(C['axes']); SS = C['ss']; COL = np.array(C['colour']); SH = C['shadow']
FITS = json.load(open(os.path.join(WORK, 'f_fits.json')))
PITCH = {'TT': 20, 'TN': 32, 'NN': 32, 'NT': 38, 'BLOCK_NN': 38}

# new layout: list of blocks; each line = ('keep', old_index) or (kind, text). Mode 'centre' = whole card re-stacked
# with fan pitches about the old first..last baseline midpoint; 'same' = baselines unchanged (same line count);
# 'blocks' = given blocks re-spaced, each about its own old midpoint (cards whose blocks sit at fixed halves).
SPEC = {
    'f_credit_d_ad': ('same', [[('keep', 0), ('T', 'Scenario / Planning'), ('keep', 2)], [('keep', 3), ('T', 'Character Designs'), ('keep', 5)]]),
    'f_credit_ef': ('same', [[('T', 'Visual Effects'), ('keep', 1), ('N', 'Chieko Akizuki')]]),
    'f_credit_model00': ('centre', [[('T', 'Character Modelling'), ('T', 'Lead Modeller'), ('N', 'Tomohiko Osumi')], [('keep', 3), ('keep', 4)]]),
    'f_credit_model01': ('centre', [[('keep', 1), ('N', 'Takahiro Oranaka')], [('T', 'In-game Illustrations'), ('T', 'Lead Artist'), ('N', 'Midori Yamamoto')]]),
    'f_credit_motion00': ('centre', [[('keep', 2 - 2), ('T', 'Lead Animator'), ('keep', 1), ('keep', 3), ('keep', 4)]]),
    'f_credit_motion01': ('centre', [[('keep', 1), ('keep', 2), ('keep', 3)]]),
    'f_credit_p': ('same', [[('T', 'Sound Team Management'), ('keep', 1)], [('keep', 2), ('keep', 3)], [('T', 'Producer'), ('N', 'Shintaro Kojima')]]),
    'f_credit_plan': ('same', [[('keep', 0), ('keep', 1), ('N', 'Atsushi Jodai')], [('T', 'Scripting'), ('keep', 4), ('keep', 5)]]),
    'f_credit_pm_sd': ('same', [[('T', 'Lead Planner'), ('T', 'Team Manager'), ('keep', 2)], [('T', 'Lead Scripter'), ('keep', 4)]]),
    'f_credit_scroll00': ('centre', [[('T', 'Backgrounds'), ('T', 'Lead Artist'), ('keep', 1)], [('keep', 3), ('keep', 4)]]),
    'f_credit_scroll01': ('centre', [[('keep', 1), ('keep', 2), ('keep', 3)]]),
    'f_credit_soft00': ('centre', [[('keep', 2), ('T', 'Lead Programmer'), ('N', 'Jyunichi Shiba')], [('keep', 3), ('keep', 4)]]),
    'f_credit_soft01': ('centre', [[('N', 'Yuki Urabe'), ('keep', 2), ('keep', 3)]]),
    'f_credit_sound': ('blocks', [[('T', 'Sound Effects'), ('T', 'Lead Sound Designer'), ('keep', 1)], [('T', 'Additional Music'), ('keep', 3)]]),
    'f_credit_ui': ('centre', [[('T', 'UI Design'), ('T', 'Lead Designer'), ('keep', 1)], [('N', 'Noh Eul'), ('keep', 4), ('N', 'Yoichi Tanoue')]]),
}
# motion00: the old line 2 is "Character Animations" (the repeated heading); its pixels are re-used for the new
# first line "Character Animations" (same text, same style), and old line 0 "Character Animations Lead" is erased.
# soft00 likewise re-uses old line 2 "Programming" for the heading.
SPEC['f_credit_motion00'] = ('centre', [[('keep', 2), ('T', 'Lead Animator'), ('keep', 1)], [('keep', 3), ('keep', 4)]])
# old block structure (for 'blocks' mode midpoints): indices of old lines per old block
OLD_BLOCKS = {'f_credit_sound': [[0, 1], [2, 3]]}


def old_baselines(card):
    fl = FITS[card]; b = []
    for i, f in enumerate(fl):
        if f['y'] is not None:
            b.append(int(round(f['y'])))
        else:   # squeezed line the fit could not take: previous baseline + fan pitch
            p = fl[i - 1]
            b.append(b[-1] + PITCH[p['kind'] + f['kind']])
    return b


def assign(a, boxes):
    """Owner line index for each pixel with alpha > 0 (-1 = none)."""
    H, W = a.shape[:2]
    own = np.full((H, W), -1, int)
    ys, xs = np.where(a[..., 3] > 0)
    for y, x in zip(ys, xs):
        best = None
        for i, (y0, y1, x0, x1) in enumerate(boxes):
            if x0 - 4 <= x <= x1 + 5 and y0 - 4 <= y <= y1 + 6:
                d = 0 if y0 <= y <= y1 else (y0 - y if y < y0 else y - y1)
                if best is None or d < best[0]:
                    best = (d, i)
        if best is not None:
            own[y, x] = best[1]
    return own


def layout(card, mode, blocks, ob):
    kinds = []
    for bl in blocks:
        kinds.append([FITS[card][l[1]]['kind'] if l[0] == 'keep' else l[0] for l in bl])
    if mode == 'same':
        flat = [l for bl in blocks for l in bl]
        assert len(flat) == len(ob), (card, len(flat), len(ob))
        return [ob[i] for i in range(len(flat))]
    if mode == 'centre':
        bs = [0]
        prev = None
        for bi, ks in enumerate(kinds):
            for li, k in enumerate(ks):
                if prev is not None:
                    bs.append(bs[-1] + (PITCH[prev + k] if li > 0 else (PITCH['NT'] if k == 'T' else PITCH['BLOCK_NN'])))
                prev = k
        mid_old = (ob[0] + ob[-1]) / 2
        off = int(round(mid_old - (bs[0] + bs[-1]) / 2))
        return [b + off for b in bs]
    if mode == 'blocks':
        out = []
        for bi, ks in enumerate(kinds):
            idx = OLD_BLOCKS[card][bi]
            mid = (ob[idx[0]] + ob[idx[-1]]) / 2
            bs = [0]
            for p, q in zip(ks, ks[1:]):
                bs.append(bs[-1] + PITCH[p + q])
            off = int(round(mid - (bs[0] + bs[-1]) / 2))
            out += [b + off for b in bs]
        return out


def build(card):
    a = load(card)                                    # float RGBA 0..255 (decoded shipped)
    fl = FITS[card]; ob = old_baselines(card)
    mode, blocks = SPEC[card]
    flat = [l for bl in blocks for l in bl]
    nb = layout(card, mode, blocks, ob)
    boxes = [f['box'] for f in fl]
    own = assign(a, boxes)
    sizes = {k: float(np.median([f['size'] for f in fl if f['kind'] == k and f['size']])) for k in 'TN'
             if any(f['kind'] == k and f['size'] for f in fl)}
    sizes.setdefault('T', 15.25); sizes.setdefault('N', 25.0)
    out = np.zeros_like(a)
    loose = a.copy(); loose[own >= 0] = 0
    out = over(out, loose)                            # pixels owned by no line (none expected) stay
    rec = []
    for l, base in zip(flat, nb):
        if l[0] == 'keep':
            i = l[1]; dy = base - ob[i]
            layer = np.where((own == i)[..., None], a, 0)
            if dy:
                layer = np.roll(layer, dy, axis=0)
                if dy > 0:
                    layer[:dy] = 0
                else:
                    layer[dy:] = 0
            out = over(out, layer)
            rec.append(dict(op='keep', old=i, text=fl[i]['text'], base=base, dy=dy))
        else:
            k, t = l
            m = render_fill(t, 256, 256, 128.0, float(base), sizes[k], *AX, SS, anchor='ms')
            s = shadow(m, SH)
            layer = composite(m, s, COL)
            ys, xs = np.where(layer[..., 3] > 8)
            out = over(out, layer)
            rec.append(dict(op='new', kind=k, text=t, base=base, size=sizes[k], ink_x=[int(xs.min()), int(xs.max())], ink_y=[int(ys.min()), int(ys.max())]))
            if xs.min() < 2 or xs.max() > 253:
                print('WARNING %s: "%s" ink %d..%d runs to the card edge' % (card, t, xs.min(), xs.max()))
    res = np.clip(np.round(out), 0, 255).astype(np.uint8)
    res[res[..., 3] == 0] = 0
    return res, dict(card=card, mode=mode, old_baselines=ob, new_baselines=nb, sizes=sizes, lines=rec)


if __name__ == '__main__':
    cards = sys.argv[1:] or list(SPEC)
    os.makedirs(os.path.join(OUT, 'png'), exist_ok=True)
    allrec = {}
    p = os.path.join(WORK, 'f_layout.json')
    if os.path.exists(p):
        allrec = json.load(open(p))
    for c in cards:
        img, rec = build(c)
        Image.fromarray(img, 'RGBA').save(os.path.join(OUT, 'png', c + '_BM_NOMIP.png'))
        allrec[c] = rec
        print(c, rec['mode'], 'old', rec['old_baselines'], 'new', rec['new_baselines'], 'sizes', rec['sizes'])
        for r in rec['lines']:
            print('    ', r)
    json.dump(allrec, open(p, 'w'), indent=1, default=float)
