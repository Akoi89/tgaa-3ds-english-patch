# -*- coding: utf-8 -*-
"""TGAA1-base-3.3.2 (MERGED) = released 3.2.5 + the realigned romfs from
model_tests/_realigned/TGAA1-base-3.2.5/content0 (audio fix, unchanged) + the
separate text fix (model_tests/_merge/TGAA1-base-3.3.2-tree/content0,
== the realigned tree with archive/msg_cmn_jpn.arc replaced by
txtcut_fix/msg_cmn_jpn.fixed_final.arc, sha256 ca51f847eaf28b60...).
LOCAL STAGING, NOT A RELEASE. Copy of build_tgaa1_332_realign.py, pointed at
the merged tree, with a scratch-output option.

    python -B testimony_pipeline/build_tgaa1_332_merged.py
    MERGE_OUT_ROOT=<dir> python -B testimony_pipeline/build_tgaa1_332_merged.py   (scratch output)

Do NOT re-run realign_mca.py on this tree: running it twice is not safe.
Re-applying the "non-Capcom rule" to an already-realigned tree can corrupt an already-correct stream whose
true trailing audio happens to be silence. The input
tree is already realigned; only the msg arc changed, and that arc carries no
audio. So this script trusts the tree as given and instead PROVES no audio
moved outside the narration rebuild: every MADP stream in the built output
must be byte-identical to the same stream in
model_tests/_realigned/TGAA1-base-3.2.5, EXCEPT the narration halves the
-narration tree rebuilt on purpose (EXPECT_MADP_DIFF below) and the one
ported story-voice stream (EXPECT_MADP_MISSING).

Version/stamp: same as build_tgaa1_332_realign.py -- TMD 3.3.2, "ENG 3.2.5" ->
"ENG 3.3.2" (9 bytes each).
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

SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA1-base-3.2.5.cia')
SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.2-loops\content0')   # 2026-09-23:
# switched -narration to -loops (fix_loop_from_tags.py, run against a copy of
# -narration): bsi_zawameki_st and sprechchor_01_st rebuilt with the English
# master's OWN LoopStart/LoopEnd tags (LOOP_AUDIT.md) instead of import_21.py's
# scale-by-donor-length loop, which ran the loop end past the real audio into
# digital silence (567ms/2.50s late) for both cues. Neither cue needed edge
# trimming (both already fit Capcom's slot untouched); bsi_zawameki_st also
# needed a -0.4 dBFS gain since its master's true peak is 1.008x full scale.
# Only those 2 .mca + go_se.stqr (their rows) changed. See
# _merge/BUILD_SCRIPT_EDITS_20260923.md, Seventh pass.
AUDIO_REF = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_realigned\TGAA1-base-3.2.5\content0')
# PREVIOUS CANDIDATE: today's .stqr-fix build, backed up before this rebuild
# overwrote OUT. Was pointing at a stale immediate-previous build from BEFORE
# the .stqr fix (TGAA1-base-3.3.2-PREVIOUS-noglyph.cia); fixed 2026-09-23 to
# compare against what this run actually replaces, and a missing backup is now
# a hard failure rather than a skipped-with-a-warning check.
AUDIO_ONLY_CIA = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA1-base-3.3.2_481bf11c_preloops.cia')
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-base-3.3.2-merged')
WORK = os.path.join(WORKROOT, 'tree')
STAMPED = os.path.join(WORKROOT, 'shell-stamped.cia')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\merge_20260923'))
OUT = os.path.join(OUT_ROOT, 'TGAA1-base-3.3.2.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.2-merged')
STAMP_OLD, STAMP_NEW = b'ENG 3.2.5', b'ENG 3.3.2'
OLD_V, NEW_V = (3, 2, 5), (3, 3, 2)
MSG_ARC_REL = 'archive/msg_cmn_jpn.arc'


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
    assert shell_c.version() == OLD_V, 'shell is not the released 3.2.5: %r' % (shell_c.version(),)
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
                        STAMPED, OUT, '3.3.2', '0=%s' % WORK], capture_output=True, text=True)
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

    # romfs vs the merged input tree, file for file
    _, extracted = RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    diffs, missing_a, missing_b, na, nb = RC.tree_diff(SRC, tree0)
    print('romfs vs merged input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the PREVIOUS CANDIDATE (the pre-text-split-fix narration build, sha256
    # e3743265..., backed up before this rebuild): a REWORK fixed SENTENCES not
    # loading (rebuild_narration.py's SN.load_sentences() was a no-op, so
    # TEXT_SPLIT never ran for 00030/00080/00090) and re-derived the arc from
    # this tree's own gui (preserving its extra PosY param). Only the 3
    # affected pairs' streams + the .stqr + the arc actually changed bytes
    # since that candidate; 00030/00090 round-tripped back to byte-identical
    # with -quality's own (already-correct) originals.
    EXPECT_DIFF = [
        'sound/stream/se/go_se.stqr',
        'sound/stream/se/wav/bsi_zawameki_st.mca',
        'sound/stream/se/wav/sprechchor_01_st.mca',
    ]
    EXPECT_EXTRA = []
    if not os.path.exists(AUDIO_ONLY_CIA):
        raise SystemExit('previous-candidate backup %s not found -- back it up before '
                         'rebuilding OUT, a skipped cross-check is not a passed one'
                         % AUDIO_ONLY_CIA)
    audio_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.2-previous-recheck')
    RC.extract_cia(AUDIO_ONLY_CIA, audio_verify)
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(os.path.join(audio_verify, 'content0'), tree0)
    # missing_a (ma2) = absent from the previous candidate = extra in this build.
    # missing_b (mb2) = absent from this build = missing vs the previous candidate.
    print('vs previous candidate: %d files differ (expect exactly %s), %d extra (expect %s), '
          '%d missing (expect 0)' % (len(d2), EXPECT_DIFF, len(ma2), EXPECT_EXTRA, len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_DIFF, 'unexpected romfs differences vs the previous candidate'
    assert sorted(ma2) == EXPECT_EXTRA, 'extra-in-built files do not match the expected ported stream: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # every MADP stream byte-identical to the same stream in the realigned
    # reference tree (model_tests/_realigned/TGAA1-base-3.2.5, from BEFORE any
    # narration rebuild), EXCEPT the one ported story-voice stream (legitimately
    # new, never shipped by any update build -- it was cartridge-only, see
    # port_story_voices.py) and the narration halves this tree actually rebuilt
    # at natural speed. NOTE: this is a DIFFERENT baseline from EXPECT_DIFF
    # above (that one is vs the immediately previous CANDIDATE; this one is vs
    # the old pre-narration-rebuild reference), so EXPECT_MADP_DIFF is its own
    # list, not derived from EXPECT_DIFF -- 15 of the 20 narration .mca differ
    # from that older reference (5 -- 00025/00050/00075 always, 00030/00090
    # now again after the text-split fix -- are byte-identical to it).
    total, madp_diffs, madp_missing = RC.madp_compare(tree0, AUDIO_REF)
    EXPECT_MADP_MISSING = ['sound/stream/voice/wav/05000_00010_nrt.mca']
    EXPECT_MADP_DIFF = sorted([
        'sound/stream/voice/wav/01000_00010_nrt.mca',
        'sound/stream/voice/wav/01000_00015_nrt.mca',
        'sound/stream/voice/wav/01000_00020_nrt.mca',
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
        # 2026-09-23, Seventh pass: fix_loop_from_tags.py's loop fix, new vs
        # this older pre-narration-rebuild reference too (it shipped the same
        # buggy loop -- see BUILD_SCRIPT_EDITS_20260923.md).
        'sound/stream/se/wav/bsi_zawameki_st.mca',
        'sound/stream/se/wav/sprechchor_01_st.mca',
    ])
    print('MADP streams vs realigned reference (_realigned/TGAA1-base-3.2.5): %d streams, %d differ '
          '(expect exactly %d, the narration rebuild), %d missing-in-reference (expect exactly %s)'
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
