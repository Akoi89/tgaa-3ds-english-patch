# system python: fit generated card front into the item0_04_00_0 right half; G1 as is, G1b with the Japanese tiny print line.
import os
import sys, numpy as np, cv2
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T1\_work'))
import fixlib
from PIL import Image
CARD = (os.environ['TGAA_WORK'] + r'\pics\redraw\card')
J = np.load(CARD + r'\J.npy')[..., :3]; O = np.load(CARD + r'\O.npy')[..., :3]


def bars(half, tag):
    """Thin horizontal strokes of the name. The art is turned 90 deg (text reads bottom to top), so rotate it back
    (np.rot90 k=-1) so text is upright. In that frame a horizontal stroke is crossed by a VERTICAL run of ink in one
    pixel column: thickness = sum of ink coverage (0..1, paper to darkest ink) over that contiguous run, per column.
    Name rows (picture x 165..218) are located from ink; letters are split on empty columns."""
    L = half.astype(float).mean(2)
    paper = np.median(L[130:230, 110:160])
    T = np.rot90(L, -1)
    inkref = np.percentile(T[165:218], 0.5)
    cov = np.clip((paper - T) / (paper - inkref), 0, 1)
    rows = cov[165:218]
    colink = (rows > 0.4).sum(0)
    nz = np.nonzero(colink)[0]
    segs = []; a = nz[0]; prev = nz[0]
    for x in nz[1:]:
        if x - prev > 1: segs.append((a, prev)); a = x
        prev = x
    segs.append((a, prev))
    gaps = [segs[i + 1][0] - segs[i][1] for i in range(len(segs) - 1)]

    def thick(x):
        col = rows[:, x]; best = 0.0; run = 0.0
        for v in col:
            if v > 0.08: run += v
            else:
                best = max(best, run); run = 0.0
        return max(best, run)
    wg = [i for i, g in enumerate(gaps) if g >= 6]
    h = segs[wg[-1] + 1]                      # first letter of 'Hosonaga'
    t = (127, 141)                            # 't' of 'Satoru': located once on the downscale (stem columns 130..133)
    out = {}
    # H: stems = columns with tall runs; bar columns lie between them
    cols = np.arange(h[0], h[1] + 1); tall = cols[colink[cols] >= 22]
    s1 = tall[tall < (h[0] + h[1]) / 2].max(); s2 = tall[tall > (h[0] + h[1]) / 2].min()
    bc = [thick(x) for x in range(s1 + 4, s2 - 3)]
    out['H bar'] = (min(bc), float(np.median(bc)), len(bc))
    stem = 130
    tc = [thick(x) for x in (127, 128)] + [thick(x) for x in range(134, 138)]
    print('  [%s] t crossbar columns 127,128 (left arm) and 134..137 (right arm):' % tag, [round(thick(x), 2) for x in (127, 128, 134, 135, 136, 137)])
    out['t bar (Satoru)'] = (min(tc), float(np.median(tc)), len(tc))
    print('  [%s] paper %.0f ink %.0f; H segment x %s stems %d,%d; t segment x %s stem %d' % (tag, paper, inkref, h, s1, s2, t, stem))
    for k, v in out.items(): print('  [%s] %s thickness px: min %.2f median %.2f over %d columns' % (tag, k, v[0], v[1], v[2]))
    return out


if __name__ == '__main__':
    G = np.array(Image.open('g256_raw.png')).astype(np.uint8)
    # 1. paper comparison, same empty-paper idea: quiet generated patch vs the empty paper of JP and shipped (lower right of their half)
    pg = G[130:230, 110:160].reshape(-1, 3).mean(0); pj = J[300:340, 430:480].reshape(-1, 3).mean(0); po = O[300:340, 430:480].reshape(-1, 3).mean(0)
    print('paper mean RGB: generated-art %s | shipped %s | JP %s' % (pg.round(1), po.round(1), pj.round(1)))
    print('generated-art - shipped', (pg - po).round(1), ' generated-art - JP', (pg - pj).round(1))
    if np.abs(pg - po).max() > 8:
        gain = po / pg; G = np.clip(np.rint(G * gain), 0, 255).astype(np.uint8); print('gain applied', gain.round(3))
    else:
        print('no tonal edit applied (within 8 of shipped)')
    print('measure after downscale:'); m0 = bars(G, 'downscale')
    Image.fromarray(G).save('g256_used.png')
    # G1
    full = O.copy(); full[:, 256:] = G; np.save('G1.npy', full); Image.fromarray(full).save('cardG1_512.png')
    # G1b: tiny line from the Japanese texture
    E = np.load('g_erased.npy').astype(np.float32); mk = np.load('g_mask.npy') > 0
    G0 = np.array(Image.open('g256_raw.png'))
    L0 = G0.astype(float).mean(2); pap0 = cv2.medianBlur(G0, 31).astype(float).mean(2)
    dg = (pap0 - L0)[mk]
    # Japanese patch (same shift as the bbox centre): JP print dark bbox x 306..316,y 229..422 ; generated print bbox x 22..32, y 314..505
    jy0, jy1, jx0, jx1 = 225, 427, 296, 326
    pj_ = J[jy0:jy1, jx0:jx1].astype(np.float32)
    pap = cv2.medianBlur(J, 21)[jy0:jy1, jx0:jx1].astype(np.float32)
    r = np.clip(pj_ / np.maximum(pap, 1), 0, 1.05)
    r = np.where(r.mean(2, keepdims=True) > 0.965, 1.0, r)
    r = np.repeat(r.mean(2, keepdims=True), 3, axis=2)      # luminance ratio only: no colour fringing from the Japanese texture
    dj = (1 - r.mean(2))
    # darkness match: scale (1-r) so the 95th percentile of paper drop equals the generated art's 95th percentile (relative to paper)
    gd = np.percentile(dg[dg > 12], 95) / np.median(pap0[mk]); jd = np.percentile(dj[dj > 0.05], 95)
    k = gd / jd; print('tiny line darkness (p95 relative drop): generated-art %.3f  Japanese %.3f  scale k %.2f' % (gd, jd, k))
    r2 = np.clip(1 - (1 - r) * k, 0, 1.05)
    dy = 84; dx = 12 - jx0 + 256 - 256   # dest half x = jx0 - 256 - 28
    dx = (jx0 - 256) - 28
    base = E.copy(); y0 = jy0 + dy; x0 = jx0 - 256 - 28
    assert y0 + (jy1 - jy0) <= 512 and x0 >= 0
    base[y0:y0 + jy1 - jy0, x0:x0 + jx1 - jx0] = base[y0:y0 + jy1 - jy0, x0:x0 + jx1 - jx0] * r2
    G1b = np.clip(np.rint(base), 0, 255).astype(np.uint8)
    fullb = O.copy(); fullb[:, 256:] = G1b; np.save('G1b.npy', fullb); Image.fromarray(fullb).save('cardG1b_512.png')
    print('G1b: Japanese print pasted at half x %d..%d y %d..%d (generated-art line was x 22..32 y 314..505)' % (x0, x0 + 30, y0, y0 + jy1 - jy0))
    print('left halves equal ours: G1', bool((full[:, :256] == O[:, :256]).all()), ' G1b', bool((fullb[:, :256] == O[:, :256]).all()))
