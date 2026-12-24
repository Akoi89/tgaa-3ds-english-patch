# -*- coding: utf-8 -*-
"""Stage 2: speed / pitch / band / clipping checks for every non-Capcom stream
listed by inventory.py. Read-only on project trees; checkpoints per stream to
_quality/results_<tree>.tsv (rerun resumes).

    python -B analyze.py TREE [TREE ...]
"""
import csv
import glob
import hashlib
import os
import re
import sys
import time

import numpy as np
from scipy.signal import welch, resample_poly

import qa_common as q

OUT = os.path.dirname(os.path.abspath(__file__))
AR = 16000      # analysis rate
BS = chr(92)

RCOLS = ['tree', 'key', 'where', 'ch', 'rate', 'jp_ch', 'jp_rate', 'stqr_rate', 'flag_rate_lt_jp',
         'flag_mono_vs_stereo', 'flag_stqr', 'master', 'master_kind', 'master_rate', 'master_ch',
         'dur_ours', 'dur_master', 'speech_ours', 'speech_master', 'speech_ratio',
         's_env', 'cenv_best', 'cenv_at1', 's_wave', 'cwave_best', 'cwave_at1', 'f0_ours', 'f0_master', 'f0_ratio',
         'spec_ratio', 'hf8k_ours_db', 'hf8k_master_db', 'hf_delta_db', 'bw_ours_hz', 'bw_master_hz',
         'clip_ours_pct', 'clip_master_pct', 'side_mid_ours_db', 'side_mid_master_db',
         'jp_s_env', 'jp_cenv_best', 'jp_cwave_at1', 'verdict']


# ------------------------------------------------------------- master lookup
_pcidx = None


def pc_index():
    global _pcidx
    if _pcidx is None:
        _pcidx = {}
        for dp, _, fs in os.walk(os.path.join(q.PC, 'sound')):
            for f in fs:
                b, ext = os.path.splitext(f)
                if ext.lower() in ('.sngw', '.xsew'):
                    _pcidx.setdefault(b, []).append(os.path.join(dp, f))
    return _pcidx


_gmap = None


def gallery():
    global _gmap
    if _gmap is None:
        sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\public_repo\tools\audio_tools'))
        os.environ['TGAAC_STEAM'] = q.PC
        import importlib
        import gallery_map
        importlib.reload(gallery_map)
        gallery_map.SPECIAL = q.SPECIAL
        m = gallery_map.build()
        # bgm-table voice rows (bgm_voices.bgm_map), done inline to avoid its imports
        def names(p):
            d = open(p, 'rb').read()
            return [x.decode().split(BS)[-1] for x in re.findall(rb'[ -~]{6,}', d) if b'wav' + BS.encode() in x]
        jp = names(os.path.join(q.SPECIAL, 'special_bgm_jpn.stqr'))
        en = names(os.path.join(q.SPECIAL, 'special_bgm_eng.stqr'))
        if len(jp) == len(en):
            for a, b in zip(jp, en):
                if a != b:
                    m.setdefault(a, b)
        _gmap = m
    return _gmap


def find_master(key):
    """-> (kind, [paths]) or (None, [])."""
    idx = pc_index()
    member = key.split('::')[-1]
    parts = member.split('/')
    base = parts[-1]
    if base.endswith('.mca'):
        base = base[:-4]
    base = re.sub(r'\.[0-9A-F]{8}$', '', base)
    if '/anime/' in key:
        stems = [os.path.join(q.PC, 'sound', 'stream', 'anime', 'wav', base + s + '.sngw')
                 for s in ('_MUSIC', '_SE', '_VOICE_eng')]
        if all(os.path.exists(p) for p in stems):
            return 'anime_stem_mix', stems
    if '/stream/voice/' in key:
        p = os.path.join(q.PC, 'sound', 'stream', 'voice', 'wav', base + '_eng.sngw')
        if os.path.exists(p):
            return 'voice_eng', [p]
    if '/stream/se/' in key:
        p = os.path.join(q.PC, 'sound', 'stream', 'se', 'wav', base + '_eng.sngw')
        if os.path.exists(p):
            return 'stream_se_eng', [p]
    folder = next((x for x in parts if x.startswith('go_se_') or x.startswith('bb_se_')), None)
    b2 = base[:-4] if base.endswith('_jpn') else base
    if folder:
        p = os.path.join(q.PC, 'sound', 'se', folder, 'wav', b2 + '_eng.xsew')
        if os.path.exists(p):
            return 'se_bank_eng', [p]
    g = gallery().get(base)
    if g:
        p = os.path.join(q.SPECIAL, 'wav', g + '.sngw')
        if os.path.exists(p):
            return 'gallery_map', [p]
    for cand in (b2 + '_eng', base + '_eng'):
        if cand in idx:
            return 'by_name', idx[cand][:1]
    return None, []


