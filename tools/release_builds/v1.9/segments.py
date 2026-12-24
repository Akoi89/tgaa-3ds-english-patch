# -*- coding: utf-8 -*-
"""For streams shorter than the master: map each 250 ms chunk of OURS to its best
position in the master (waveform xcorr at 16 kHz). Tells truncation (chunks map
1:1, tail missing), pause removal (chunks map, lags jump at silences) and time
compression / speed-up (chunks do not map or map with steadily drifting lag).

    python -B segments.py TREE key-suffix [key-suffix ...]
"""
import os
import sys

import numpy as np

import analyze as A
import qa_common as q


def chunk_map(o, m, sr=A.AR, w=0.25):
    n = int(sr * w)
    rows = []
    for i in range(0, len(o) - n, n):
        x = o[i:i + n]
        if np.sqrt((x ** 2).mean()) < 300:
            rows.append((i / sr, None, 0.0))
            continue
        x = x - x.mean()
        L = 1 << int(np.ceil(np.log2(len(m) + n)))
        cc = np.fft.irfft(np.fft.rfft(m, L) * np.conj(np.fft.rfft(x, L)), L)[:len(m) - n + 1]
        # local energy of m for normalisation
        e = np.sqrt(np.convolve(m ** 2, np.ones(n), 'valid'))
        nc = cc / (e * np.sqrt((x ** 2).sum()) + 1e-9)
        nc[e < 0.1 * np.sqrt((x ** 2).sum())] = 0.0
        k = int(np.argmax(nc))
        rows.append((i / sr, k / sr, float(nc[k])))
    return rows


def summarize(rows, dur_o, dur_m):
    """-> dict: matched share, cuts (lag jumps), seconds removed inside, head/tail missing."""
    good = [r for r in rows if r[1] is not None]
    m = [r for r in good if r[2] >= 0.9]
    out = {'voiced': len(good), 'matched': len(m),
           'med_corr': float(np.median([r[2] for r in good])) if good else 0.0}
    cuts = []
    for a, b in zip(m, m[1:]):
        d = (b[1] - b[0]) - (a[1] - a[0])
        if abs(d) > 0.04:
            cuts.append((round(b[0], 2), round(d, 3)))
    out['cuts'] = cuts
    out['removed_inside_s'] = round(sum(d for _, d in cuts if d > 0), 3)
    out['added_inside_s'] = round(-sum(d for _, d in cuts if d < 0), 3)
    if m:
        out['master_first'] = round(m[0][1], 2)
        out['master_last_end'] = round(m[-1][1] + 0.25, 2)
    return out


def main(tree, sufs):
    root = q.TREES[tree][0]
    s = q.streams(root)
    for suf in sufs:
        key = [k for k in s if k.endswith(suf)][0]
        h, ch = q.decode(s[key])
        o = A.to_ar(np.mean(ch, 0), h['rate'])
        kind, paths = A.find_master(key)
        m = q.ffload(paths[0], A.AR)
        rows = chunk_map(o, m)
        good = [r for r in rows if r[1] is not None]
        offs = [r[1] - r[0] for r in good if r[2] > 0.8]
        print('%s  ours %.2fs master %.2fs  voiced chunks %d  matched(>0.8) %d  median corr %.3f' % (
            suf, len(o) / A.AR, len(m) / A.AR, len(good), len(offs),
            np.median([r[2] for r in good]) if good else 0))
        print('   summary', summarize(rows, len(o) / A.AR, len(m) / A.AR))
        print('   chunk t_ours -> t_master (corr):  ' + '  '.join(
            '%.2f->%s(%.2f)' % (r[0], '%.2f' % r[1] if r[1] is not None else '-', r[2]) for r in rows))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
