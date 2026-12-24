# -*- coding: utf-8 -*-
"""TGAA1-base-3.3.3 (v1.9a, Ninth pass / re-split) = released v1.9 update
(TGAA1-base-3.3.2.cia, sha256 1bb7ce04a678a75c4f39fcf194c7a426e0b0ef801dd09074d61342f405af80f2)
with EIGHT romfs files swapped: archive/UI_opdemo01_jpn.arc (the Eighth-pass
pacing timeline with three clip-b starts moved again, md5 below), PLUS the six Episode-2-opening-narration
.mca clips it timed (01000_00030/35/80/85/100/105_nrt) and go_nrt_voice.stqr (its
six matching rows re-synced), all from model_tests/_t2splits/out/ (see
REPLACE_LIST.txt there). This moves the three mid-word splits on pages 3, 8 and 10
onto real pauses in the actor's delivery, at Capcom's own rate (32728 Hz, no tempo
change): the v1.9/dc1a4a26 cuts landed inside "action", inside "[this]" and inside
"speckled band"; the re-split clips end/start in silence instead. archive md5
b78d1d88d017f027d4cd7592951a4ab0 (three clip-b start frames moved to match). The
dc1a4a26 CIA (the arc-only pacing candidate this build supersedes) is backed up
at model_tests/_merge/_prev_candidates/TGAA1-base-3.3.3_dc1a4a26_prelimsplit.cia.
LOCAL STAGING, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa1_333_resplit.py

Copy of build_tgaa1_333_pacing.py (Eighth pass, v1.9a pacing hotfix, accepted on
review as dc1a4a26). Differs from that script only in: SRC now points at
TGAA1-base-3.3.3-resplit/content0 (the pacing tree with the 8 files above
overlaid, hashes verified against model_tests/_t2splits/out/ at copy time);
WORKROOT/VERIFY renamed so this build does not share the pacing build's cache;
EXPECT_DIFF (cross-check vs the released v1.9, 1bb7ce04, kept as PREV_CIA/SHELL
exactly as in the pacing script -- NOT re-pointed at dc1a4a26) now lists all 8
files instead of just the arc; EXPECT_MADP_DIFF gains 01000_00030_nrt.mca (the
one new-split clip not already in the pacing script's list). The stamp mechanism
itself (replace a 9-byte ASCII literal in .code, same length in and out, TMD
version = the tuple passed to build.py) is UNCHANGED -- SHELL is still the
released v1.9 (3.3.2) CIA, stamped to 3.3.3 exactly as the pacing build did, so
the version stays TMD 3.3.3 / "ENG 3.3.3": there is no further version bump.

Version/stamp: TMD 3.3.2 -> 3.3.3, "ENG 3.3.2" -> "ENG 3.3.3" (9 bytes each,
same as the pacing build; the shell is 3.3.2, the output stays 3.3.3).
"""
import hashlib
import os
import shutil
import struct
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
from patch_code_string import exefs_files, MU         # noqa: E402
import rebuild_common as RC                            # noqa: E402

SHELL = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA1-base-3.3.2_1bb7ce04_v19.cia')
# the released v1.9 update CIA itself (sha256 1bb7ce04..., copied here before
# this build could touch anything), NOT the original 3.2.5 base -- this is the
# one difference from build_tgaa1_332_merged.py's SHELL choice, and it is what
# guarantees "identical to v1.9 except the one archive + the version stamp"
# rather than re-deriving the whole tree from scratch.
SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.3-resplit\content0')
# robocopy /E /COPY:DAT /DCOPY:DAT mirror of TGAA1-base-3.3.3-pacing/content0
# (the tree that built dc1a4a26) with the 8 files in REPLACE_LIST.txt
# overlaid from model_tests/_t2splits/out/, each hash-verified against its
# source at copy time.
AUDIO_REF = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_realigned\TGAA1-base-3.2.5\content0')
# unchanged from build_tgaa1_332_merged.py -- this hotfix touches no audio, so
# the MADP-vs-old-reference expectations below are copied verbatim from that
# script's Seventh-pass state, not recomputed.
PREV_CIA = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA1-base-3.3.2_1bb7ce04_v19.cia')
# same file as SHELL above (backed up once, used for two purposes: it is the
# NCCH this build stamps from, and it is what "vs previous candidate" diffs
# the finished romfs against).
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-base-3.3.3-resplit')
WORK = os.path.join(WORKROOT, 'tree')
STAMPED = os.path.join(WORKROOT, 'shell-stamped.cia')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9a'))
OUT = os.path.join(OUT_ROOT, 'TGAA1-base-3.3.3.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.3-resplit')
STAMP_OLD, STAMP_NEW = b'ENG 3.3.2', b'ENG 3.3.3'
OLD_V, NEW_V = (3, 3, 2), (3, 3, 3)
ARC_REL = 'archive/UI_opdemo01_jpn.arc'
STQR_REL = 'sound/stream/voice/go_nrt_voice.stqr'
MCA_RELS = ['sound/stream/voice/wav/01000_%05d_nrt.mca' % n
            for n in (30, 35, 80, 85, 100, 105)]
