# -*- coding: utf-8 -*-
"""Re-letter the s_ roll on the joined strip and re-slice it into the same 37 chain tiles.
Model (measured on the fan's roll): columns are packed right to left with the fan's own gaps (9-10 px inside a
section, 78-79 px before each section's gear heading, 59 px before the Scarlet Study logo); lines sit on a
14.33 px baseline pitch, block gaps of 2 pitches, each column centred on its old baseline midpoint.
Unchanged lines are moved as exact pixel blocks (integer dx, dy); changed lines are erased (transparent
background, so erase = alpha 0) and rendered with the calibrated style. Growth from longer strings is taken
out of the 78-79 px section gaps evenly; the last gap before the Scarlet Study logo and everything left of it
(fan tiles) do not move.
Writes work/roll_new_rgba.png, png/<tile>.png for changed tiles, work/roll_plan.json."""
import json, sys
from fullroll import *
from style import render_fill, text_width
from sstyle import *
from roll_spec import CHANGE, STRUCT, WRAP, STEP, STEP_AFTER, REGROUP, IN_BLOCK, BETWEEN, COL_MID
from clusters import clusters

LINES = json.load(open(os.path.join(WORK, 'lines_cur.json')))
LB = {l['id']: l for l in LINES}
F = json.load(open(os.path.join(WORK, 'old_fits.json')))
R0 = roll('cur')
R = R0.astype(np.float64)
SCARLET = 354          # first line id of the Scarlet Study logo cluster (fixed anchor on the left)
INK = 34               # alpha threshold used for line detection and the fan's gap measurements


def fitkey(i):
    for si, st in enumerate(STRUCT):
        if i in st['old']:
            return 'S%d.%d' % (si, st['old'].index(i))
    return str(i)


def axis_of(key):
    f = F[key]
    return f['x'] + text_width(f['text'], f['size'], *AX) / 2


def ownership():
    """owner id per pixel (alpha>0): nearest line box (distance 0 inside), within 3 px of the box."""
    own = np.full(R.shape[:2], -1, int); best = np.full(R.shape[:2], 99.0)
    A = R0[..., 3] > 0
    for l in LINES:
        y0, y1, x0, x1 = max(0, l['y0'] - 3), min(255, l['y1'] + 3), max(0, l['x0'] - 3), min(W - 1, l['x1'] + 3)
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        dy = np.maximum(0, np.maximum(l['y0'] - yy, yy - l['y1'])); dx = np.maximum(0, np.maximum(l['x0'] - xx, xx - l['x1']))
        d = np.hypot(dy, dx)
        sub = (d < best[y0:y1 + 1, x0:x1 + 1]) & A[y0:y1 + 1, x0:x1 + 1]
        best[y0:y1 + 1, x0:x1 + 1][sub] = d[sub]; own[y0:y1 + 1, x0:x1 + 1][sub] = l['id']
    return own


def text_layer(kind, text, ax, base, xpad=6):
    """Render text centred (advance) on ax with baseline base; returns (x0, y0, RGBA float local), ink box."""
    w = text_width(text, SIZE[kind], *AX)
    X0 = int(np.floor(ax - w / 2)) - xpad; X1 = int(np.ceil(ax + w / 2)) + xpad
    m = render_fill(text, 256, X1 - X0, ax - X0, base, SIZE[kind], *AX, SS, anchor='ms')
    col = COLOUR[kind]
    lay = np.dstack([np.full(m.shape, c) for c in col] + [m * 255])
    ys, xs = np.where(m * 255 >= INK)
    return X0, lay, (int(ys.min()), int(ys.max()), X0 + int(xs.min()), X0 + int(xs.max()))


