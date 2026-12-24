# -*- coding: utf-8 -*-
"""Audio quality fixes that do not change any clip's duration.

    python -B quality_fixes.py --fix2   (TGAA2-base-1.0.17-quality: 14 Dance reactions)
    python -B quality_fixes.py --fix3a  (TGAA2-base-1.0.17-quality: 36 full-rate voices)
    python -B quality_fixes.py --fix3b  (TGAA1-base-3.3.2-quality: 13 narration halves)
    python -B quality_fixes.py --all

Reads: <TGAA_WORK>/model_tests\\_quality\\quality_audit_all.tsv for the target lists.
Writes into the -quality trees only (copies of the reviewed -voices trees, made
before this script ran). See BUILD_SCRIPT_EDITS_20260923.md for the two build
scripts pointed at these trees afterwards.

FIX 2 and FIX 3 both use a SELF-DONOR: the tree's own current .mca supplies the
header constants (data_off, gain, ps) that a Japanese donor would otherwise
give, because those fields are copied through unchanged by every earlier
import pass (import_21.build / import_t2_voices.rebuild both re-write h['gain']
and h['ps'] back from the same parsed donor, a no-op) -- so the current
English file is exactly as good a source for them as the missing Japanese
romfs tree (tut/t1jap, tut/dgs2base -- not present on this disk).

FIX 3 also does NOT cap the new data to the old file's length: the old "never exceed the donor's byte length"
assumption is disproven for standalone stream .mca files (a line 61% larger
than its old slot plays in full when written at +0x34); only the fixed-size
SE-bank family (.sbkr) has a real hard limit. So here the file is simply sized
to the new data (pad64, then the standard pad32 trailer), like import_21.build
and split_narration.build already do for their own families.
"""
import argparse
import os
import re
import struct
import subprocess
import sys

import numpy as np

