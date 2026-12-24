# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.17 (MERGED) = released 1.0.16 + the realigned romfs
(model_tests/_realigned/TGAA2-base-1.0.16/content0) + the approved title-screen
stamp texture (model_tests/_merge/tgaa2_title_1017/title_jpn_01_BM_NOMIP_HQ.tex,
sha256 6a51d91f...). LOCAL STAGING, NOT A RELEASE. Copy of
build_tgaa2_1017_realign.py, pointed at the merged tree
model_tests/_merge/TGAA2-base-1.0.17-tree/content0 instead of the plain
realigned tree, and with a scratch-output option.

    python -B testimony_pipeline/build_tgaa2_1017_merged.py
    MERGE_OUT_ROOT=<dir> python -B testimony_pipeline/build_tgaa2_1017_merged.py   (scratch output)

Same TMD as the audio-only build: (3, 1, 1) (shipped 1.0.16 = TMD 3.1.0; next
micro, no 4-bit carry needed). The atlas is now part of the input tree itself
(not a separate re-stamp step), so it does not conflict with romfs-fidelity to
the input tree the way the audio-only build's deviation note described.
"""
import os
import shutil
import struct
import subprocess
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402

MU = 0x200
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.16.cia')
SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.17-chant\content0')  # 2026-09-23,
# Seventh pass: bsi_zawameki_st and sprechchor_01_st fixed IN PLACE in this
# same -chant tree (fix_loop_from_tags.py) with the English master's own
# LoopStart/LoopEnd tags, replacing import_21.py's scale-by-donor-length loop
# (ran the loop end past the real audio into digital silence, 567ms/2.50s
# late -- LOOP_AUDIT.md). sprechchor_02_st (this tree's own prior fix, below)
# was NOT touched. Only those 2 .mca + bb_se.stqr (their rows) changed -- see
# BUILD_SCRIPT_EDITS_20260923.md.
# 2026-09-23: switched from -pauses to -chant (import_21.py: sprechchor_02_st, the one
# refusal in its own docstring -- 8.86s English against a 5.05s Japanese slot,
# needing 57% rate against the 75% floor. That slot rule is DISPROVEN
# 2026-09-23): a stream bigger than Capcom's slot, written with the audio at
# +0x34, plays in full. sprechchor_02_st was cartridge-only in this update
# tree (added at its cartridge-romfs relative path, like the ported story
# voices) then rebuilt by import_21.py with a narrow, name-scoped override
# (FULL_TAKE_NO_FIT) so only this one cue skips the growth/floor gate; every
# other cue's gate is unchanged. Ships the edge-trimmed take whole, at
# Capcom's own rate (32728 Hz), oversized -- see BUILD_SCRIPT_EDITS_20260923.md.
# Previous switch (-quality to -pauses, 2026-09-23): restore_pauses.py: full
# takes restored for the 27 base voices that had an internal pause cut out of
# the middle, durations grow to match the trimmed English master -- see
# model_tests/_merge/restore_pauses.py and BUILD_SCRIPT_EDITS_20260923.md).
# Previous switch (-voices to -quality, 2026-09-23): quality_fixes.py's
# msadpcm decoder fix on 14 Dance-of-Deduction reactions, plus full Capcom
# rate restored on 33 of 36 base voices that had been rate-reduced without
# needing to be (3 stopped on a duration mismatch -- restore_pauses.py's
# --check3 confirmed 2026-09-23 that those 3 are NOT pause-cut by either the
# audit TSV or a fresh 250ms chunk check; restore_extra_full_rate() rebuilt
# them at full rate anyway, as complete takes with the standard edge trim,
# checked against the current stream's duration with a 50 ms allowance --
# see BUILD_SCRIPT_EDITS_20260923.md; they are in this -pauses tree too).
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-base-1.0.17-merged')
WORK = os.path.join(WORKROOT, 'tree')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\merge_20260923'))
OUT = os.path.join(OUT_ROOT, 'TGAA2-base-1.0.17.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.17-merged')
# PREVIOUS CANDIDATE, not the old audio-only build: build_tgaa2_1017_merged.py
# used to compare against Final/_new/realign_20260922/TGAA2-base-1.0.17.cia,
# which was later moved to Final/_superseded/realign_20260922_audio_only_
# SUPERSEDED/ -- so that cross-check was silently skipped (a print, not a
# failure) on every run since. Fixed 2026-09-23: compare against the immediate
# previous candidate this run replaces (today's .stqr-fix build, backed up
# before the quality-fix rebuild overwrote OUT), and treat a missing backup as
# a hard failure, since a skipped cross-check is not a passed one.
AUDIO_ONLY_CIA = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA2-base-1.0.17_d054d3aa_chantonly.cia')
ATLAS_REL = os.path.join('UI', '4_menu', '40_title', 'tex', 'title_jpn_01_BM_NOMIP_HQ.tex')
OLD_V, NEW_V = (3, 1, 0), (3, 1, 1)


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(OUT_ROOT, exist_ok=True)

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the released 1.0.16: %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(SRC, WORK)

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.1', '0=%s' % WORK], capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed')

    out_c = Cia(OUT)
    assert out_c.version() == NEW_V, out_c.version()
    print('built', os.path.basename(OUT), 'version', out_c.version(), 'contents', out_c.count)

    a, b = shell_c.contents[0], out_c.contents[0]
    romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
    outside_romfs = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
    header_fields = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    unexpected = [r for r in outside_romfs if not any(r[0] >= lo and r[1] <= hi for lo, hi in header_fields)]
    print('romfs splice: content size %d -> %d bytes, romfs offset 0x%X' % (len(a), len(b), romfs_off))
    print('  byte ranges outside the romfs (header/exefs prefix): %s' % outside_romfs)
    for lo, hi in outside_romfs:
        print('    0x%X..0x%X  old=%s  new=%s' % (lo, hi, a[lo:hi].hex(), b[lo:hi].hex()))
    print('  unexpected outside-romfs ranges: %s' % unexpected)
    assert not unexpected, 'unexpected header bytes changed by the splice'

    shell_ids = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    out_ids = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id  shell 0x%016X  built 0x%016X  match %s' % (shell_ids[0], out_ids[0], shell_ids[0] == out_ids[0]))
    print('content count  shell %d  built %d  match %s' % (shell_ids[1], out_ids[1], shell_ids[1] == out_ids[1]))
    print('content indexes  shell %s  built %s  match %s' % (shell_ids[2], out_ids[2], shell_ids[2] == out_ids[2]))
    assert shell_ids == out_ids

    _, extracted = RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    diffs, missing_a, missing_b, na, nb = RC.tree_diff(SRC, tree0)
    print('romfs vs merged input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the PREVIOUS CANDIDATE (Seventh pass, 2026-09-23: the currently-shipped
    # d054d3aa CIA, backed up before this rebuild to
    # _prev_candidates\TGAA2-base-1.0.17_d054d3aa_chantonly.cia): d054d3aa was
    # already built from this exact -chant tree, so it already carries the
    # accepted sprechchor_02_st fix untouched -- only the two cues
    # fix_loop_from_tags.py just fixed IN PLACE (bsi_zawameki_st,
    # sprechchor_01_st) and their shared bb_se.stqr rows are new byte diffs.
    # sprechchor_02_st.mca is NOT expected to differ this pass -- verified by
    # a whole-tree diff against -pauses before this rebuild (see
    # BUILD_SCRIPT_EDITS_20260923.md, Seventh pass).
    EXPECT_NEW = []
    EXPECT_CHANGED = ['sound/stream/se/bb_se.stqr', 'sound/stream/se/wav/bsi_zawameki_st.mca',
                       'sound/stream/se/wav/sprechchor_01_st.mca']
    if not os.path.exists(AUDIO_ONLY_CIA):
        raise SystemExit('previous-candidate backup %s not found -- back it up before '
                         'rebuilding OUT, a skipped cross-check is not a passed one'
                         % AUDIO_ONLY_CIA)
    audio_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.17-audioonly-recheck')
    RC.extract_cia(AUDIO_ONLY_CIA, audio_verify)
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(os.path.join(audio_verify, 'content0'), tree0)
    # RC.tree_diff(a, b): missing_a = keys absent from a (i.e. new in b = extra
    # in the built tree); missing_b = keys absent from b (i.e. missing from the
    # built tree). a=audio_verify (previous candidate), b=tree0 (this build).
    print('vs previous candidate: %d files differ (expect %s), %d extra (expect %d ported streams), '
          '%d missing (expect 0)' % (len(d2), EXPECT_CHANGED, len(ma2), len(EXPECT_NEW), len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_CHANGED, 'unexpected extra romfs differences vs the previous candidate'
    assert sorted(ma2) == EXPECT_NEW, 'extra-in-built files do not match the expected ported streams: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # stream strict check (same Capcom ref as the audio-only base build)
    capcom_dirs = [
        os.path.join(R, 'dlc_story_audit', 'dgs2_base_romfs'),
        (os.environ['TGAA_WORK'] + '/model_tests' + r'\_current_extract\TGAA2-base-1.0.16-jpvoice'),
    ]
    old_root = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_current_extract\TGAA2-base-1.0.16\content0')
    total, header_bad, prov_bad = RC.stream_strict_check(tree0, old_root, capcom_dirs)
    print('stream strict check: %d streams, header-bad %d, provenance-bad %d' % (total, len(header_bad), len(prov_bad)))
    for k in (header_bad + prov_bad)[:10]:
        print('   BAD', k)
    assert not header_bad and not prov_bad

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   TMD version %d.%d.%d; title screen reads the approved new stamp' % NEW_V)
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