# ------------------------------------------------------------- signal tools
def to_ar(x, rate):
    if rate == AR:
        return x
    from math import gcd
    g = gcd(int(rate), AR)
    return resample_poly(x, AR // g, int(rate) // g)


def envelope(x, hop=160):
    n = len(x) // hop
    if n < 2:
        return np.zeros(2)
    e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1))
    return e


def ncc_max(a, b):
    """max normalised cross-correlation over all lags (energies of full signals)."""
    a = a - a.mean(); b = b - b.mean()
    d = np.sqrt((a ** 2).sum() * (b ** 2).sum())
    if d == 0 or len(a) < 4 or len(b) < 4:
        return 0.0
    L = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    cc = np.fft.irfft(np.fft.rfft(a, L) * np.conj(np.fft.rfft(b, L)), L)
    return float(cc.max() / d)


def stretch(x, s):
    """time-stretch by resampling: output length len(x)*s (pitch moves too)."""
    n = max(4, int(round(len(x) * s)))
    t = np.linspace(0, len(x) - 1, n)
    return np.interp(t, np.arange(len(x)), x)


def speed_search(ours, ref):
    """ours, ref at AR. Returns s_env, cenv_best, cenv_at1, s_wave, cwave_best, cwave_at1.
    s = how much faster ours runs than ref (ours(t) = ref(s t))."""
    eo, er = envelope(ours), envelope(ref)
    grid = np.exp(np.linspace(np.log(0.5), np.log(2.0), 279))
    best = (0.0, 1.0)
    cenv1 = ncc_max(eo, er)
    for s in grid:
        c = ncc_max(stretch(eo, s), er)
        if c > best[0]:
            best = (c, s)
    cenv, s_env = best
    # waveform: s=1 and a fine search around s_env (and around 1)
    cw1 = ncc_max(ours, ref)
    cands = set(np.round(s_env * (1 + np.arange(-0.03, 0.0301, 0.001)), 5))
    cands |= set(np.round(1 + np.arange(-0.02, 0.0201, 0.002), 5))
    bw = (cw1, 1.0)
    lim = AR * 90
    o2, r2 = ours[:lim], ref[:int(lim * 1.2)]
    for s in sorted(cands):
        c = ncc_max(stretch(o2, s), r2)
        if c > bw[0]:
            bw = (c, s)
    return s_env, cenv, cenv1, bw[1], bw[0], cw1


