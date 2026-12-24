# -*- coding: utf-8 -*-
"""TGAA1-base-3.3.5 (font option D, 2026-09-24) = released v1.9b TGAA1-base-3.3.4.cia
(sha256 5807808f656a931de69ec12907d3b3ac9a8cda0f96ff4b31bdd21d385281490c) with ONE romfs file
swapped: content0/archive/UI_cmn_jpn.arc, rebuilt by model_tests/_t_glyph/s19_build_D.py
(sha256 e6872ba9...). Option C (v1.9b) pushed the bottom strokes of e and t one row below the
baseline and filled the top of e's eye; D thickens e, t and j inward only and gives j a two-row
hook. GFD untouched. Copy of build_tgaa1_334_tglyph.py with the shell, source tree, versions and
the cross-check target moved on by one release. LOCAL TEST BUILD, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa1_335_fontD.py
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

SHELL = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA1-base-3.3.4_5807808f_v19b.cia')
# the released v1.9a update CIA itself (sha256 cac04ee3..., copied here before
# this build could touch anything).
SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.5-fontD\content0')
# robocopy /E /COPY:DAT /DCOPY:DAT mirror of TGAA1-base-3.3.3-resplit/content0
# with content0/archive/UI_cmn_jpn.arc replaced by the option-C t/e-thicken
# arc (model_tests/_t_glyph/fix/C_t_e_only/UI_cmn_jpn.arc).
AUDIO_REF = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_realigned\TGAA1-base-3.2.5\content0')
# unchanged from every earlier TGAA1 merge/resplit script -- this pass touches
# no audio, so the MADP-vs-old-reference expectations are the same as the
# resplit script's state.
PREV_CIA = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA1-base-3.3.4_5807808f_v19b.cia')
# same file as SHELL above -- the NCCH this build stamps from, and what "vs
# previous candidate" diffs the finished romfs against.
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-base-3.3.5-fontD')
WORK = os.path.join(WORKROOT, 'tree')
STAMPED = os.path.join(WORKROOT, 'shell-stamped.cia')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9c'))
OUT = os.path.join(OUT_ROOT, 'TGAA1-base-3.3.5.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.5-fontD')
STAMP_OLD, STAMP_NEW = b'ENG 3.3.4', b'ENG 3.3.5'
OLD_V, NEW_V = (3, 3, 4), (3, 3, 5)
ARC_REL = 'archive/UI_cmn_jpn.arc'
# 2026-09-24: also archive/extra_jpn.arc, restored to the v1.7 (TGAA1-base-3.2.4) file. v1.8b's 3.2.5 build
# came from a tree still holding the v1.6 arc, so the smudged pre-v1.7 DLC-list icon sheet shipped again in
# v1.8b..v1.9b. The two arcs differ only in dlc_menuicon_BM_HQ_NOMIP.tex.
# 2026-09-24 (v1.9c, same version, never published): + the Extras title card (archive/title_jpn.arc,
# dlc_story_audit/_titlecard/build_extras.py) and the <FONT 2> overrun fixes in four script files
# (model_tests/_font2/fix_font2_lines.py).
EXPECT_DIFF = sorted([ARC_REL, 'archive/extra_jpn.arc', 'archive/title_jpn.arc', 'archive/msg_cmn_jpn.arc',   # + post-mortem re-break
                      'script/_output/_sce00_c001_0002_jpn.gmd', 'script/_output/_sce01_c004_0006_jpn.gmd',
                      'script/_output/_sce01_c004_0008_jpn.gmd', 'script/_output/_sce01_c004_0009_jpn.gmd'])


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
    assert shell_c.version() == OLD_V, 'shell is not the released v1.9b (3.3.4): %r' % (shell_c.version(),)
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
                        STAMPED, OUT, '3.3.5', '0=%s' % WORK], capture_output=True, text=True)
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

    # romfs vs the tglyph input tree, file for file
    _, extracted = RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    diffs, missing_a, missing_b, na, nb = RC.tree_diff(SRC, tree0)
    print('romfs vs tglyph input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the RELEASED v1.9a CIA (sha256 cac04ee3..., same SHELL/PREV_CIA): only
    # the one arc may differ, nothing else, nothing new, nothing missing.
    EXPECT_EXTRA = []
    if not os.path.exists(PREV_CIA):
        raise SystemExit('previous-candidate backup %s not found -- back it up before '
                         'rebuilding OUT, a skipped cross-check is not a passed one'
                         % PREV_CIA)
    prev_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.4-5807808f-recheck')
    RC.extract_cia(PREV_CIA, prev_verify)
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(os.path.join(prev_verify, 'content0'), tree0)
    print('vs released v1.9a (cac04ee3): %d files differ (expect exactly %s), %d extra (expect %s), '
          '%d missing (expect 0)' % (len(d2), EXPECT_DIFF, len(ma2), EXPECT_EXTRA, len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_DIFF, 'unexpected romfs differences vs the released v1.9a CIA'
    assert sorted(ma2) == EXPECT_EXTRA, 'extra-in-built files do not match expected: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # every MADP stream byte-identical to the same stream in the realigned
    # reference tree -- this pass touches no audio, so the expectations carry
    # over from the resplit build unchanged.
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
          '(expect exactly %d, unchanged from v1.9a), %d missing-in-reference (expect exactly %s)'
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

    # GFD (glyph metrics): only j's entry may differ (5-wide cell, left offset 1), and every
    # glyph's ADVANCE must be unchanged, so no line of text changes width anywhere.
    from dgs2tool.arc import parse_arc
    GFD = 'UI/0_system/00_font/font00_jpn.gfd'
    prev_arc = parse_arc(open(os.path.join(prev_verify, 'content0', ARC_REL), 'rb').read())
    new_arc = parse_arc(open(os.path.join(tree0, ARC_REL), 'rb').read())
    prev_gfd = [e.data for e in prev_arc['entries'] if e.name == GFD][0]
    new_gfd = [e.data for e in new_arc['entries'] if e.name == GFD][0]
    assert len(prev_gfd) == len(new_gfd)
    sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
    from fontlib import gfd_parse
    assert prev_gfd == new_gfd, 'GFD changed; expected byte-identical to v1.9b (j withdrawn)'
    print('GFD byte-identical to v1.9b: OK')

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   version %d.%d.%d, title screen will read %s' % (NEW_V + (STAMP_NEW.decode(),)))
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
