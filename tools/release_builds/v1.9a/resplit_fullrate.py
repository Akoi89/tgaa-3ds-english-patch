# -*- coding: utf-8 -*-
"""Re-split the three TGAA1 opdemo01 narration takes whose v1.9/v1.9a halves are cut
mid-word (pages 3, 8, 10: 01000_00030/35, 00080/85, 00100/105) on a real pause in the
actor's delivery, at Capcom's own rate (32728 Hz, the donor rate), no tempo change, no
rate drop, no fades (the cut sits inside silence, so soften() is not needed).

Same pipeline as _merge/rebuild_narration.py (split_narration.build -> donor header
copied up to the +0x34 data offset, 256-byte ADPCM padding, 32-byte zero trailer),
only the split point differs. Writes:
  out/sound/stream/voice/wav/<6 clips>.mca
  out/sound/stream/voice/go_nrt_voice.stqr   (v1.9a's file with the 6 rows re-synced)
  measurements.json                          (pacing/measurements.json with the 3 pairs updated,
                                              input for make_pacing_t2.py)
  resplit_log.txt
"""
import json, os, shutil, struct, sys, re
import numpy as np
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\audio_tools'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import split_narration as SN          # noqa: E402
import mca                            # noqa: E402

SN.I.JP = (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\basegame\rom\sound\stream\voice')
HERE = os.path.dirname(os.path.abspath(__file__))
PACING = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_sdl\pacing')
V19A = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.3-pacing\content0')
VARIANT = os.environ.get('T2_VARIANT', '')     # '' = primary (out/), 'alt_p10' = page 10 split at 3.27 s
OUT = os.path.join(HERE, 'out' + ('_' + VARIANT if VARIANT else ''))
WAV_OUT = os.path.join(OUT, 'sound', 'stream', 'voice', 'wav')
STQR_OUT = os.path.join(OUT, 'sound', 'stream', 'voice', 'go_nrt_voice.stqr')
os.makedirs(WAV_OUT, exist_ok=True)
BS = chr(92)

# Chosen split: a time (s, in the trimmed master) inside the pause to cut on. The quiet run
# is then expanded from there with split_narration's own QUIET_OK rule, so the pause belongs
# to neither half and the timeline re-inserts it (make_pacing: b_start = a_end + pause).
# From scan_quiet.txt / profile.txt (10 ms RMS runs, min rms):
#   00030: 0.99-1.05 s, min 28   "Suddenly, | Sholmes sprang..."   (the comma; the take's only
#          word-boundary pause; the current 2.047 s cut sits inside "action", rms 1548)
#   00080: 0.99-1.19 s, min 4    200 ms pause after "I believe [this]"; the current 1.986 s cut
#          is a 30 ms stop closure inside the phrase (rms 1718)
#   00100: 1.40-1.54 s, min 3    140 ms pause after "It truly was the most"; the current 2.718 s
#          cut is a 40 ms closure inside "speckled band" (rms 1141). Alternative: 3.24-3.31 s
#          (70 ms, min 8) = "'speckled band' | I had ever seen", see ALT below.
TARGET = {'01000_00030_nrt': 1.02, '01000_00080_nrt': 1.09, '01000_00100_nrt': 1.47}
ALT = {'01000_00100_nrt': 3.27}
if VARIANT == 'alt_p10':
    TARGET.update(ALT)
PAIRS = [(f, '01000_%05d_nrt' % (int(f[6:11]) + 5)) for f in TARGET]
MEAS_OUT = os.path.join(HERE, 'measurements%s.json' % ('_' + VARIANT if VARIANT else ''))
LOG_OUT = os.path.join(HERE, 'resplit_log%s.txt' % ('_' + VARIANT if VARIANT else ''))


def quiet_run(pcm, t, rate):
    # find_gap expands per sample (|x| <= 200); a real pause carries breath noise with single
    # samples up to ~600, so expand on the 5 ms mean of |x| <= QUIET_OK instead. The cut then
    # lands where the 5 ms mean is <= 200 on both sides (no click; the 18 ms fade is not needed).
    a = np.abs(pcm).astype(np.float64)
    w5 = int(rate * 0.005)
    sm = np.convolve(a, np.ones(w5) / w5, mode='same')
    c = int(t * rate)
    assert sm[c] <= SN.QUIET_OK, 'target %.3f is not quiet (%d)' % (t, sm[c])
    st = c
    while st > 0 and sm[st - 1] <= SN.QUIET_OK:
        st -= 1
    en = c
    while en < len(a) and sm[en] <= SN.QUIET_OK:
        en += 1
    w = int(rate * 0.10)
    lvl = float(np.abs(pcm[max(0, c - w // 2):c + w // 2]).astype(np.float64).mean())
    return st, en, lvl


def corr(a, b):
    n = min(len(a), len(b))
    a = np.asarray(a[:n], np.float64); b = np.asarray(b[:n], np.float64)
    a -= a.mean(); b -= b.mean()
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def stqr_names(blob):
    pat = ('sound' + BS + 'stream' + BS + 'voice' + BS + 'wav' + BS).encode()
    return [m.group(0).decode().split(BS)[-1]
            for m in re.finditer(re.escape(pat) + rb'[ -~]+', blob)]


log = []
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); log.append(s)


meas = json.load(open(os.path.join(PACING, 'measurements.json')))
by_first = {p['first']: p for p in meas['pairs']}
updates = {}
for first, second in PAIRS:
    ha = mca.parse(os.path.join(SN.I.JP, 'wav', first + '.mca'))
    hb = mca.parse(os.path.join(SN.I.JP, 'wav', second + '.mca'))
    rate = ha['rate']; assert rate == hb['rate'] == 32728
    pcm = SN.I.trim_edges(SN.I.decode(os.path.join(SN.I.PC, first + '_eng.sngw'), rate))
    total = len(pcm) / rate
    old = by_first[first]
    assert abs(old['eng_total'] - total) < 0.002, (old['eng_total'], total)
    st, en, lvl = quiet_run(pcm, TARGET[first], rate)
    s1 = SN.I.trim_edges(pcm[:st]); s2 = SN.I.trim_edges(pcm[en:])
    # lvl is the 100 ms mean around the cut (find_gap's measure; it straddles speech for a short
    # pause, so it is reported, not asserted). The cut itself lands on samples <= QUIET_OK on
    # both sides (quiet_run guarantees it), so no click and no fade: soften() is not applied.
    assert (en - st) >= int(rate * 0.03), 'quiet run under 30 ms at %.3f' % TARGET[first]
    a_end = len(s1) / rate; b_start = (len(pcm) - len(s2)) / rate
    P('%s: total %.3f  old split %.3f (rms %.0f)  new quiet run %.3f-%.3f (%d ms, rms %.0f)  '
      'a %.3f s  pause %.3f s  b %.3f s' % (first[6:11], total, old['a_end'], old['split_rms'],
      st / rate, en / rate, (en - st) * 1000 // rate, lvl, a_end, b_start - a_end, len(s2) / rate))
    for nm, seg, span in ((first, s1, pcm[:st]), (second, s2, pcm[en:])):
        blob, n, donor_len = SN.build(nm, seg, rate)
        h = mca.parse_bytes(blob)
        assert h['data_off'] == 0x80 and h['rate'] == rate and h['samples'] == len(seg)
        dec = mca.decode(h)
        c = corr(dec, seg)
        assert c > 0.99, (nm, c)
        c_span = corr(dec, SN.I.trim_edges(span))
        open(os.path.join(WAV_OUT, nm + '.mca'), 'wb').write(blob)
        updates[nm] = (len(blob), n, rate)
        P('   %s  %6d samples  %.3f s  file %6d B (donor %6d, %+d%%)  data@0x%02x  corr %.4f' % (
            nm, n, n / rate, len(blob), donor_len, round(100.0 * (len(blob) - donor_len) / donor_len),
            h['data_off'], c_span))
    by_first[first].update(dict(eng_a=a_end, eng_b=len(s2) / rate, a_end=a_end, b_start=b_start,
                                master_pause=b_start - a_end, split_quiet_start=st / rate,
                                split_quiet_end=en / rate, split_rms=lvl))
json.dump(meas, open(MEAS_OUT, 'w'), indent=1)

# ---- .stqr: v1.9a's file, the 6 rows re-synced; size = whole file length ----------------
src = os.path.join(V19A, 'sound', 'stream', 'voice', 'go_nrt_voice.stqr')
b = bytearray(open(src, 'rb').read())
names = stqr_names(bytes(b))
hit = 0
for i, nm in enumerate(names):
    if nm in updates:
        o = 0x1C + i * 36
        size, samples, ch, r = struct.unpack_from('<4I', b, o)
        s, n, rr = updates[nm]
        struct.pack_into('<II', b, o, s, n); struct.pack_into('<I', b, o + 12, rr)
        P('   stqr %-16s row %2d: size %6d->%6d samples %6d->%6d rate %d ch %d' % (nm, i, size, s, samples, n, rr, ch))
        hit += 1
assert hit == 6, hit
open(STQR_OUT, 'wb').write(bytes(b))
# row check against the files on disk
b2 = open(STQR_OUT, 'rb').read()
for i, nm in enumerate(names):
    if nm in updates:
        o = 0x1C + i * 36
        size, samples, ch, r = struct.unpack_from('<4I', b2, o)
        assert size == os.path.getsize(os.path.join(WAV_OUT, nm + '.mca')) == updates[nm][0]
        assert samples == updates[nm][1] and r == 32728
P('stqr row check: PASS (6 rows, size == file length)')
# untouched rows byte-identical
orig = open(src, 'rb').read()
diff = [i for i in range(len(orig)) if orig[i] != b2[i]]
rows_touched = sorted(set((i - 0x1C) // 36 for i in diff))
P('stqr bytes changed: %d, all inside rows %s' % (len(diff), rows_touched))
assert len(orig) == len(b2) and len(rows_touched) == 6
open(LOG_OUT, 'w', encoding='utf-8').write('\n'.join(log) + '\n')