RESPLIT_RELS = sorted([ARC_REL, STQR_REL] + MCA_RELS)


def stamp_ncch(ncch):
    d = bytearray(ncch)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytearray(d[start:start + size])
        assert bytes(code).count(STAMP_OLD) == 1, 'stamp %r not found exactly once' % STAMP_OLD
        code = bytearray(bytes(code).replace(STAMP_OLD, STAMP_NEW))
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(bytes(code)).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def check_stamp_only(a_bytes, b_bytes):
    diff = RC.diff_ranges(a_bytes, b_bytes)
    exo, files = exefs_files(bytearray(b_bytes))
    code_start = [st for i, n, st, sz in files if n == b'.code'][0]
    code_len = [sz for i, n, st, sz in files if n == b'.code'][0]
    ca = a_bytes[code_start:code_start + code_len]
    s = ca.find(STAMP_OLD)
    want_code = (code_start + s, code_start + s + len(STAMP_OLD))
    allowed = [want_code, (0x1C0, 0x1E0)]
    idx = [i for i, n, st, sz in files if n == b'.code'][0]
    slot = (exo + 0x200 - (idx + 1) * 0x20, exo + 0x200 - idx * 0x20)
    allowed.append(slot)
    unexpected = [r for r in diff if not any(r[0] >= lo and r[1] <= hi for lo, hi in allowed)]
    return diff, unexpected, want_code


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(OUT_ROOT, exist_ok=True)

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the released v1.9 (3.3.2): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    stamped_content0 = stamp_ncch(shell_c.contents[0])
    shell_c.write(STAMPED, replace={0: stamped_content0}, version=NEW_V)
    stamped_c = Cia(STAMPED)
    diff, unexpected, want_code = check_stamp_only(shell_c.contents[0], stamped_c.contents[0])
    assert not unexpected, 'stamp step touched unexpected bytes: %r' % unexpected
    print('stamp step: %d byte range(s) changed in content0 (%s), all inside the stamp + its hash slots'
          % (len(diff), diff))

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(SRC, WORK)

    import subprocess
    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        STAMPED, OUT, '3.3.3', '0=%s' % WORK], capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed')

    out_c = Cia(OUT)
    assert out_c.version() == NEW_V, out_c.version()
    print('built', os.path.basename(OUT), 'version', out_c.version(), 'contents', out_c.count)

    a, b = stamped_c.contents[0], out_c.contents[0]
    romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
    outside_romfs = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
    header_fields = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    unexpected2 = [r for r in outside_romfs if not any(r[0] >= lo and r[1] <= hi for lo, hi in header_fields)]
    print('romfs splice: content size %d -> %d bytes, romfs offset 0x%X' % (len(a), len(b), romfs_off))
    print('  byte ranges outside the romfs: %s' % outside_romfs)
    for lo, hi in outside_romfs:
        print('    0x%X..0x%X  old=%s  new=%s' % (lo, hi, a[lo:hi].hex(), b[lo:hi].hex()))
    print('  unexpected outside-romfs ranges: %s' % unexpected2)
    assert not unexpected2, 'unexpected header bytes changed by the splice'

    shell_ids = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    out_ids = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id  shell 0x%016X  built 0x%016X  match %s' % (shell_ids[0], out_ids[0], shell_ids[0] == out_ids[0]))
    print('content count  shell %d  built %d  match %s' % (shell_ids[1], out_ids[1], shell_ids[1] == out_ids[1]))
    print('content indexes  shell %s  built %s  match %s' % (shell_ids[2], out_ids[2], shell_ids[2] == out_ids[2]))
    assert shell_ids == out_ids

    # romfs vs the pacing input tree, file for file
    _, extracted = RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    diffs, missing_a, missing_b, na, nb = RC.tree_diff(SRC, tree0)
    print('romfs vs pacing input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the RELEASED v1.9 CIA (sha256 1bb7ce04..., same SHELL/PREV_CIA as the
    # pacing build -- the cross-check stays against v1.9, NOT against dc1a4a26):
    # the arc, the stqr and the six re-split mca clips (8 files total) may
    # differ, nothing else, nothing new, nothing missing.
    EXPECT_DIFF = RESPLIT_RELS
    EXPECT_EXTRA = []
    if not os.path.exists(PREV_CIA):
        raise SystemExit('previous-candidate backup %s not found -- back it up before '
                         'rebuilding OUT, a skipped cross-check is not a passed one'
                         % PREV_CIA)
    prev_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.2-1bb7ce04-recheck')
    RC.extract_cia(PREV_CIA, prev_verify)
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(os.path.join(prev_verify, 'content0'), tree0)
    # missing_a (ma2) = absent from the released v1.9 CIA = extra in this build.
    # missing_b (mb2) = absent from this build = missing vs the released v1.9 CIA.
    print('vs released v1.9 (1bb7ce04): %d files differ (expect exactly %s), %d extra (expect %s), '
          '%d missing (expect 0)' % (len(d2), EXPECT_DIFF, len(ma2), EXPECT_EXTRA, len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_DIFF, 'unexpected romfs differences vs the released v1.9 CIA'
    assert sorted(ma2) == EXPECT_EXTRA, 'extra-in-built files do not match expected: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # every MADP stream byte-identical to the same stream in the realigned
    # reference tree (model_tests/_realigned/TGAA1-base-3.2.5, from BEFORE any
    # narration rebuild), EXCEPT the one ported story-voice stream, the
    # narration/loop-fix MCA set the v1.9 build already carries (copied
    # verbatim from build_tgaa1_332_merged.py's Seventh-pass / shipped v1.9
    # state), PLUS 01000_00030_nrt.mca: the sixth re-split clip, not touched
    # by any earlier pass so it is not already in this list, but now
    # re-encoded by resplit_fullrate.py like its five siblings.
    total, madp_diffs, madp_missing = RC.madp_compare(tree0, AUDIO_REF)
    EXPECT_MADP_MISSING = ['sound/stream/voice/wav/05000_00010_nrt.mca']
    EXPECT_MADP_DIFF = sorted([
        'sound/stream/voice/wav/01000_00010_nrt.mca',
        'sound/stream/voice/wav/01000_00015_nrt.mca',
        'sound/stream/voice/wav/01000_00020_nrt.mca',
        'sound/stream/voice/wav/01000_00030_nrt.mca',
        'sound/stream/voice/wav/01000_00035_nrt.mca',
        'sound/stream/voice/wav/01000_00040_nrt.mca',
        'sound/stream/voice/wav/01000_00045_nrt.mca',
        'sound/stream/voice/wav/01000_00055_nrt.mca',
        'sound/stream/voice/wav/01000_00060_nrt.mca',
        'sound/stream/voice/wav/01000_00065_nrt.mca',
        'sound/stream/voice/wav/01000_00070_nrt.mca',
        'sound/stream/voice/wav/01000_00080_nrt.mca',
        'sound/stream/voice/wav/01000_00085_nrt.mca',
        'sound/stream/voice/wav/01000_00095_nrt.mca',
        'sound/stream/voice/wav/01000_00100_nrt.mca',
        'sound/stream/voice/wav/01000_00105_nrt.mca',
        'sound/stream/se/wav/bsi_zawameki_st.mca',
        'sound/stream/se/wav/sprechchor_01_st.mca',
    ])
    print('MADP streams vs realigned reference (_realigned/TGAA1-base-3.2.5): %d streams, %d differ '
          '(expect exactly %d, unchanged from the shipped v1.9), %d missing-in-reference (expect exactly %s)'
          % (total, len(madp_diffs), len(EXPECT_MADP_DIFF), len(madp_missing), EXPECT_MADP_MISSING))
    unexpected_diff = [k for k in madp_diffs if k not in EXPECT_MADP_DIFF]
    for k in (unexpected_diff + [m for m in madp_missing if m not in EXPECT_MADP_MISSING])[:10]:
        print('   UNEXPECTED DIFF/MISSING', k)
    assert not unexpected_diff, 'audio moved when it should not have'
    assert sorted(madp_diffs) == EXPECT_MADP_DIFF, 'narration MADP diff set does not match expected'
    assert sorted(madp_missing) == EXPECT_MADP_MISSING, 'unexpected new/missing MADP streams'
    ported_blob = open(os.path.join(tree0, 'sound', 'stream', 'voice', 'wav',
                                    '05000_00010_nrt.mca'), 'rb').read()
    assert RC._madp_header_ok(ported_blob), 'ported stream 05000_00010_nrt header malformed'

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   version %d.%d.%d, title screen will read %s' % (NEW_V + (STAMP_NEW.decode(),)))
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
