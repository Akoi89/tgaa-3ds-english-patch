# -*- coding: utf-8 -*-
"""Restore full quality to the 16 TGAA1 DLC voice lines that fit_slots.py rate-
reduced to fit Capcom's original .mca slot, now that the slot rule is known to
be a side effect of the .mca +0x34 offset bug (2026-09-23) rather than a real byte
limit. Also restores the 3 streams fit_slots trimmed (but did not rate-reduce)
to their full untrimmed master length, since none of them need to fit a slot
any more.

Method proven on the rig 2026-09-23 (model_tests/_fullrate_test/
encode_fullrate_clip.py): master via gallery_map -> English _eng.sngw (the
plain-named .sngw is JAPANESE -- prove each master by correlation against the
currently shipped stream before trusting it), dsp.encode at 32728 Hz, header
written at +0x34 with a zero gap, .stqr rows synced via fit_slots.sync_index.

Streams are located by searching every content*/sound/ dir in the tree (they
are not all in content4).

    python -B restore_fullrate.py --apply     [--report for a dry run]
"""
import glob
import os
import re
import shutil
import struct
import sys

AT = (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\audio_tools')
sys.path.insert(0, AT)
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
os.environ.setdefault(
    'FFMPEG',
    'ffmpeg')
os.environ.setdefault('TGAAC_STEAM', (os.environ['TGAA_ROOT'] + r'\TGAAC Steam\nativeDX11x64'))

import numpy as np                             # noqa: E402
import mca                                     # noqa: E402
import dsp                                     # noqa: E402
import fit_slots                               # noqa: E402
import gallery_map                             # noqa: E402
from encode_shouts import decode_wav, steam_english  # noqa: E402
from audit_all_audio import corr as lag_corr   # noqa: E402  (proper lag-search
# correlation: our clips are edge-trimmed and Capcom's masters are not, so a
# fixed sample-0 correlation misjudges a real match as unrelated -- see its
# docstring)

GLYPH_TREE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-DLC-1.0.16-glyph')
OUT_TREE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-DLC-1.0.16-fullrate')
BASE_RATE = 32728
SEP = chr(92)

# the 16 measured rate-reduced streams (old rate from the August fit_slots run)
RATE_REDUCED = {
    '06_dlc_cv_240_sst': 19999, '04_3rdPV_080_nhd': 22290, '02_TGSPV_0060_hms': 22423,
    '07_dlc_cv_040_nhd': 22887, '04_dlc_cv_430_rkj': 26466, '04_3rdPV_100_hms': 26879,
    '07_dlc_cv_050_nhd': 27035, '07_dlc_cv_200_sst': 27647, '04_3rdPV_160_asg': 27673,
    '02_dlc_cv_250_irs': 29644, '07_dlc_cv_230_sst': 29772, '03_dlc_cv_030_nhd': 30844,
    '06_dlc_cv_390_asg': 31051, '05_3rdPV_070_nhd': 31060, '06_dlc_cv_310_irs': 31297,
    '05_dlc_cv_380_asg': 31804,
}
# the 3 streams fit_slots trimmed (edge silence) but did NOT rate-reduce --
# re-derived by rerunning fit_slots.trim_edges on each master against Capcom's
# jpvoice slot capacity (find_trimmed_only.py, run once, 2026-09-23): all three
# masters are longer than the shipped (trimmed) take, so all three qualify.
TRIMMED_ONLY = ['01_irs_v_igiari', '03_dlc_cv_090_hms', '06_TGSPV_0020_nhd']

ALL_NAMES = sorted(set(RATE_REDUCED) | set(TRIMMED_ONLY))


def bgm_map():
    SPECIAL = os.path.join(os.environ['TGAAC_STEAM'], 'sound', 'stream', 'special')

    def names(p):
        d = open(p, 'rb').read()
        return [m.decode().split(SEP)[-1] for m in re.findall(rb'[ -~]{6,}', d)
                if b'wav' + SEP.encode() in m]
    jp = names(os.path.join(SPECIAL, 'special_bgm_jpn.stqr'))
    en = names(os.path.join(SPECIAL, 'special_bgm_eng.stqr'))
    assert len(jp) == len(en), (len(jp), len(en))
    return {a: b for a, b in zip(jp, en) if a != b}


GMAP = gallery_map.build()
BMAP = bgm_map()


def find_stream(tree, name):
    hits = glob.glob(os.path.join(tree, 'content*', 'sound', name + '.mca'))
    assert len(hits) == 1, ('expected exactly one match for %s, found %d: %r'
                             % (name, len(hits), hits))
    return hits[0]


def find_master(name):
    """3DS clip name -> path of Capcom's English recording, same lookup order
    as fit_slots.source_pcm / dlc_all_voices.source_for."""
    if name in GMAP:
        p = gallery_map.english_path(GMAP[name])
        if p:
            return p, 'gallery_map'
    if name in BMAP:
        p = os.path.join(os.environ['TGAAC_STEAM'], 'sound', 'stream', 'special',
                          'wav', BMAP[name] + '.sngw')
        if os.path.exists(p):
            return p, 'bgm_map'
    p = steam_english(name + '_jpn')
    if p:
        return p, 'steam_english'
    raise AssertionError('no English master found for %s' % name)


def rebuild_one(path, name, trim):
    cur = mca.parse(path)
    master_src, origin = find_master(name)
    master_pcm = decode_wav(master_src, BASE_RATE)

    # never trust a master by name alone -- prove it is the SAME recording
    # already shipped (upsample the shipped clip and correlate)
    shipped_pcm = mca.decode(cur)
    shipped_up = fit_slots.resample(shipped_pcm, cur['rate'], BASE_RATE)
    c_shipped = lag_corr(master_pcm, shipped_up)
    assert c_shipped > 0.9, ('%s: master does not correlate with shipped clip: %.4f'
                              % (name, c_shipped))

    pcm = fit_slots.trim_edges(master_pcm) if trim else np.asarray(master_pcm, dtype=np.int16)
    adpcm, coefs = dsp.encode(pcm)
    size = (len(adpcm) + 63) // 64 * 64

    d = bytearray(cur['raw'][:cur['data_off']])
    struct.pack_into('<I', d, 0x0C, len(pcm))
    struct.pack_into('<I', d, 0x10, BASE_RATE)
    struct.pack_into('<I', d, 0x20, size)
    struct.pack_into('<16h', d, 0x38, *coefs)
    struct.pack_into('<4h', d, 0x58, cur['gain'], cur['ps'], 0, 0)
    d += adpcm + bytes(size - len(adpcm))
    d += bytes((-len(d)) % 32)   # pad to 32, NOT to Capcom's slot size

    assert len(d) == cur['data_off'] + size + ((-(cur['data_off'] + size)) % 32)
    assert len(d) % 32 == 0, ('not 32-aligned: %d' % len(d))

    # correlation of the FINAL encoded/decoded clip against the master (post-trim
    # for the 16, full master for the 3) -- the real accept gate
    final = mca.parse_bytes(bytes(d))
    final_pcm = mca.decode(final)
    c_final = lag_corr(master_pcm, final_pcm)

    return dict(name=name, path=path, old_rate=cur['rate'], old_samples=cur['samples'],
                new_samples=len(pcm), new_size=len(d), master_src=os.path.basename(master_src),
                origin=origin, master_len=len(master_pcm), corr_shipped=c_shipped,
                corr_final=c_final, trimmed=trim, blob=bytes(d))


def main():
    apply_ = '--apply' in sys.argv
    if os.path.isdir(OUT_TREE):
        if apply_:
            shutil.rmtree(OUT_TREE)
        else:
            print('%s already exists (left alone for --report)' % OUT_TREE)
    if not os.path.isdir(OUT_TREE):
        print('copying %s -> %s ...' % (GLYPH_TREE, OUT_TREE))
        shutil.copytree(GLYPH_TREE, OUT_TREE)

    print('%-24s %8s %8s %9s %9s %8s %8s  %s' % (
        'clip', 'old_Hz', '32728', 'dur_s', 'master_s', 'corr_shp', 'corr_fin', 'source'))
    rows = []
    for name in ALL_NAMES:
        path = find_stream(OUT_TREE, name)
        trim = name not in TRIMMED_ONLY
        r = rebuild_one(path, name, trim)
        rows.append(r)
        print('%-24s %8d %8d %9.3f %9.3f %8.4f %8.4f  %s (%s)%s' % (
            r['name'], r['old_rate'], BASE_RATE, r['new_samples'] / BASE_RATE,
            r['master_len'] / BASE_RATE, r['corr_shipped'], r['corr_final'],
            r['master_src'], r['origin'], '' if r['trimmed'] else '  UNTRIMMED'))
        if apply_:
            open(r['path'], 'wb').write(r['blob'])

    if not apply_:
        print('\n--report only; run with --apply to write')
        return

    print('\nsyncing .stqr rows ...')
    for r in rows:
        sd = os.path.dirname(r['path'])
        hits = fit_slots.sync_index(sd, r['name'], r['new_size'], r['new_samples'], BASE_RATE)
        print('  %-24s %d .stqr row(s) updated' % (r['name'], hits))
        assert hits >= 1, 'no .stqr row matched %s' % r['name']

    print('\n%d streams rewritten in %s' % (len(rows), OUT_TREE))


if __name__ == '__main__':
    main()