def f0_median(x):
    """median F0 (Hz) over loud frames, simple normalised autocorrelation, x at AR."""
    fr, hop = 640, 320
    out = []
    if len(x) < fr:
        return 0.0
    thr = np.sqrt((x ** 2).mean()) * 0.8
    lo, hi = int(AR / 500), int(AR / 60)
    for i in range(0, len(x) - fr, hop):
        w = x[i:i + fr]
        if np.sqrt((w ** 2).mean()) < thr:
            continue
        w = w - w.mean()
        ac = np.correlate(w, w, 'full')[fr - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.5:
            out.append(AR / k)
    return float(np.median(out)) if len(out) >= 3 else 0.0


def spec_ratio(ours, ref):
    """scale p that best maps ref's long-term log spectrum onto ours' (100-3500 Hz)."""
    f, po = welch(ours, AR, nperseg=1024)
    _, pr = welch(ref, AR, nperseg=1024)
    lo_, lr = np.log(po + 1e-9), np.log(pr + 1e-9)
    band = (f >= 100) & (f <= 3500)
    best = (-2, 1.0)
    for p in np.exp(np.linspace(np.log(0.6), np.log(1.67), 205)):
        m = np.interp(f[band] / p, f, lr)
        c = np.corrcoef(lo_[band], m)[0, 1]
        if c > best[0]:
            best = (c, p)
    return best[1]


def hf_bw(x, rate, top):
    """(energy share 8k..top in dB, -50 dB bandwidth up to top) at native rate."""
    if rate < 16000 or len(x) < 2048:
        return None, None
    f, p = welch(x, rate, nperseg=2048)
    sel = f <= top
    tot = p[sel].sum()
    hf = p[(f >= 8000) & sel].sum()
    hfdb = 10 * np.log10(hf / tot) if tot > 0 and hf > 0 else -120.0
    ps = np.convolve(p, np.ones(5) / 5, 'same')
    pk = ps[sel].max()
    ok = np.nonzero((ps >= pk * 1e-5) & sel)[0]
    bw = float(f[ok[-1]]) if len(ok) else 0.0
    return hfdb, bw


def speech_len(x, rate):
    e = envelope(x, max(1, int(rate / 100)))
    if not len(e) or e.max() <= 0:
        return 0.0
    nz = np.nonzero(e > e.max() * 10 ** (-35 / 20))[0]
    return (nz[-1] - nz[0] + 1) / 100.0 if len(nz) else 0.0


def side_mid(ch):
    if len(ch) != 2:
        return None
    L, R = ch
    m, s = (L + R) / 2, (L - R) / 2
    em, es = (m ** 2).sum(), (s ** 2).sum()
    return 10 * np.log10(es / em) if em > 0 and es > 0 else -120.0


def verdict(r):
    out = []
    try:
        sw, cwb, cw1 = float(r['s_wave']), float(r['cwave_best']), float(r['cwave_at1'])
        se, ceb, ce1 = float(r['s_env']), float(r['cenv_best']), float(r['cenv_at1'])
    except (ValueError, KeyError):
        return 'NO_MASTER' if not r.get('master') else 'ERROR'
    f0r = float(r['f0_ratio']) if r.get('f0_ratio') else 0.0
    sr = float(r['spec_ratio']) if r.get('spec_ratio') else 0.0
    if cw1 >= 0.8 and abs(sw - 1) <= 0.005:
        out.append('MATCHES_MASTER_SPEED')
    elif cwb >= 0.5 and not (0.98 <= sw <= 1.02) and cwb > cw1 + 0.1:
        out.append('RATE_MISMATCH_x%.3f' % sw)
    elif not (0.98 <= se <= 1.02) and ceb > ce1 + 0.05 and (f0r == 0 or 0.97 <= f0r <= 1.03):
        out.append('TIME_COMPRESSED_x%.3f' % se)
    elif not (0.98 <= se <= 1.02) and ceb > ce1 + 0.05:
        out.append('SPEED_SUSPECT_env_x%.3f' % se)
    elif cwb < 0.5 and ceb < 0.6:
        out.append('NO_MATCH_TO_MASTER')
    else:
        out.append('SPEED_OK_env_x%.3f_wave%.2f' % (se, cwb))
    try:
        if float(r['speech_ratio']) < 0.98:
            out.append('SHORTER_%.1f%%' % (100 * (1 - float(r['speech_ratio']))))
    except (ValueError, KeyError):
        pass
    try:
        if float(r['hf_delta_db']) < -6:
            out.append('LOWPASS_%sdB' % r['hf_delta_db'])
    except (ValueError, KeyError):
        pass
    try:
        if float(r['clip_ours_pct']) > max(0.05, 3 * float(r['clip_master_pct'] or 0)):
            out.append('CLIPPING')
    except (ValueError, KeyError):
        pass
    return ';'.join(out)


# ------------------------------------------------------------- main
def run(tree):
    root, refs, is_base = q.TREES[tree]
    inv = list(csv.DictReader(open(os.path.join(OUT, 'inventory_%s.tsv' % tree), encoding='utf-8'), delimiter='\t'))
    rp = os.path.join(OUT, 'results_%s.tsv' % tree)
    done = set()
    if os.path.exists(rp):
        for r in csv.DictReader(open(rp, encoding='utf-8'), delimiter='\t'):
            done.add(r['key'])
    else:
        with open(rp, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\t'.join(RCOLS) + '\n')
    ours_all = q.streams(root)
    cap = {}
    for r in refs:
        for k, b in q.streams(r).items():
            cap.setdefault(k, b)
    cache = {}
    t0 = time.time()
    todo = [x for x in inv if x['key'] not in done]
    print('%s: %d to do (%d already done)' % (tree, len(todo), len(done)), flush=True)
    for i, row in enumerate(todo):
        key = row['key']
        d = ours_all[key]
        jb = cap.get(row['jp_key']) if row.get('jp_key') else None
        hsh = hashlib.sha256(d).hexdigest()
        r = {c: row.get(c, '') for c in RCOLS}
        r['flag_stqr'] = ' '.join(x for x in (row['flag_stqr_rate'], row['flag_stqr_samples'], row['flag_stqr_size']) if x)
        if hsh in cache:
            src = cache[hsh]
            for c in RCOLS[11:]:
                r[c] = src.get(c, '')
            r['verdict'] = src['verdict'] + ';dup_of_' + src['key'].split('/')[-1][:40]
        else:
            try:
                h, chans = q.decode(d)
                rate = h['rate']
                mono = np.mean(chans, axis=0)
                o16 = to_ar(mono, rate)
                r['dur_ours'] = '%.4f' % (h['samples'] / rate)
                r['speech_ours'] = '%.3f' % speech_len(mono, rate)
                r['clip_ours_pct'] = '%.4f' % (100 * np.mean(np.abs(np.concatenate(chans)) >= 32767))
                sm = side_mid(chans)
                r['side_mid_ours_db'] = '' if sm is None else '%.1f' % sm
                kind, paths = find_master(key)
                r['master_kind'] = kind or ''
                r['master'] = ';'.join(os.path.relpath(p, q.PC) for p in paths)
                if paths:
                    if kind == 'anime_stem_mix':
                        filt = 'amix=inputs=3:duration=longest:normalize=0'
                        mst = q.ffload(None, None, mono=False, filt=filt, inputs=paths)
                        mrate, mch = q.ffprobe_rate(paths[0])
                        mm = mst.mean(1)
                        r['side_mid_master_db'] = '%.1f' % side_mid([mst[:, 0], mst[:, 1]])
                    else:
                        mrate, mch = q.ffprobe_rate(paths[0])
                        if mch and 'stereo' in mch and h['ch'] == 2:
                            mst = q.ffload(paths[0], None, mono=False)
                            mm = mst.mean(1)
                            r['side_mid_master_db'] = '%.1f' % side_mid([mst[:, 0], mst[:, 1]])
                        else:
                            mm = q.ffload(paths[0], None, mono=True)
                    r['master_rate'], r['master_ch'] = mrate, mch
                    m16 = to_ar(mm, mrate)
                    r['dur_master'] = '%.4f' % (len(mm) / mrate)
                    r['speech_master'] = '%.3f' % speech_len(mm, mrate)
                    if float(r['speech_master']) > 0:
                        r['speech_ratio'] = '%.4f' % (float(r['speech_ours']) / float(r['speech_master']))
                    se, ceb, ce1, sw, cwb, cw1 = speed_search(o16, m16)
                    r.update({'s_env': '%.4f' % se, 'cenv_best': '%.3f' % ceb, 'cenv_at1': '%.3f' % ce1,
                              's_wave': '%.4f' % sw, 'cwave_best': '%.3f' % cwb, 'cwave_at1': '%.3f' % cw1})
                    fo, fm = f0_median(o16), f0_median(m16)
                    r['f0_ours'], r['f0_master'] = '%.1f' % fo, '%.1f' % fm
                    r['f0_ratio'] = '%.4f' % (fo / fm) if fo and fm else ''
                    r['spec_ratio'] = '%.3f' % spec_ratio(o16, m16)
                    top = min(rate / 2, 16000)
                    ho, bo = hf_bw(mono, rate, top)
                    hm, bm = hf_bw(mm, mrate, top)
                    # master bandwidth measured at most to 16 kHz, independent of ours' Nyquist
                    _, bm_full = hf_bw(mm, mrate, 16000)
                    if ho is not None and hm is not None:
                        r['hf8k_ours_db'], r['hf8k_master_db'] = '%.1f' % ho, '%.1f' % hm
                        r['hf_delta_db'] = '%.1f' % (ho - hm)
                    elif ho is None:
                        r['hf8k_ours_db'] = 'n/a(rate<16k)'
                    r['bw_ours_hz'] = '%.0f' % bo if bo else ''
                    r['bw_master_hz'] = '%.0f' % bm_full if bm_full else ''
                    r['clip_master_pct'] = '%.4f' % (100 * np.mean(np.abs(mm) >= 32767 * 0.999))
                if jb is not None:
                    jh, jch = q.decode(jb)
                    j16 = to_ar(np.mean(jch, axis=0), jh['rate'])
                    se, ceb, ce1, sw, cwb, cw1 = speed_search(o16, j16)
                    r['jp_s_env'], r['jp_cenv_best'], r['jp_cwave_at1'] = '%.4f' % se, '%.3f' % ceb, '%.3f' % cw1
                r['verdict'] = verdict(r)
            except Exception as e:  # keep going, record it
                r['verdict'] = 'ERROR ' + repr(e)[:120]
            r['key'] = key
            cache[hsh] = dict(r)
        r['key'] = key
        with open(rp, 'a', encoding='utf-8', newline='\n') as f:
            f.write('\t'.join(str(r.get(c, '')).replace('\t', ' ') for c in RCOLS) + '\n')
        if (i + 1) % 10 == 0:
            print('  %d/%d  %.0fs' % (i + 1, len(todo), time.time() - t0), flush=True)
    print('%s done in %.0fs -> %s' % (tree, time.time() - t0, rp), flush=True)


if __name__ == '__main__':
    for t in sys.argv[1:]:
        run(t)