def plan_cluster(ids):
    """Items top to bottom: dict(kind, op 'px'|'txt', id or text, base_old, base_new, ax)."""
    ls = sorted(ids, key=lambda i: (LB[i]['y0'], LB[i]['x0']))
    items = []; done = set(); changed_count = False
    for i in ls:
        if i in done:
            continue
        st = next((s for s in STRUCT if i in s['old']), None)
        if st is not None:
            sidx = STRUCT.index(st)
            keys = ['S%d.%d' % (sidx, j) for j in range(len(st['old_text']))]   # merged boxes carry 2 texts
            olds = [F[k]['y'] for k in keys]
            ax = float(np.mean([axis_of(k) for k in keys]))
            run = dict(op='run', kind=st['kind'], texts=st['new'], olds=olds, ax=ax, ids=list(st['old']))
            items.append(run); done.update(st['old'])
            if st['kind'] != 'L' and len(st['new']) != len(st['old_text']):
                changed_count = True     # logo text sits in a fixed gear frame: centred, never re-flowed
            continue
        if i in WRAP:
            ax = axis_of(str(i))
            items.append(dict(op='run', kind=WRAP[i][0][0], texts=[t for _, t in WRAP[i]], olds=[F[str(i)]['y']], ax=ax, ids=[i]))
            changed_count = True; done.add(i); continue
        if i in CHANGE:
            k, old, new = CHANGE[i]
            items.append(dict(op='run', kind=k, texts=[new], olds=[F[str(i)]['y']], ax=axis_of(str(i)), ids=[i]))
            done.add(i); continue
        f = F.get(str(i))
        items.append(dict(op='px', id=i, olds=[f['y'] if f else None]))
        done.add(i)
    # vertical: same line count -> old baselines; else re-flow about the old midpoint
    if not changed_count:
        for it in items:
            if it['op'] == 'run':
                if len(it['texts']) == len(it['olds']):
                    it['news'] = list(it['olds'])
                else:   # logo text run inside a fixed gear frame: centred on its old midpoint
                    mid = (it['olds'][0] + it['olds'][-1]) / 2; n = len(it['texts']); s = STEP[it['kind']]
                    it['news'] = [mid + (j - (n - 1) / 2) * s for j in range(n)]
            else:
                it['dy'] = 0
        return items, False
    seq = []          # (item index, old first baseline, old last baseline, new relative baselines)
    for k, it in enumerate(items):
        assert it['olds'][0] is not None, ('cluster needs baselines for every line', it)
    rel = []; pos = 0.0; prev_old_last = None; prev_ids = []
    for it in items:
        if prev_old_last is not None:
            ov = [STEP_AFTER[i] for i in prev_ids if i in STEP_AFTER]
            pos += ov[0] if ov else it['olds'][0] - prev_old_last
        prev_ids = it.get('ids', [it.get('id')])
        n = len(it['texts']) if it['op'] == 'run' else 1
        s = STEP[it['kind']] if it['op'] == 'run' else 0
        if it['op'] == 'run' and len(it['texts']) == len(it['olds']) and n > 1:
            r = [pos + (o - it['olds'][0]) for o in it['olds']]
        else:
            r = [pos + j * s for j in range(n)]
        rel.append(r); pos = r[-1]; prev_old_last = it['olds'][-1]
    old_mid = (items[0]['olds'][0] + items[-1]['olds'][-1]) / 2
    off = old_mid - (rel[0][0] + rel[-1][-1]) / 2
    for it, r in zip(items, rel):
        if it['op'] == 'run':
            it['news'] = [v + off for v in r]
        else:
            it['dy'] = int(round(r[0] + off - it['olds'][0]))
    return items, True


def plan_regroup(grp):
    """New columns for a REGROUP entry: list of item lists (same item format as plan_cluster)."""
    cols = []
    for blocks in grp['cols']:
        ents = [(bi, e) for bi, b in enumerate(blocks) for e in b]
        refs = [e[1] if e[0] == 'keep' else e[2] for _, e in ents]
        A0 = float(np.mean([axis_of(fitkey(r)) for r in refs]))
        rel = [0.0]
        for (b0, e0), (b1, e1) in zip(ents, ents[1:]):
            k0 = F[str(e0[1])]['kind'] if e0[0] == 'keep' else e0[0]
            k1 = F[str(e1[1])]['kind'] if e1[0] == 'keep' else e1[0]
            r0 = e0[1] if e0[0] == 'keep' else e0[2]
            if r0 in STEP_AFTER and b0 == b1:
                st = STEP_AFTER[r0]
            else:
                st = IN_BLOCK[(k0, k1)] if b0 == b1 else BETWEEN[(k0, k1)]
            rel.append(rel[-1] + st)
        off = COL_MID - (rel[0] + rel[-1]) / 2
        items = []
        for (bi, e), r in zip(ents, rel):
            base = r + off
            if e[0] == 'keep':
                f = F[str(e[1])]
                items.append(dict(op='px', id=e[1], olds=[f['y']], dy=int(round(base - f['y'])),
                                  dx=int(round(A0 - axis_of(str(e[1]))))))
            else:
                items.append(dict(op='run', kind=e[0], texts=[e[1]], olds=[None], news=[base], ax=A0, ids=[e[2]]))
        cols.append(items)
    return cols


