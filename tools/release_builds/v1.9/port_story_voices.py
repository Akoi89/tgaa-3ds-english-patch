# -*- coding: utf-8 -*-
"""Port the 18 group-B "English too long" story-voice streams (table77.tsv group B,
model_tests/_subtitles/FINDINGS.md) into copies of the TGAA1/TGAA2 base UPDATE romfs
trees.

These 18 files were never carried by the UPDATE (title-title) romfs at all -- the
game reads them from the CARTRIDGE romfs, and the update's own .stqr index already
has a row for each (a "file-not-found" row: the name is indexed but no .mca for it
ships in the update). This script ADDS each English .mca at the same cartridge-
relative path and fixes that row's size/samples/rate so the index agrees with the
new file.

Rule (2026-09-23, the byte-slot rule for streamed voice is DISPROVEN): full take, Capcom's own
rate for that clip (read off the Japanese reference .mca, not assumed), audio
written starting at +0x34 (the reference file's header kept byte-for-byte up to its
own data offset), never truncated, file padded only to the next 32-byte boundary --
NOT to any old Japanese slot size (there is no old slot; these are new adds).

    python -B model_tests\\_merge\\port_story_voices.py --report     dry run, no writes
    python -B model_tests\\_merge\\port_story_voices.py --apply      writes *-voices trees
"""
import os
import re
import shutil
import struct
import subprocess
import sys

import numpy as np

AUDIO = (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\audio_tools')
sys.path.insert(0, AUDIO)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import mca  # noqa: E402
import dsp  # noqa: E402

FFMPEG = (os.environ.get('FFMPEG') or
          'ffmpeg')
PC = (os.environ['TGAA_ROOT'] + r'\TGAAC Steam\nativeDX11x64\sound\stream\voice\wav')
QUIET = 150
STQR_BASE, STQR_STRIDE = 0x1C, 36
BS = chr(92)

GAMES = {
    't1': dict(
        src=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.2-glyph'),
        dst=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.2-voices'),
        ref=(os.environ['TGAA_ROOT'] + r'\dlc_story_audit\basegame\rom'),
        voice_rel=os.path.join('content0', 'sound', 'stream', 'voice'),
        stqrs=['go_nrt_voice.stqr', 'go_trial_voice.stqr'],
        clips=['05000_00010_nrt'],
    ),
    't2': dict(
        src=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.17-tree'),
        dst=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.17-voices'),
        ref=(os.environ['TGAA_ROOT'] + r'\dlc_story_audit\dgs2_base_romfs'),
        voice_rel=os.path.join('content0', 'sound', 'stream', 'voice'),
        stqrs=['bb_voice_jpn.stqr', 'bb_demo_vo_jpn.stqr'],
        clips=['00920_0120_sst', '02090_0020_nhd', '03090_0020_nhd',
               '04050_0020_nhd', '04050_0040_nhd', '04050_0050_nhd', '04050_0060_nhd',
               'DEMO_03080_0190_nhd', 'DEMO_03080_0240_nhd', 'DEMO_03080_0355_nhd',
               'DEMO_05080_0080_nhd', 'DEMO_05080_0130_nhd', 'DEMO_05080_0140_nhd',
               'DEMO_05080_0350_asg', 'DEMO_05080_0630_sst', 'DEMO_05080_0710_nhd',
               'DEMO_05080_0800_nhd'],
    ),
}


def decode(path, rate):
    r = subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-i', path,
                        '-ac', '1', '-ar', str(rate), '-f', 's16le', '-'],
                       capture_output=True)
    if r.returncode or not r.stdout:
        raise RuntimeError('ffmpeg failed on %s: %s' % (path, r.stderr[:200]))
    return np.frombuffer(r.stdout, dtype='<i2')


def trim_edges(pcm):
    """Drop leading/trailing silence only -- never an internal pause."""
    nz = np.nonzero(np.abs(np.asarray(pcm)) > QUIET)[0]
    return np.asarray(pcm)[nz[0]:nz[-1] + 1] if len(nz) else np.asarray(pcm)


