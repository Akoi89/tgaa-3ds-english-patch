# -*- coding: utf-8 -*-
"""TGAA1-base-3.3.8 FINAL build (v1.9f full fix set, 2026-09-26) =
shipped v1.9e TGAA1-base-3.3.7.cia (sha256 f51b281a29823001ce97d88d15333214
748df17e979e233adab327573f35c417) with FIVE romfs files REPLACED in place
(no new files, no removed files), plus the version stamp.

rev5 (2026-09-27): plus the DLC heading FontSize fix (`archive/extra_jpn.arc`,
`m_midashi.FontSize` 14.0 -> 16.0 in `dlc_midashi.gui`), from
`model_tests/_heading_t/out/TGAA1/extra_jpn.arc`. See BUILD_LOG_final.md
"rev5: DLC heading FontSize".

Extends build_tgaa1_338_placecard.py (the first v1.9f build, placard/
explain-content only) with the widget-sweep W01/W01b/W27 rewrap fixes from
`model_tests/_widgetsweep/fix/TGAA1/`:

  Placecard pass (unchanged from the first v1.9f build):
    msg/explain_content_jpn.gmd, from
      <TGAA_WORK>/model_tests/_placecard/v19f/TGAA1/msg/explain_content_jpn.gmd
    archive/UI_cmn_jpn.arc, from (rev4, supersedes _placecard/v19f/TGAA1/archive/)
      <TGAA_WORK>/model_tests/_capT/out/TGAA1/UI_cmn_jpn.arc: the placecard arc + font00 T/V/W advance -1 (rev4)

  Widget-sweep pass (NEW in this build), from
  <TGAA_WORK>/model_tests/_widgetsweep/fix/TGAA1/c00/:
    archive/msg_cmn_jpn.arc (evidence-name + caption rewording, sha
      3900efb7d84df6e23e5fc80086827bb30e4479525320ec7deb2d5c18807146b0)
    script/_output/_sce00_c012_0004_jpn.gmd (L_CHOICE_DEAD_1 page-split, sha
      706f2e55515826a47e465a087cd2c7fa0c3307e1027d21094b2ead71ba80e07d)
    script/_output/_sce00_c014_0009_jpn.gmd (L_START page-split, sha
      49e46ce35714806f5c2e123c0e723f467d6c95a275647140028fa74287456464)

  `_sce01_c004_0008_jpn.gmd` was in an EARLIER widget-sweep pass but was
  reverted to shipped on 2026-09-27 (fits under the corrected
  345 limit) -- NOT included here.

Every fix/ file was built from `model_tests/_widgetsweep/src/`, which equals
shipped v1.9e except the two placecard files above. This script asserts the
SHIPPED v1.9e copy (fresh extraction) of every widget-sweep target file is
byte-identical to its recorded EXPECT_BASE_SHA (the src/ baseline the fix was
built from), so nothing from v1.9e is lost by the replacement.

Plus the version stamp: .code carries the literal b'ENG 3.3.7\\0' at a fixed
slot; replaced in place with b'ENG 3.3.8\\0' (same length), repairing the
ExeFS per-file hash and the NCCH ExeFS superblock hash the same way
build_tgaa1_337_bubble.py's stamp_ncch() did.

Starts from a FRESH extraction of the shipped v1.9e CIA (not a robocopied
tree): extracted into
model_tests/_rebuild/TGAA1-base-3.3.8-final/fresh/, copied once into the
work tree, and only the 5 romfs files + the stamp are changed there. Every
target path is asserted to already exist in that fresh v1.9e tree before
being overwritten (replacement only).

TMD version: (3, 3, 7) -> (3, 3, 8), same displayed/TMD number as the first
v1.9f build (this is a rebuild of the same version with more fixes, not a
new version).

LOCAL TEST BUILD, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa1_338_final.py
"""
import hashlib
import os
import shutil
import struct
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
from patch_code_string import exefs_files, MU         # noqa: E402
import rebuild_common as RC                            # noqa: E402

SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA1-base-3.3.7.cia')
EXPECT_SHELL_SHA = 'f51b281a29823001ce97d88d15333214748df17e979e233adab327573f35c417'
PLACECARD_DIR = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_placecard\v19f\TGAA1')
FIX_DIR = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_widgetsweep\fix\TGAA1\c00')
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-base-3.3.8-final')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
STAMPED = os.path.join(WORKROOT, 'shell-stamped.cia')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9f'))
OUT = os.path.join(OUT_ROOT, 'TGAA1-base-3.3.8.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA1-base-3.3.8-final')
STAMP_OLD, STAMP_NEW = b'ENG 3.3.7', b'ENG 3.3.8'
OLD_V, NEW_V = (3, 3, 7), (3, 3, 8)