def build():
    own = ownership()
    unowned = int(((R0[..., 3] > 0) & (own < 0)).sum())
    cl, iv = clusters(LINES)
    order = [c for c in cl]                       # right to left
    si = next(k for k, c in enumerate(order) if SCARLET in c)
    work = order[:si]                             # clusters to re-letter / re-pack
    plans = []

    def finish(ids, items, reflow, gap_before):
        exts = []
        for it in items:
            if it['op'] == 'px':
                l = LB[it['id']]; d = it.get('dx', 0); exts.append((l['x0'] + d, l['x1'] + d))
            else:
                it['layers'] = []
                for t, b in zip(it['texts'], it['news']):
                    X0, lay, box = text_layer(it['kind'], t, it['ax'], b)
                    it['layers'].append((X0, lay, box)); exts.append((box[2], box[3]))
        n0 = min(e[0] for e in exts); n1 = max(e[1] for e in exts)
        o0 = min(LB[i]['x0'] for i in ids); o1 = max(LB[i]['x1'] for i in ids)
        plans.append(dict(ids=ids, items=items, reflow=reflow, n0=n0, n1=n1, o0=o0, o1=o1, gap_before=gap_before))

    k = 0; prev_o0 = None; old_width = 0
    while k < len(work):
        c = work[k]
        gap_before = (prev_o0 - max(LB[i]['x1'] for i in c) - 1) if prev_o0 is not None else None
        grp = next((g for g in REGROUP if g['old'][0] in c), None)
        if grp:
            olds = work[k:k + len(grp['old'])]
            for j, oid in enumerate(grp['old']):
                assert oid in olds[j], (grp['old'], j)
            allids = [i for c2 in olds for i in c2]
            used = set()
            cols = plan_regroup(grp)
            for it in [it for col in cols for it in col]:
                used.update([it['id']] if it['op'] == 'px' else it['ids'])
            missing = set(allids) - used
            assert not missing, ('regroup leaves old lines unplaced', missing)
            for j, items in enumerate(cols):
                ids = [it['id'] if it['op'] == 'px' else it['ids'][0] for it in items]
                finish(ids, items, True, gap_before if j == 0 else 9)
            old_width += sum(max(LB[i]['x1'] for i in c2) - min(LB[i]['x0'] for i in c2) for c2 in olds)
            prev_o0 = min(LB[i]['x0'] for i in allids); k += len(grp['old'])
        else:
            items, reflow = plan_cluster(c)
            finish(c, items, reflow, gap_before)
            old_width += max(LB[i]['x1'] for i in c) - min(LB[i]['x0'] for i in c)
            prev_o0 = min(LB[i]['x0'] for i in c); k += 1
    oldgap = [p['gap_before'] for p in plans]
    sc0 = min(LB[i]['x0'] for i in order[si]); sc1 = max(LB[i]['x1'] for i in order[si])
    lastgap = prev_o0 - sc1 - 1
    growth = sum(p['n1'] - p['n0'] for p in plans) - old_width
    sect = [k for k in range(1, len(plans)) if oldgap[k] >= 50]
    # anchor: first cluster keeps its right edge
    total_old = plans[0]['o1'] - sc1        # span from Scarlet's right edge to the first cluster's right edge
    widths = [p['n1'] - p['n0'] for p in plans]
    inner = sum(oldgap[k] for k in range(1, len(plans)) if k not in sect)
    room = total_old - sum(w + 1 for w in widths) - lastgap - inner  # what the section gaps get together (+1: inclusive px)
    base_sect = room // len(sect); extra = room - base_sect * len(sect)
    newgap = list(oldgap)
    for j, k in enumerate(sect):
        newgap[k] = base_sect + (1 if j < extra else 0)
    x1 = plans[0]['o1']
    for k, p in enumerate(plans):
        if k > 0:
            x1 = plans[k - 1]['p0'] - 1 - newgap[k]
        p['shift'] = int(x1 - p['n1'])
        p['p1'] = p['n1'] + p['shift']; p['p0'] = p['n0'] + p['shift']
    final_lastgap = plans[-1]['p0'] - sc1 - 1
    # compose
    out = np.zeros_like(R)
    keep_left = R.copy(); keep_left[:, sc1 + 1:] = 0        # Scarlet logo and fan columns: untouched pixels
    # pixels left of sc1 owned by work lines? (none expected)
    out[:, :sc1 + 1] = R[:, :sc1 + 1]
    from style import over
    lab = np.full(R.shape[:2], -1, int); names = []

    def mark(region_y, region_x, alpha, name):
        k = len(names); names.append(name)
        sub = lab[region_y, region_x]
        m = alpha >= 17
        sub[m & (sub < 0)] = k
        sub[m & (sub >= 0) & (sub != k)] = sub[m & (sub >= 0) & (sub != k)]   # keep first owner
        lab[region_y, region_x] = sub
    for p in plans:
        for it in p['items']:
            if it['op'] == 'px':
                mask = own == it['id']
                ys, xs = np.where(mask)
                ny = ys + it['dy']; nx = xs + p['shift'] + it.get('dx', 0)
                ok = (ny >= 0) & (ny < 256) & (nx >= 0) & (nx < W)
                layer = np.zeros_like(R)
                layer[ny[ok], nx[ok]] = R[ys[ok], xs[ok]]
                region = (slice(max(0, ny.min()), ny.max() + 1), slice(max(0, nx.min()), nx.max() + 1))
                out[region] = over(out[region], layer[region])
                mark(region[0], region[1], layer[region][..., 3], 'keep %d' % it['id'])
            else:
                for li, (X0, lay, box) in enumerate(it['layers']):
                    xa = X0 + p['shift']; xb = xa + lay.shape[1]
                    out[:, xa:xb] = over(out[:, xa:xb], lay)
                    mark(slice(0, 256), slice(xa, xb), lay[..., 3], 'new "%s"' % it['texts'][li])
    # proximity check: pixels of different lines touching (8-neighbourhood) in the new roll
    from scipy import ndimage
    touches = {}
    for k in range(len(names)):
        ys, xs = np.where(lab == k)
        if not len(ys):
            continue
        y0, y1, x0, x1 = max(0, ys.min() - 1), ys.max() + 2, max(0, xs.min() - 1), xs.max() + 2
        m = ndimage.binary_dilation(lab[y0:y1, x0:x1] == k, np.ones((3, 3)))
        other = set(np.unique(lab[y0:y1, x0:x1][m])) - {k, -1}
        for o in other:
            if (o, k) not in touches:
                touches[(k, o)] = (names[k], names[o], int(xs.min()))
    res = np.clip(np.round(out), 0, 255).astype(np.uint8)
    res[..., 3] = (np.round(res[..., 3] / 17.0) * 17).astype(np.uint8)
    res[res[..., 3] == 0] = 0
    return res, plans, dict(growth=growth, oldgap=oldgap, newgap=newgap, sect=sect, lastgap=lastgap,
                            final_lastgap=final_lastgap, unowned=unowned, room=room,
                            touches=sorted(touches.values(), key=lambda t: -t[2]))


