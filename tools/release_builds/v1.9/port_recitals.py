# -*- coding: utf-8 -*-
"""Port the 4 still-Japanese "Bonus voice recital" tracks (see
model_tests/_subtitles/FINDINGS.md) into a copy of the merged TGAA1 DLC 1.0.16
realigned tree. LOCAL STAGING, NOT A RELEASE. realign_mca.py is NOT run again.

    python -B model_tests\\_merge\\port_recitals.py

Streams (all loose sound/*.mca, indexed by one row each in a MUSIC-table .stqr,
per bgm_voices.py's own JP/ENG .stqr diff, so the mapping is Capcom's, not
guessed):
    content4/sound/07_dlc_cv_130_hms.mca  <- dlc_music_02_07_v_hms_eng.sngw  (aoc02_bgm.stqr row 6)
    content5/sound/07_dlc_cv_300_irs.mca  <- dlc_music_03_07_v_irs_eng.sngw  (aoc03_bgm.stqr row 6)
    content6/sound/07_dlc_cv_370_asg.mca  <- dlc_music_04_07_v_asg_eng.sngw  (aoc04_bgm.stqr row 6)
    content7/sound/07_dlc_cv_420_rkj.mca  <- dlc_music_05_07_v_rkj_eng.sngw  (aoc05_bgm.stqr row 6)

Converter: encode_shouts.decode_wav + rebuild_mca (same as bgm_voices.py, which
already ported the other 4 recitals). rebuild_mca keeps the donor's header
bytes up to +0x34 verbatim (audio at +0x34, fixed at source) and re-encodes
the payload. Capcom's 32728 Hz throughout -- the English takes (9.80/14.97/
18.02/17.89 s) are all shorter than their slots (15.04/15.67/19.29/26.23 s), so
no rate reduction is needed (never cut words,
lower the rate only if it does not fit).

Slot rule (see pad_fix.py): a stream FILE smaller than Capcom's
original goes silent or is cut off in the gallery player. rebuild_mca's own
output is naturally much shorter than the slot (shorter recording), so each
file is then padded with zero bytes after its real audio, in the DATA region,
back to Capcom's exact original data_size / file size -- the 'samples' field
stays the true (shorter) count, so playback stops there; the trailing zero
frames are never decoded, only present to satisfy the byte length the gallery
player reads.
"""
import os
import shutil
import struct
import sys

import numpy as np

sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\public_repo\tools\audio_tools'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\audio_tools'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
os.environ.setdefault('FFMPEG', (os.environ['TGAA_ROOT'] + r'\_ffmpeg\ffmpeg.exe'))
import mca                                             # noqa: E402
import stqr                                            # noqa: E402
from encode_shouts import decode_wav, rebuild_mca, MAX_GAIN  # noqa: E402

SRC_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-DLC-1.0.16-realigned')
DST_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-DLC-1.0.16-recital')
STEAM = (os.environ['TGAA_ROOT'] + r'\TGAAC Steam\nativeDX11x64\sound\stream\special\wav')

STREAMS = [
    dict(content=4, name='07_dlc_cv_130_hms', eng='dlc_music_02_07_v_hms_eng', stqr='aoc02_bgm.stqr'),
    dict(content=5, name='07_dlc_cv_300_irs', eng='dlc_music_03_07_v_irs_eng', stqr='aoc03_bgm.stqr'),
    dict(content=6, name='07_dlc_cv_370_asg', eng='dlc_music_04_07_v_asg_eng', stqr='aoc04_bgm.stqr'),
    dict(content=7, name='07_dlc_cv_420_rkj', eng='dlc_music_05_07_v_rkj_eng', stqr='aoc05_bgm.stqr'),
]


def pad_to_capcom_size(built, target_data_size):
    """Zero-pad built's data region to target_data_size; samples/rate untouched."""
    h = mca.parse_bytes(built)
    assert h['data_size'] <= target_data_size, (h['data_size'], target_data_size)
    d = bytearray(built[:h['data_off']])
    struct.pack_into('<I', d, 0x20, target_data_size)
    d += h['adpcm'] + bytes(target_data_size - len(h['adpcm']))
    assert len(d) % 32 == 0, 'padded file not 32-aligned: %d' % len(d)
    chk = mca.parse_bytes(bytes(d))
    assert chk['samples'] == h['samples'] and chk['data_size'] == target_data_size
    return bytes(d)


def main():
    if os.path.isdir(DST_ROOT):
        shutil.rmtree(DST_ROOT)
    print('copying %s -> %s ...' % (SRC_ROOT, DST_ROOT))
    shutil.copytree(SRC_ROOT, DST_ROOT)

    results = []
    for s in STREAMS:
        p = os.path.join(DST_ROOT, 'content%d' % s['content'], 'sound', s['name'] + '.mca')
        original = open(p, 'rb').read()
        h = mca.parse_bytes(original)
        ref = mca.decode(h)

        master_path = os.path.join(STEAM, s['eng'] + '.sngw')
        eng = decode_wav(master_path, h['rate'])

        # level-match to the Japanese original's peak, same as bgm_voices.py
        x = eng.astype(np.float64)
        peak, refpeak = np.abs(x).max(), float(np.abs(ref).max())
        if peak > 0 and refpeak > 0:
            x *= min(refpeak / peak, MAX_GAIN)
        pcm = np.clip(x, -32768, 32767).astype(np.int16)

        built = rebuild_mca(original, pcm)
        padded = pad_to_capcom_size(built, h['data_size'])
        assert len(padded) == len(original), (len(padded), len(original))

        open(p, 'wb').write(padded)

        chk = mca.parse(p)
        got = mca.decode(chk)
        assert chk['rate'] == h['rate']
        assert chk['samples'] == len(pcm)
        assert os.path.getsize(p) == len(original)
        print('content%-2d %-20s  %6.2fs -> %6.2fs @ %dHz   file %d -> %d bytes (Capcom slot unchanged)'
              % (s['content'], s['name'], h['samples'] / h['rate'], len(pcm) / h['rate'], chk['rate'],
                 len(original), len(padded)))
        results.append((s, len(original), len(padded)))

    print('\nsyncing .stqr rows...')
    for s in STREAMS:
        sound_dir = os.path.join(DST_ROOT, 'content%d' % s['content'], 'sound')
        stqr_path = os.path.join(sound_dir, s['stqr'])
        n = stqr.sync(stqr_path, sound_dir, apply=True)
        print('  content%-2d %-18s %d row(s) updated' % (s['content'], s['stqr'], n))

    print('\nOK: %d streams ported into %s' % (len(STREAMS), DST_ROOT))


if __name__ == '__main__':
    main()