# name -> (source dir, is a v1.9e-based arc-build check needed)
PLACECARD_FILES = ['msg/explain_content_jpn.gmd', 'archive/UI_cmn_jpn.arc']
FIX_FILES = [
    'archive/msg_cmn_jpn.arc',
    'script/_output/_sce00_c012_0004_jpn.gmd',
    'script/_output/_sce00_c014_0009_jpn.gmd',
]
REPL_FILES = PLACECARD_FILES + FIX_FILES
REPL_SRC = {n: PLACECARD_DIR for n in PLACECARD_FILES}
REPL_SRC.update({n: FIX_DIR for n in FIX_FILES})
# rev4: UI_cmn_jpn.arc now comes from the font00 T/V/W -1 pass, not the
# original placecard arc directory. That source dir holds the file flat
# (no archive/ subfolder), so it is joined directly rather than via REPL_SRC.
UI_CMN_SRC_FILE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_capT\out\TGAA1\UI_cmn_jpn.arc')
# rev5: extra_jpn.arc (DLC heading FontSize 14 -> 16 in dlc_midashi.gui),
# also a flat file, not under REPL_SRC.
EXTRA_JPN_SRC_FILE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_heading_t\out\TGAA1\extra_jpn.arc')
REPL_FILES = REPL_FILES + ['archive/extra_jpn.arc']

EXPECT_INPUT_SHA = {
    'msg/explain_content_jpn.gmd': '29aaea0689c11f6901f71d5667f080ac779e896d2f94b8aba4e7f1b1d0922f49',
    'archive/UI_cmn_jpn.arc': 'aea76ef4972a28ba36323755cc97887f4874df34ff7aabdb9835def5115f4709',
    'archive/msg_cmn_jpn.arc': '3900efb7d84df6e23e5fc80086827bb30e4479525320ec7deb2d5c18807146b0',
    'script/_output/_sce00_c012_0004_jpn.gmd': '9b73b839607405c01322d639e29f5db88291c29e9d4028fe21b51ab6cbbab5af',
    'script/_output/_sce00_c014_0009_jpn.gmd': '49e46ce35714806f5c2e123c0e723f467d6c95a275647140028fa74287456464',
    'archive/extra_jpn.arc': '279f6f9c380a84cdcdf41b9bc33be66c0bfab0365b24b704973f855af0f2bd5d',
}
# base sha the DLC heading fix (rev5) was built FROM (== shipped v1.9e,
# untouched by rev1-rev4): only m_midashi.FontSize in dlc_midashi.gui differs.
EXPECT_BASE_EXTRA_SHA = 'da9c4118a8e1f5aeae5034b5be62c89a90b91643df939d06c02c2b785a7e0ec7'
# base sha the widget-sweep fix files were built FROM (== shipped v1.9e), so
# the pre-replacement content extracted fresh from the shell can be checked
# against it: proves nothing already in v1.9e is lost by the swap.
EXPECT_BASE_SHA = {
    'archive/msg_cmn_jpn.arc': '1f4ed2fc20046454c6ef7502aa484d9c09aaae6f845203472e1b4858226289a9',
    'script/_output/_sce00_c012_0004_jpn.gmd': '72beea141018ed285177d07c147b91b2636ddfd0c1cadaeaf4885b8842a18d43',
    'script/_output/_sce00_c014_0009_jpn.gmd': 'f56ba652db665a978e13405714e90ab1ee121d6f21bbd976e5ad8f8055461897',
}
EXPECT_DIFF = sorted(REPL_FILES)   # only these romfs files change; .code is exefs, checked separately


