"""Option D (2026-09-24): replaces option C, which shipped in v1.9b and pushed the bottom
strokes of e and t one row BELOW the baseline (a hanging tail, "e" reads as a Polish e-ogonek)
and filled the top of e's eye. Both showed on the DLC plates and the voice list.

Rule: a one-row horizontal run (>= MINRUN px, >= 2 'thin' px with no ink directly above or
below) is doubled INWARD, toward the glyph's own ink centroid, never outside the glyph's
original ink rows, and never into a pixel that sits inside a closed counter that would be left
<= 1 row tall. The GFD is untouched; only the atlas changes.

    python s17_inward.py [glyphs]      default glyphs: all printable ASCII on page 0
Writes fix/D_inward/{atlas_ascii.txt, font00_page0_after.png, font00_jpn_00_AM_NOMIP.tex}
and sheet_D_*.png. Builds no arc.
"""
import os, sys
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
from fontlib import *

THR = 0x60
MINRUN = 3
HERE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph')
OUT = os.path.join(HERE, 'fix', 'D_inward'); os.makedirs(OUT, exist_ok=True)


def thicken_inward(g):
    out = g.copy()
    h, w = g.shape
    ink = g >= THR
    rows = np.where(ink.any(1))[0]
    if not len(rows):
        return out, 0
    top, bot = rows[0], rows[-1]
    cy = (np.arange(h)[:, None] * ink).sum() / ink.sum()
    runs = 0
    for r in range(h):
        run = []
        for c in list(range(w)) + [None]:
            if c is not None and ink[r, c] and (not run or c == run[-1] + 1):
                run.append(c); continue
            if len(run) >= MINRUN:
                thin = [cc for cc in run if (r == 0 or not ink[r - 1, cc]) and (r == h - 1 or not ink[r + 1, cc])]
                if len(thin) >= 2:
                    d = 1 if cy > r else -1
                    t = r + d
                    if not (top <= t <= bot):
                        d = -d; t = r + d
                    if top <= t <= bot:
                        done = 0
                        for cc in thin:
                            # counter guard: a gap enclosed left and right on the target row,
                            # with the empty column beyond it only one row deep, is an eye
                            left = ink[t, :cc].any(); right = ink[t, cc + 1:].any()
                            depth = 0; k = t
                            while 0 <= k < h and not ink[k, cc]:
                                depth += 1; k += d
                            closed = left and right and 0 <= k < h
                            if closed and depth <= 2:
                                continue
                            out[t, cc] = max(out[t, cc], g[r, cc]); done += 1
                        runs += 1 if done else 0
            run = [c] if (c is not None and ink[r, c]) else []
    return out, runs


def ascii(c):
    return '\n'.join(''.join('#' if v >= THR else ('+' if v > 0x20 else '.') for v in row) for row in c)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    gfd, pages = load_font('T1base_resplit', 'font00')      # pre-v1.9b atlas (3.3.3 resplit)
    atlas = np.asarray(pages[0]).copy()
    before = atlas.copy()
    log = []
    for cp, g in sorted(gfd['glyphs'].items()):
        if not (0x21 <= cp < 0x7F) or g['page'] != 0:
            continue
        if only and chr(cp) not in only:
            continue
        y0, x0 = g['y'], g['x']
        c = atlas[y0:y0 + g['h'], x0:x0 + g['w']]
        n, runs = thicken_inward(c)
        if runs:
            # nothing may land outside the glyph's original ink rows
            orow = np.where((c >= THR).any(1))[0]; nrow = np.where((n >= THR).any(1))[0]
            assert nrow[0] >= orow[0] and nrow[-1] <= orow[-1], chr(cp)
            atlas[y0:y0 + g['h'], x0:x0 + g['w']] = n
            log.append('%s  (%d runs)\n%s\n  ->\n%s\n' % (chr(cp), runs, ascii(c), ascii(n)))
    open(os.path.join(OUT, 'atlas_ascii.txt'), 'w').write('\n'.join(log))
    Image.fromarray(atlas, 'L').save(os.path.join(OUT, 'font00_page0_after.png'))
    print('changed glyphs:', len(log), ''.join(l[0] for l in log))


if __name__ == '__main__':
    main()
