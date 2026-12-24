# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.18 (v1.9b, Tenth pass / t-glyph fix) = released v1.9a
(TGAA2-base-1.0.17.cia, sha256 956f644ae8a77acdd929ea8518116f92c7ce197d4edae0fcb768682e92739dd0)
with TWO romfs files swapped:

  content0/archive/UI_cmn_jpn.arc, rebuilt by
  model_tests/_t_glyph/s12_fix_thicken_tgaa2.py (the TGAA2 twin of s11's
  option C): thickens the one-row horizontal strokes of lowercase t and e
  only in font00's Latin atlas page (2 glyphs / 14 px). TGAA2's base font00
  atlas (sha 9fe671f5...) is a DIFFERENT texture from TGAA1's (sha
  75c7b86d...) but carries the same 94 Latin bitmaps byte for byte (verified
  separately); t and e sit at (x774,y1,6x23) and (x646,y1,8x23) here, one row
  lower than TGAA1's (x774,y0)/(x646,y0) -- s12 reads these from THIS game's
  own GFD, never TGAA1's coordinates. GFD metrics stay untouched.

  content0/UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex, restamped
  "ENG 1.0.18" (the title screen's
  version is a painted texture, not code, and the 1.0.18 tree still said
  "ENG 1.0.17"). `testimony_pipeline/stamp_title_versions.stamp_tex()`, the
  same mechanism `restamp_1017.py` used for the 1.0.16->1.0.17 stamp,
  reproduces the shipped 1.0.17 tex byte for byte from the same clean source
  (jpvoice/_v17/title_jpn_01_BM_NOMIP_HQ_fixed.tex) -- no anchor or font
  problem here, unlike the DLC banner. See BUILD_SCRIPT_EDITS_20260923.md
  for the full proof and pixel counts.

LOCAL STAGING, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa2_1018_tglyph.py

Copy of build_tgaa2_1017_merged.py. That script's version bump (1.0.16 ->
1.0.17, TMD (3,1,0) -> (3,1,1)) touched ONLY the TMD version field via
build.py's <maj.min.mic> argument -- there is no ".code" literal stamp for
TGAA2's displayed version the way TGAA1 has "ENG x.x.x" (confirmed: that
script never calls a stamp_ncch()/patch_code_string step, unlike every TGAA1
merge/resplit/tglyph script; per review the TGAA2 ExeFS is byte-identical
between the 1.0.16 shell and the 1.0.17 build). This script uses the exact
same TMD-only mechanism: SHELL is the released v1.9a CIA, used directly (no
stamp step), and build.py's version argument alone sets the new TMD version.
The TMD micro field is 4 bits (0-15); 1.0.(16+micro) is the pattern observed
across 1.0.16->TMD(3,1,0) and 1.0.17->TMD(3,1,1), so 1.0.18 -> TMD(3,1,2).