def build_mca(ref_path, pcm, rate):
    """New .mca: reference header kept verbatim up to its own data offset (o3,
    +0x34), full ADPCM take appended, padded only to the next 32-byte boundary."""
    donor = open(ref_path, 'rb').read()
    h = mca.parse(ref_path)
    adpcm, coefs = dsp.encode(np.asarray(pcm, dtype=np.int16))
    o3 = h['data_off']
    pad = (-(o3 + len(adpcm))) % 32
    size = len(adpcm) + pad
    d = bytearray(donor[:o3])
    struct.pack_into('<I', d, 0x0C, len(pcm))       # sample count
    struct.pack_into('<I', d, 0x10, rate)            # sample rate
    struct.pack_into('<I', d, 0x20, size)             # data size (padded)
    struct.pack_into('<16h', d, 0x38, *coefs)
    struct.pack_into('<4h', d, 0x58, h['gain'], h['ps'], 0, 0)
    d += adpcm + bytes(pad)
    assert len(d) == o3 + size, (len(d), o3, size)
    assert len(d) % 32 == 0, 'not 32-aligned: %d' % len(d)
    assert not any(d[h['hdr_end']:o3]), 'gap between hdr_end and data_off is not zero'
    return bytes(d), len(pcm), size


def stqr_names(blob):
    pat = ('sound' + BS + 'stream' + BS + 'voice' + BS + 'wav' + BS).encode()
    return [m.group(0).decode().split(BS)[-1]
            for m in re.finditer(re.escape(pat) + rb'[ -~]+', blob)]


def count_missing(stqr_path, wav_dir):
    """'file-not-found' rows: indexed by name, no .mca for that name on disk."""
    names = stqr_names(open(stqr_path, 'rb').read())
    return sum(1 for n in names if not os.path.exists(os.path.join(wav_dir, n + '.mca')))


def sync_stqr_row(path, name, file_size, samples, rate, expect_old_samples):
    """file_size MUST be the whole .mca FILE length, not the header's data_size
    field (.stqr size is the whole file, not data_size). Confirmed
    off a cartridge row: 05000_00010_nrt's .stqr size is 7552 (== file length),
    while the .mca header's own data_size is 7424 (7552 - 0x80 header)."""
    b = bytearray(open(path, 'rb').read())
    names = stqr_names(bytes(b))
    hit = next((i for i, nm in enumerate(names) if nm == name), None)
    if hit is None:
        return False
    o = STQR_BASE + hit * STQR_STRIDE
    old_samples = struct.unpack_from('<I', b, o + 4)[0]
    if old_samples != expect_old_samples:
        raise AssertionError('%s record %d (%s) holds sample count %d, expected %d (reference mismatch)'
                             % (os.path.basename(path), hit, name, old_samples, expect_old_samples))
    struct.pack_into('<I', b, o + 0, file_size)
    struct.pack_into('<I', b, o + 4, samples)
    struct.pack_into('<I', b, o + 12, rate)
    open(path, 'wb').write(bytes(b))
    return True


def main():
    apply_ = '--apply' in sys.argv
    for gkey, g in GAMES.items():
        print('== %s ==' % gkey)
        work = g['dst'] if apply_ else g['src']
        if apply_:
            if os.path.isdir(g['dst']):
                shutil.rmtree(g['dst'])
            print('  copying %s -> %s ...' % (g['src'], g['dst']))
            shutil.copytree(g['src'], g['dst'])

        wav_dst = os.path.join(work, g['voice_rel'], 'wav')
        wav_ref = os.path.join(g['ref'], 'sound', 'stream', 'voice', 'wav')
        stqr_dir = os.path.join(work, g['voice_rel'])

        before = {st: count_missing(os.path.join(stqr_dir, st), wav_dst) for st in g['stqrs']}

        for name in g['clips']:
            ref_path = os.path.join(wav_ref, name + '.mca')
            href = mca.parse(ref_path)
            rate = href['rate']
            eng = os.path.join(PC, name + '_eng.sngw')
            pcm = trim_edges(decode(eng, rate))
            blob, samples, size = build_mca(ref_path, pcm, rate)
            out_path = os.path.join(wav_dst, name + '.mca')
            print('  %-22s JP ref %.2fs @ %dHz  ->  ENG %.2fs @ %dHz  (%d bytes)%s'
                  % (name, href['samples'] / href['rate'], href['rate'],
                     samples / rate, rate, len(blob), '' if apply_ else '  [report only]'))
            if apply_:
                open(out_path, 'wb').write(blob)
                updated = [st for st in g['stqrs']
                          if sync_stqr_row(os.path.join(stqr_dir, st), name, len(blob), samples, rate, href['samples'])]
                if not updated:
                    raise SystemExit('no .stqr row found for %s in %s' % (name, g['stqrs']))
                print('     stqr row updated in: %s' % updated)

        if apply_:
            after = {st: count_missing(os.path.join(stqr_dir, st), wav_dst) for st in g['stqrs']}
            for st in g['stqrs']:
                print('  %-24s file-not-found: %d -> %d  (delta %d)'
                      % (st, before[st], after[st], before[st] - after[st]))


if __name__ == '__main__':
    main()