AUDIO = (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\audio_tools')
sys.path.insert(0, AUDIO)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import dsp   # noqa: E402
import mca   # noqa: E402

DLC_AI_VOICE = (os.environ['TGAA_ROOT'] + r'\dlc_ai_voice')
sys.path.insert(0, DLC_AI_VOICE)
import import_21  # noqa: E402

FFMPEG = (os.environ['TGAA_ROOT'] + r'\_ffmpeg\ffmpeg.exe')
STEAM = (os.environ['TGAA_ROOT'] + r'\TGAAC Steam\nativeDX11x64')
PC_VOICE = os.path.join(STEAM, 'sound', 'stream', 'voice', 'wav')
AUDIT_TSV = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_quality\quality_audit_all.tsv')
BS = chr(92)

T2_QUALITY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.17-quality')
T1_QUALITY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.2-quality')

QUIET = 150       # edge-silence threshold, matches import_t2_voices.QUIET
PAD = 64          # mono story-voice pad unit, confirmed on-disk (import_21.adpcm_bytes)

# -------------------------------------------------------------------------
# audit TSV helpers
# -------------------------------------------------------------------------

def read_audit_rows():
    with open(AUDIT_TSV, encoding='utf-8') as f:
        header = f.readline().rstrip('\n').split('\t')
        rows = [dict(zip(header, line.rstrip('\n').split('\t')))
                for line in f]
    return rows


def t2_fix3a_targets():
    rows = read_audit_rows()
    t2 = [r for r in rows if r['tree'] == 'TGAA2-base']
    rate_reduced = {r['key'] for r in t2 if 'RATE_REDUCED' in r['flags']}
    pauses_cut = {r['key'] for r in t2 if 'PAUSES_CUT' in r['flags']}
    overlap = rate_reduced & pauses_cut
    targets = sorted(rate_reduced - pauses_cut)
    assert len(rate_reduced) == 51, len(rate_reduced)
    assert len(overlap) == 15, len(overlap)
    assert len(targets) == 36, len(targets)
    return targets


def t1_fix3b_targets():
    rows = read_audit_rows()
    t1 = [r for r in rows if r['tree'] == 'TGAA1-base']
    names = sorted(r['key'].split('/')[-1][:-4] for r in t1
                   if 'RATE_REDUCED' in r['flags'] and '01000_' in r['key']
                   and r['key'].endswith('_nrt.mca'))
    assert len(names) == 13, len(names)
    return names


# -------------------------------------------------------------------------
# shared decode / encode helpers
# -------------------------------------------------------------------------

def ffdecode(path, rate):
    """Any ffmpeg-readable file -> mono int16 PCM at `rate`."""
    r = subprocess.run(
        [FFMPEG, '-hide_banner', '-loglevel', 'error', '-i', path,
         '-ac', '1', '-ar', str(rate), '-f', 's16le', '-'],
        capture_output=True)
    if r.returncode or not r.stdout:
        raise RuntimeError('ffmpeg failed on %s: %s'
                           % (path, r.stderr.decode('utf8', 'replace')[:200]))
    return np.frombuffer(r.stdout, dtype='<i2')


def trim_edges(pcm):
    nz = np.nonzero(np.abs(np.asarray(pcm)) > QUIET)[0]
    return np.asarray(pcm)[nz[0]:nz[-1] + 1] if len(nz) else np.asarray(pcm)


def corr(a, b):
    n = min(len(a), len(b))
    a = a[:n].astype(np.float64); b = b[:n].astype(np.float64)
    a, b = a - a.mean(), b - b.mean()
    d = np.sqrt((a ** 2).sum() * (b ** 2).sum())
    return float((a * b).sum() / d) if d else 0.0


def build_grow(donor_bytes, data_off, gain, ps, pcm, rate):
    """Header copied verbatim up to data_off (self-donor), new ADPCM body sized
    to fit the data -- never capped to the donor's old total length. pad64 for
    mono, then Capcom's pad32 zero trailer (a no-op once pad64 already lands
    on a multiple of 32)."""
    adpcm, coefs = dsp.encode(np.asarray(pcm, dtype=np.int16))
    size = (len(adpcm) + PAD - 1) // PAD * PAD
    d = bytearray(donor_bytes[:data_off])
    struct.pack_into('<I', d, 0x0C, len(pcm))
    struct.pack_into('<I', d, 0x10, rate)
    struct.pack_into('<I', d, 0x20, size)
    struct.pack_into('<16h', d, 0x38, *coefs)
    struct.pack_into('<4h', d, 0x58, gain, ps, 0, 0)
    out = bytes(d) + adpcm + bytes(size - len(adpcm))
    out += bytes((-len(out)) % 32)
    return out, len(pcm), size


def stqr_names(blob):
    pat = ('sound' + BS + 'stream' + BS + 'voice' + BS + 'wav' + BS).encode()
    return [m.group(0).decode().split(BS)[-1]
            for m in re.finditer(re.escape(pat) + rb'[ -~]+', blob)]


STQR_BASE = 0x1C
STQR_STRIDE = 36


def sync_stqr_row(path, name, old_size, old_samples, old_rate,
                  new_size, new_samples, new_rate):
    """Update size, sample count AND rate for `name`'s row. Verifies the row
    currently holds the OLD values before writing, so a name collision or a
    stale index cannot silently corrupt the wrong record."""
    b = bytearray(open(path, 'rb').read())
    names = stqr_names(bytes(b))
    hit = next((i for i, nm in enumerate(names) if nm == name), None)
    if hit is None:
        return False
    o = STQR_BASE + hit * STQR_STRIDE
    size, samples, channels, rate = struct.unpack_from('<4I', b, o)
    if (size, samples, rate) != (old_size, old_samples, old_rate):
        raise AssertionError('%s: %s row does not hold the expected old values '
                             '(%d,%d,%d), found (%d,%d,%d)'
                             % (os.path.basename(path), name, old_size, old_samples,
                                old_rate, size, samples, rate))
    # layout is size@0, samples@4, channels@8, rate@12 -- NOT three consecutive
    # u32s. An earlier version of this function packed '<III' straight from o,
    # which clobbered the channels field with the rate value and left the real
    # rate field untouched. Fixed 2026-09-23 after the row check caught it.
    struct.pack_into('<II', b, o, new_size, new_samples)
    struct.pack_into('<I', b, o + 12, new_rate)
    open(path, 'wb').write(bytes(b))
    return True


def find_stqr(voice_dir, name):
    for fn in os.listdir(voice_dir):
        if not fn.endswith('.stqr'):
            continue
        blob = open(os.path.join(voice_dir, fn), 'rb').read()
        if name in stqr_names(blob):
            return os.path.join(voice_dir, fn)
    return None


# -------------------------------------------------------------------------
# FIX 2 -- rebuild the 14 Dance-of-Deduction reactions (msadpcm fix, DANCE only)
# -------------------------------------------------------------------------

def fix2_rebuild_dance():
    print('== FIX 2: rebuild 14 Dance-of-Deduction reactions in %s ==' % T2_QUALITY)
    jobs = import_21.plan(T2_QUALITY, 'TGAA2', fit=False)
    jobs = [j for j in jobs if j['group'] == 'sebank']
    assert len(jobs) == 14, 'expected 14 DANCE cues, found %d' % len(jobs)
    rows = []
    for j in jobs:
        old_size = os.path.getsize(j['path'])
        blob, enc, n = import_21.build(j['path'], j['chans'], j['rate'], j['layout'])
        assert blob[:4] == b'MADP'
        open(j['path'], 'wb').write(blob)
        h = mca.parse(j['path'])
        assert h['samples'] == n and h['rate'] == j['rate']
        # verify: decode what got written, correlate against the target audio
        # plan() built it from (the fixed-decoder master, resampled to j['rate']
        # and gain-matched) -- comparing against a fresh un-resampled decode of
        # j['src'] would compare 22050 Hz ADPCM output to a ~48 kHz PCM array.
        pcm_written = mca.decode(h)
        target = j['chans'][0]
        c = corr(pcm_written[:len(target)], target)
        rows.append(dict(name=j['name'], old_rate=j['base_rate'], new_rate=j['rate'],
                         dur=n / j['rate'], corr=c, old_size=old_size,
                         new_size=os.path.getsize(j['path'])))
        print('  %-22s %5d Hz  %6.4fs  corr(vs fixed master) %.6f  %d -> %d bytes'
              % (j['name'], j['rate'], n / j['rate'], c, old_size, rows[-1]['new_size']))
    return rows


# -------------------------------------------------------------------------
# FIX 3a -- TGAA2 base: 36 full-rate voices (rate-reduced, not pauses-cut)
# -------------------------------------------------------------------------

def fix3a_full_rate_t2():
    print('== FIX 3a: full rate on 36 TGAA2 base voices in %s ==' % T2_QUALITY)
    targets = t2_fix3a_targets()
    rows = []
    for rel in targets:
        rel_os = rel.replace('/', os.sep)
        p = os.path.join(T2_QUALITY, rel_os)
        name = os.path.basename(p)[:-4]
        h_old = mca.parse(p)
        old_dur = h_old['samples'] / h_old['rate']
        master = os.path.join(PC_VOICE, name + '_eng.sngw')
        if not os.path.exists(master):
            print('  %-24s STOP: no English master at %s' % (name, master))
            rows.append(dict(name=name, status='NO MASTER')); continue
        donor = open(p, 'rb').read()
        pcm = trim_edges(ffdecode(master, 32728))
        out, n, size = build_grow(donor, h_old['data_off'], h_old['gain'], h_old['ps'],
                                  pcm, 32728)
        new_dur = n / 32728
        frame_s = 14 / 32728.0
        ok = abs(new_dur - old_dur) <= frame_s
        status = 'OK' if ok else 'STOP: duration mismatch'
        print('  %-24s %5d -> %5d Hz  dur %.5fs -> %.5fs (diff %.5fs, <=1 frame %.5fs)  %s'
              % (name, h_old['rate'], 32728, old_dur, new_dur,
                 abs(new_dur - old_dur), frame_s, status))
        if not ok:
            rows.append(dict(name=name, status=status, old_dur=old_dur, new_dur=new_dur))
            continue
        old_size = os.path.getsize(p)
        old_samples = h_old['samples']
        old_rate = h_old['rate']
        open(p, 'wb').write(out)
        # sync the .stqr row this name lives in -- the .stqr files live in
        # .../voice/, one level above .../voice/wav/ where p itself sits.
        voice_dir = os.path.dirname(os.path.dirname(p))
        stqr_path = find_stqr(voice_dir, name)
        synced = False
        if stqr_path:
            new_file_size = os.path.getsize(p)
            synced = sync_stqr_row(stqr_path, name, old_size, old_samples, old_rate,
                                   new_file_size, n, 32728)
        rows.append(dict(name=name, status='OK', old_rate=old_rate, new_rate=32728,
                         old_dur=old_dur, new_dur=new_dur, old_size=old_size,
                         new_size=os.path.getsize(p), stqr=stqr_path, synced=synced))
    return rows


# -------------------------------------------------------------------------
# FIX 3b -- TGAA1 Ep1 narration halves: full rate, same split + atempo
# -------------------------------------------------------------------------
#
# split_narration.main() reads the Japanese donor tree (tut/t1jap/romfs) for
# three things: (1) each half's target duration da/db, (2) the pair's rate
# (always 32728 here), (3) load_sentences()'s TEXT_SPLIT word lookup. That
# donor tree is not present on this disk (nor is tut/dgs2base for FIX 3a).
# (1) and (2) are recovered from the CURRENT tree's own two halves instead:
# compress() always targets da/db exactly, so the shipped duration already
# equals the value the donor would have given (self-donor, same reasoning as
# build_grow's header fields). (3) has no such substitute: load_sentences()
# needs a romfs that is not on disk here, so any pair using TEXT_SPLIT
# (00020, 00030, 00080, 00090) would fall back to a plain proportional split
# where production may have used a text-derived one -- a real risk of moving
# the cut point, not just the rate. 00020 is safe: it is ALSO in TIME_SPLIT,
# which is checked first and needs no text lookup. The other three are NOT
# reprocessed here; every stream in a pair that depends on missing SENTENCES
# is reported BLOCKED rather than guessed at.
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
import split_narration as SN  # noqa: E402 (module import is safe: I.JP is only
                               # dereferenced inside functions this file never calls)

FULL_RATE_NRT = 32728
TEXT_DEPENDENT_PAIRS = {'01000_00030_nrt', '01000_00080_nrt', '01000_00090_nrt'}


def fix3b_full_rate_narration():
    print('== FIX 3b: full rate on 13 TGAA1 Ep1 narration halves in %s ==' % T1_QUALITY)
    targets = set(t1_fix3b_targets())
    voice_dir = os.path.join(T1_QUALITY, 'content0', 'sound', 'stream', 'voice')
    wav_dir = os.path.join(voice_dir, 'wav')
    rows = []
    frame_s = 14 / float(FULL_RATE_NRT)

    for first, second in SN.PAIRS:
        if first not in targets and second not in targets:
            continue
        if first in TEXT_DEPENDENT_PAIRS:
            for nm in (first, second):
                if nm in targets:
                    print('  %-18s BLOCKED: split point depends on load_sentences(), '
                          'whose romfs (tut/t1jap) is not on this disk -- not reprocessed'
                          % nm)
                    rows.append(dict(name=nm, status='BLOCKED: needs tut/t1jap for TEXT_SPLIT'))
            continue

        pa = os.path.join(wav_dir, first + '.mca')
        pb = os.path.join(wav_dir, second + '.mca')
        ha_old, hb_old = mca.parse(pa), mca.parse(pb)
        da = ha_old['samples'] / float(ha_old['rate'])
        db = hb_old['samples'] / float(hb_old['rate'])
        master = os.path.join(PC_VOICE, first + '_eng.sngw')
        if not os.path.exists(master):
            for nm in (first, second):
                if nm in targets:
                    print('  %-18s STOP: no English master' % nm)
                    rows.append(dict(name=nm, status='NO MASTER'))
            continue

        pcm = trim_edges(ffdecode(master, FULL_RATE_NRT))
        frac = None
        if first in SN.TIME_SPLIT:
            frac = SN.TIME_SPLIT[first] / (len(pcm) / float(FULL_RATE_NRT))
        gs, ge, lvl = SN.find_gap(pcm, FULL_RATE_NRT, da, db, frac=frac)
        f_end, f_start = gs / len(pcm), ge / len(pcm)
        rough_cut = lvl > SN.QUIET_OK

        s1 = trim_edges(pcm[:int(len(pcm) * f_end)])
        s2 = trim_edges(pcm[int(len(pcm) * f_start):])
        s1, t1 = SN.compress(s1, FULL_RATE_NRT, da)
        s2, t2 = SN.compress(s2, FULL_RATE_NRT, SN.TAIL_CAP.get(second, db))
        s1 = SN.soften(s1, FULL_RATE_NRT, head=False, tail=rough_cut)
        s2 = SN.soften(s2, FULL_RATE_NRT, head=rough_cut, tail=False)

        for nm, seg, h_old, p in ((first, s1, ha_old, pa), (second, s2, hb_old, pb)):
            old_dur = h_old['samples'] / float(h_old['rate'])
            new_dur = len(seg) / float(FULL_RATE_NRT)
            ok = abs(new_dur - old_dur) <= frame_s
            in_target = nm in targets
            status = ('OK' if ok else 'STOP: duration mismatch') if in_target else 'unchanged (not a target)'
            print('  %-18s %5d -> %5d Hz  dur %.5fs -> %.5fs (diff %.5fs, <=1 frame %.5fs)  split@%.2f-%.2fs rms %.0f  %s'
                  % (nm, h_old['rate'], FULL_RATE_NRT if in_target else h_old['rate'],
                     old_dur, new_dur, abs(new_dur - old_dur), frame_s,
                     gs / FULL_RATE_NRT, ge / FULL_RATE_NRT, lvl, status))
            if not in_target:
                continue
            if not ok:
                rows.append(dict(name=nm, status=status, old_dur=old_dur, new_dur=new_dur))
                continue
            donor = open(p, 'rb').read()
            old_size, old_samples, old_rate = os.path.getsize(p), h_old['samples'], h_old['rate']
            out, n, size = build_grow(donor, h_old['data_off'], h_old['gain'], h_old['ps'],
                                      seg, FULL_RATE_NRT)
            open(p, 'wb').write(out)
            stqr_path = find_stqr(voice_dir, nm)
            synced = False
            if stqr_path:
                new_file_size = os.path.getsize(p)
                synced = sync_stqr_row(stqr_path, nm, old_size, old_samples, old_rate,
                                       new_file_size, n, FULL_RATE_NRT)
            rows.append(dict(name=nm, status='OK', old_rate=old_rate, new_rate=FULL_RATE_NRT,
                             old_dur=old_dur, new_dur=new_dur, old_size=old_size,
                             new_size=os.path.getsize(p), stqr=stqr_path, synced=synced))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fix2', action='store_true')
    ap.add_argument('--fix3a', action='store_true')
    ap.add_argument('--fix3b', action='store_true')
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    if a.all or a.fix2:
        fix2_rebuild_dance()
    if a.all or a.fix3a:
        fix3a_full_rate_t2()
    if a.all or a.fix3b:
        fix3b_full_rate_narration()


if __name__ == '__main__':
    main()