Version: TMD (3,1,1) -> (3,1,2), i.e. displayed 1.0.17 -> 1.0.18. No .code
stamp (TGAA2 base has none); the title-screen texture IS touched this pass,
unlike the first cut of this script (which left it at "ENG 1.0.17" -- fixed
here on 2026-09-24).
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
SHELL = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA2-base-1.0.17_956f644a_v19a.cia')
# the released v1.9a update CIA itself, backed up here before this script
# could touch anything (hash-verified after copy).
SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.18-tglyph\content0')
# robocopy /E /COPY:DAT /DCOPY:DAT mirror of TGAA2-base-1.0.17-chant/content0
# (the tree that built the shipped v1.9a 956f644a CIA) with
# content0/archive/UI_cmn_jpn.arc replaced by the option-C t/e-thicken arc
# (model_tests/_t_glyph/fix_tgaa2/C_t_e_only/UI_cmn_jpn.arc), PLUS
# content0/UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex restamped
# "ENG 1.0.18" by stamp_title_versions.stamp_tex().
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-base-1.0.18-tglyph')
WORK = os.path.join(WORKROOT, 'tree')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9b'))
OUT = os.path.join(OUT_ROOT, 'TGAA2-base-1.0.18.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.18-tglyph')
PREV_CIA = SHELL
OLD_V, NEW_V = (3, 1, 1), (3, 1, 2)
ARC_REL = 'archive/UI_cmn_jpn.arc'
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'
EXPECT_CHANGED = sorted([ARC_REL, TITLE_REL])
EXPECT_NEW = []


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(OUT_ROOT, exist_ok=True)

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the released v1.9a (1.0.17): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(SRC, WORK)

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.2', '0=%s' % WORK], capture_output=True, text=True)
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
    print('romfs vs tglyph input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the RELEASED v1.9a CIA (sha256 956f644a...): only the one arc may
    # differ, nothing else, nothing new, nothing missing.
    if not os.path.exists(PREV_CIA):
        raise SystemExit('previous-candidate backup %s not found -- back it up before '
                         'rebuilding OUT, a skipped cross-check is not a passed one'
                         % PREV_CIA)
    prev_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.17-956f644a-recheck')
    RC.extract_cia(PREV_CIA, prev_verify)
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(os.path.join(prev_verify, 'content0'), tree0)
    print('vs released v1.9a (956f644a): %d files differ (expect exactly %s), %d extra (expect %s), '
          '%d missing (expect 0)' % (len(d2), EXPECT_CHANGED, len(ma2), EXPECT_NEW, len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_CHANGED, 'unexpected romfs differences vs the released v1.9a CIA'
    assert sorted(ma2) == EXPECT_NEW, 'extra-in-built files do not match expected: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # stream strict check (same Capcom ref as every TGAA2 base build) -- this
    # pass touches no audio, still run to prove nothing moved.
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

    # GFD (glyph metrics) must be byte-identical -- only the .tex atlas changed.
    from dgs2tool.arc import parse_arc
    GFD = 'UI/0_system/00_font/font00_jpn.gfd'
    prev_arc = parse_arc(open(os.path.join(prev_verify, 'content0', ARC_REL), 'rb').read())
    new_arc = parse_arc(open(os.path.join(tree0, ARC_REL), 'rb').read())
    import hashlib
    prev_gfd = [e.data for e in prev_arc['entries'] if e.name == GFD][0]
    new_gfd = [e.data for e in new_arc['entries'] if e.name == GFD][0]
    assert prev_gfd == new_gfd, 'GFD metrics changed -- expected byte-identical'
    print('GFD (%s) byte-identical to v1.9a: OK (sha256 %s)' % (GFD, hashlib.sha256(new_gfd).hexdigest()[:16]))

    # title-screen stamp: reproduction proof, then pixel-box + alpha checks.
    import numpy as np
    import stamp_title_versions as stv
    import tex_rgba8
    CLEAN_SRC = os.path.join(R, 'jpvoice', '_v17', 'title_jpn_01_BM_NOMIP_HQ_fixed.tex')
    clean = open(CLEAN_SRC, 'rb').read()
    reproduced_1017, _ = stv.stamp_tex(clean, 'ENG 1.0.17')
    shipped_title = open(os.path.join(prev_verify, 'content0', TITLE_REL), 'rb').read()
    assert reproduced_1017 == shipped_title, (
        'stamp_tex does not reproduce the shipped v1.9a title tex from the clean source -- '
        'do not stamp 1.0.18 until this is fixed')
    print('title reproduction proof: stamp_tex(clean, "ENG 1.0.17") == shipped v1.9a title tex, '
          '%d bytes, 0 differ' % len(shipped_title))

    built_title = open(os.path.join(tree0, TITLE_REL), 'rb').read()
    rgbS, aS = tex_rgba8.decode_rgba8(shipped_title)
    rgbN, aN = tex_rgba8.decode_rgba8(built_title)
    d_rgb = np.abs(rgbS.astype(int) - rgbN.astype(int)).max(axis=2)
    d_a = np.abs(aS.astype(int) - aN.astype(int))
    diffmask = (d_rgb > 0) | (d_a > 0)
    ys, xs = np.nonzero(diffmask)
    x0, y0, x1, y1 = stv.STAMP_REGION
    mask_in = np.zeros(diffmask.shape, bool); mask_in[y0:y1, x0:x1] = True
    outside = int((diffmask & ~mask_in).sum())
    print('title pixel diff: %d changed, bbox x%d-%d y%d-%d, %d outside the stamp region %s'
          % (int(diffmask.sum()), xs.min(), xs.max(), ys.min(), ys.max(), outside, stv.STAMP_REGION))
    assert outside == 0, 'title stamp changed pixels outside the stamp region'
    zero_alpha_outside_changed = int(((aS == 0) & ~mask_in & diffmask).sum())
    print('pixels with alpha 0 OUTSIDE the stamp region that changed: %d (expect 0)' % zero_alpha_outside_changed)
    assert zero_alpha_outside_changed == 0, 'stamp touched a transparent pixel outside its own region'

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   TMD version %d.%d.%d (displayed 1.0.18)' % NEW_V)
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