if __name__ == '__main__':
    res, plans, info = build()
    Image.fromarray(res, 'RGBA').save(os.path.join(WORK, 'roll_new_rgba.png'))
    print('unowned ink pixels:', info['unowned'], ' growth %+.1f px' % info['growth'])
    print('section gaps old', [info['oldgap'][k] for k in info['sect']], 'new', [info['newgap'][k] for k in info['sect']],
          ' last gap to Scarlet old', info['lastgap'], 'new', info['final_lastgap'])
    print('touching line pairs (alpha>=17, 8-neighbourhood):', len(info['touches']))
    for t in info['touches']:
        print('    x %5d  %s  <->  %s' % (t[2], t[0], t[1]))
    info.pop('touches')
    rec = []
    for p in plans:
        r = dict(ids=p['ids'], shift=p['shift'], reflow=p['reflow'], old=[p['o0'], p['o1']], new=[p['p0'], p['p1']], lines=[])
        for it in p['items']:
            if it['op'] == 'px':
                r['lines'].append(dict(op='keep', id=it['id'], dy=it['dy'], dx=it.get('dx', 0)))
            else:
                for t, b, (X0, lay, box) in zip(it['texts'], it['news'], it['layers']):
                    r['lines'].append(dict(op='new', kind=it['kind'], text=t, base=b, ax=it['ax'] + p['shift'],
                                           ink=[box[0], box[1], box[2] + p['shift'], box[3] + p['shift']], replaces=it['ids']))
        rec.append(r)
    json.dump(dict(info={k: v for k, v in info.items()}, clusters=rec), open(os.path.join(WORK, 'roll_plan.json'), 'w'), indent=0, default=float)
    # slice and save changed tiles
    tiles = slice_roll(res); old = slice_roll(R0)
    changed = []
    for m in CHAIN:
        a, b = tiles[m].astype(int), old[m].astype(int)
        same = np.array_equal(a[..., 3], b[..., 3]) and np.array_equal(a[..., :3][a[..., 3] > 0], b[..., :3][b[..., 3] > 0])
        if not same:
            Image.fromarray(tiles[m], 'RGBA').save(os.path.join(OUT, 'png', m + '.png'))
            changed.append(m)
    print(len(changed), 'tiles changed:', ' '.join(c.replace('s_credit_', '').replace('_BM_NOMIP', '') for c in changed))
    json.dump(changed, open(os.path.join(WORK, 'roll_changed.json'), 'w'))