def src_path(n):
    if n == 'archive/UI_cmn_jpn.arc':
        return UI_CMN_SRC_FILE
    if n == 'archive/extra_jpn.arc':
        return EXTRA_JPN_SRC_FILE
    return os.path.join(REPL_SRC[n], n.replace('/', os.sep))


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

    got_shell_sha = RC.sha256_file(SHELL)
    assert got_shell_sha == EXPECT_SHELL_SHA, 'shipped v1.9e TGAA1 shell does not match the expected sha256: %s' % got_shell_sha
    print('shell sha256 OK')

    print('input file sha256:')
    input_sha = {}
    for n in REPL_FILES:
        p = src_path(n)
        h = RC.sha256_file(p)
        input_sha[n] = h
        assert h == EXPECT_INPUT_SHA[n], 'input %s does not match the approved file: %s' % (n, h)
        print('  %-48s %s  %d bytes' % (n, h, os.path.getsize(p)))

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the shipped v1.9e (3.3.7): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    stamped_content0 = stamp_ncch(shell_c.contents[0])
    shell_c.write(STAMPED, replace={0: stamped_content0}, version=NEW_V)
    stamped_c = Cia(STAMPED)
    diff, unexpected, want_code = check_stamp_only(shell_c.contents[0], stamped_c.contents[0])
    assert not unexpected, 'stamp step touched unexpected bytes: %r' % unexpected
    print('stamp step: %d byte range(s) changed in content0 (%s), all inside the stamp + its hash slots'
          % (len(diff), diff))

    # FRESH extraction of the shipped v1.9e CIA -- not an old _merge tree.
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    print('fresh extraction of shipped v1.9e CIA:', fresh0)

    # placecard arc base check (same as the first v1.9f build)
    base_arc_sha = RC.sha256_file(os.path.join(fresh0, 'archive', 'UI_cmn_jpn.arc'))
    EXPECT_BASE_ARC_SHA = 'fcad26c8cab9e1d21db175917001da86fa7c1a9e01c9ec3049f851d92498c36c'
    assert base_arc_sha == EXPECT_BASE_ARC_SHA, (
        'shipped v1.9e archive/UI_cmn_jpn.arc does not match the base the v19f arc was built from: %s' % base_arc_sha)
    print('shipped v1.9e archive/UI_cmn_jpn.arc matches the base the v19f arc was built from:', base_arc_sha)

    # rev5: extra_jpn.arc base check -- shipped v1.9e must still carry the
    # untouched original (rev1-rev4 never modified it).
    base_extra_sha = RC.sha256_file(os.path.join(fresh0, 'archive', 'extra_jpn.arc'))
    assert base_extra_sha == EXPECT_BASE_EXTRA_SHA, (
        'shipped v1.9e archive/extra_jpn.arc does not match the base the DLC heading fix was built from: %s' % base_extra_sha)
    print('shipped v1.9e archive/extra_jpn.arc matches the base the DLC heading fix was built from:', base_extra_sha)

    # widget-sweep fix files: the SHIPPED v1.9e copy of each target must equal
    # the base the fix was built from -- proves nothing from v1.9e is lost.
    for n in FIX_FILES:
        base_sha = RC.sha256_file(os.path.join(fresh0, n.replace('/', os.sep)))
        assert base_sha == EXPECT_BASE_SHA[n], (
            'shipped v1.9e %s does not match the src/ base the widget-sweep fix was built from: %s' % (n, base_sha))
        print('shipped v1.9e %s matches the widget-sweep fix base: %s' % (n, base_sha))

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)

    # replace only the named files; every target path must already exist.
    for n in REPL_FILES:
        target = os.path.join(WORK, n.replace('/', os.sep))
        assert os.path.isfile(target), 'target path missing in v1.9e romfs (would be a NEW file): %s' % target
        shutil.copyfile(src_path(n), target)
    print('replaced %d files (all target paths pre-existed): %s' % (len(REPL_FILES), REPL_FILES))

    import subprocess
    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        STAMPED, OUT, '3.3.8', '0=%s' % WORK], capture_output=True, text=True)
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

    # exheader must be byte-identical between shell and built CIA
    exh_shell = shell_c.contents[0][0x200:0x600]
    exh_out = out_c.contents[0][0x200:0x600]
    print('exheader identical shell->built:', exh_shell == exh_out)
    assert exh_shell == exh_out, 'exheader changed'

    shell_ids = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    out_ids = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id  shell 0x%016X  built 0x%016X  match %s' % (shell_ids[0], out_ids[0], shell_ids[0] == out_ids[0]))
    print('content count  shell %d  built %d  match %s' % (shell_ids[1], out_ids[1], shell_ids[1] == out_ids[1]))
    print('content indexes  shell %s  built %s  match %s' % (shell_ids[2], out_ids[2], shell_ids[2] == out_ids[2]))
    assert shell_ids == out_ids

    # romfs vs the WORK input tree, file for file
    _, extracted = RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    diffs, missing_a, missing_b, na, nb = RC.tree_diff(WORK, tree0)
    print('romfs vs WORK input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the SHIPPED v1.9e CIA: only the named files may differ, nothing new, nothing missing.
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    print('vs shipped v1.9e (f51b281a): %d files differ (expect exactly %d), %d extra (expect 0), '
          '%d missing (expect 0)' % (len(d2), len(EXPECT_DIFF), len(ma2), len(mb2)))
    print('  differing files: %s' % sorted(d2))
    assert sorted(d2) == EXPECT_DIFF, 'unexpected romfs differences vs the shipped v1.9e CIA'
    assert not ma2, 'extra-in-built files found: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # each built file must equal its input file exactly
    for n in REPL_FILES:
        built_sha = RC.sha256_file(os.path.join(tree0, n.replace('/', os.sep)))
        assert built_sha == input_sha[n], 'built %s does not match input (%s != %s)' % (n, built_sha, input_sha[n])
    print('all %d replaced files match their input files byte for byte' % len(REPL_FILES))

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   version %d.%d.%d, title screen will read %s' % (NEW_V + (STAMP_NEW.decode(),)))
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
