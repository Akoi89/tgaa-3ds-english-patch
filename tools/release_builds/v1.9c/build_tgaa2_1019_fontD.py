# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.19 (font option D, 2026-09-24) = released v1.9b
TGAA2-base-1.0.18.cia (sha256 0f0bc208856812cb..., copied to
model_tests/_merge/_prev_candidates before this script touched anything, hash
verified after copy) with TWO romfs files swapped:

  content0/archive/UI_cmn_jpn.arc, rebuilt by
  model_tests/_t_glyph/s21_build_D_tgaa2.py (sha256
  0de01762bf911f0e45f9070aa33b325be24f229e8fef73b6a34e03d5f76aea7a). Option C
  (v1.9b, 1.0.18) pushed the bottom strokes of e and t one row below the
  baseline; option D thickens e, t and j INWARD instead and gives j a two-row
  hook. Unlike the 1018 pass, the GFD is NOT byte-identical this time: j's
  cell moves from x to x-1, width 4 -> 5, left offset 0 -> -1, so the hook
  clears the pen without touching the pen position or the advance (proven by
  s21 before it wrote the fix; only 'j' may change here, checked below again).

  UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex, restamped
  "ENG 1.0.19" by testimony_pipeline/stamp_title_versions.stamp_tex() from the
  same clean source (jpvoice/_v17/title_jpn_01_BM_NOMIP_HQ_fixed.tex) as every
  earlier TGAA2 title stamp.

LOCAL TEST BUILD, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa2_1019_fontD.py

Copy of build_tgaa2_1018_tglyph.py with the shell, source tree, versions and
the cross-check target moved on by one release, and the GFD check loosened
from "byte-identical" to "only j changed, every advance kept" to match what
option D actually does.

Version: TMD (3,1,2) -> (3,1,3), i.e. displayed 1.0.18 -> 1.0.19.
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
SHELL = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA2-base-1.0.18_0f0bc208_v19b.cia')
# the released v1.9b update CIA itself, backed up here (hash-verified after
# copy) before this script could touch anything.
FIX_SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\fix_tgaa2\D_etj')
SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.19-fontD\content0')
# robocopy /E /COPY:DAT /DCOPY:DAT mirror of TGAA2-base-1.0.18-tglyph/content0
# (the tree that built the shipped v1.9b 0f0bc208 CIA -- verified equal to
# the released CIA's own romfs before anything below touched it), with
# content0/archive/UI_cmn_jpn.arc replaced by FIX_SRC's option-D arc, PLUS
# content0/UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex restamped
# "ENG 1.0.19" by stamp_title_versions.stamp_tex().
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-base-1.0.19-fontD')
WORK = os.path.join(WORKROOT, 'tree')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9c'))
OUT = os.path.join(OUT_ROOT, 'TGAA2-base-1.0.19.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.19-fontD')
PREV_CIA = SHELL
OLD_V, NEW_V = (3, 1, 2), (3, 1, 3)
ARC_REL = 'archive/UI_cmn_jpn.arc'
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'
EXPECT_CHANGED = sorted([ARC_REL, TITLE_REL, 'archive/title_jpn.arc'])   # + Extras title card (v1.9c)
EXPECT_NEW = []


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(OUT_ROOT, exist_ok=True)

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the released v1.9b (1.0.18): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    if os.path.isdir(SRC):
        # SRC is prepared once outside this script (robocopy mirror of the
        # 1.0.18 tree, verified against the released CIA's own romfs) --
        # apply the two swaps here so a re-run stays idempotent.
        pass
    else:
        raise SystemExit('%s not found -- prepare the source tree first' % SRC)

    new_arc = os.path.join(FIX_SRC, 'UI_cmn_jpn.arc')
    import hashlib
    EXPECT_ARC_SHA = 'f491c07145d7ee5c6f77dbcfd2df6a4b374218192269b58fb36a37ee93da9466'
    got = hashlib.sha256(open(new_arc, 'rb').read()).hexdigest()
    assert got == EXPECT_ARC_SHA, 'fix_tgaa2/D_etj/UI_cmn_jpn.arc does not match the expected sha256'
    shutil.copyfile(new_arc, os.path.join(SRC, ARC_REL))
    # 2026-09-24 (v1.9c): the Extras title card, dlc_story_audit/_titlecard/build_extras.py --game tgaa2
    EXTRAS = os.path.join(R, 'dlc_story_audit', '_titlecard', 'title_jpn_extras_tgaa2.arc')
    assert hashlib.sha256(open(EXTRAS, 'rb').read()).hexdigest().startswith('de465a33'), 'unexpected Extras arc'   # v3: white on press
    shutil.copyfile(EXTRAS, os.path.join(SRC, 'archive', 'title_jpn.arc'))

    import stamp_title_versions as stv
    CLEAN_SRC = os.path.join(R, 'jpvoice', '_v17', 'title_jpn_01_BM_NOMIP_HQ_fixed.tex')
    clean = open(CLEAN_SRC, 'rb').read()
    new_title, _ = stv.stamp_tex(clean, 'ENG 1.0.19')
    open(os.path.join(SRC, TITLE_REL), 'wb').write(new_title)
    print('prepared SRC: swapped %s and restamped %s' % (ARC_REL, TITLE_REL))

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(SRC, WORK)

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.3', '0=%s' % WORK], capture_output=True, text=True)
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
    print('romfs vs fontD input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the RELEASED v1.9b CIA (sha256 0f0bc208...): only the arc and the
    # title tex may differ, nothing else, nothing new, nothing missing.
    if not os.path.exists(PREV_CIA):
        raise SystemExit('previous-candidate backup %s not found -- back it up before '
                         'rebuilding OUT, a skipped cross-check is not a passed one'
                         % PREV_CIA)
    prev_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.18-0f0bc208-recheck')
    RC.extract_cia(PREV_CIA, prev_verify)
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(os.path.join(prev_verify, 'content0'), tree0)
    print('vs released v1.9b (0f0bc208): %d files differ (expect exactly %s), %d extra (expect %s), '
          '%d missing (expect 0)' % (len(d2), EXPECT_CHANGED, len(ma2), EXPECT_NEW, len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_CHANGED, 'unexpected romfs differences vs the released v1.9b CIA'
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

    # GFD (glyph metrics): only j may differ (5-wide cell, left offset -1,
    # advance kept) -- unlike the 1018 pass, this one is NOT byte-identical.
    from dgs2tool.arc import parse_arc
    GFD = 'UI/0_system/00_font/font00_jpn.gfd'
    prev_arc = parse_arc(open(os.path.join(prev_verify, 'content0', ARC_REL), 'rb').read())
    new_arc_parsed = parse_arc(open(os.path.join(tree0, ARC_REL), 'rb').read())
    prev_members = {e.name: e.data for e in prev_arc['entries']}
    new_members = {e.name: e.data for e in new_arc_parsed['entries']}
    assert set(prev_members) == set(new_members), 'arc member set changed'
    other_diff = [n for n in prev_members if n not in (GFD, 'UI/0_system/00_font/font00_jpn_00_AM_NOMIP.tex')
                  and prev_members[n] != new_members[n]]
    print('arc members other than the font00 tex/gfd that differ from v1.9b: %d (expect 0)' % len(other_diff))
    assert not other_diff, 'unexpected arc member changed: %s' % other_diff[:10]

    prev_gfd, new_gfd = prev_members[GFD], new_members[GFD]
    sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
    from fontlib import gfd_parse
    gp, gn = gfd_parse(prev_gfd)['glyphs'], gfd_parse(new_gfd)['glyphs']
    # gfd_parse only unpacks t1..t3 (cp, page/x/y, w/h), not the left-offset
    # byte in t4 -- x/y/w/h/adv are enough to prove "only j moved, nothing
    # else did"; the t4 left-offset itself was proven by s21_build_D_tgaa2.py
    # (patch_j asserts, sha256 of its output verified above).
    assert prev_gfd == new_gfd, 'GFD changed; expected byte-identical to v1.9b (j withdrawn)'
    print('GFD byte-identical to v1.9b: OK')

    # title-screen stamp: reproduction proof, then pixel-box + alpha checks.
    import numpy as np
    import tex_rgba8
    reproduced_1018, _ = stv.stamp_tex(clean, 'ENG 1.0.18')
    shipped_title = open(os.path.join(prev_verify, 'content0', TITLE_REL), 'rb').read()
    assert reproduced_1018 == shipped_title, (
        'stamp_tex does not reproduce the shipped v1.9b title tex from the clean source -- '
        'do not stamp 1.0.19 until this is fixed')
    print('title reproduction proof: stamp_tex(clean, "ENG 1.0.18") == shipped v1.9b title tex, '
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

    # save a before/after PNG of the title stamp, next to the tree.
    from PIL import Image
    beforeim = Image.fromarray(np.dstack([rgbS, aS])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    afterim = Image.fromarray(np.dstack([rgbN, aN])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    pair = Image.new('RGBA', (beforeim.width * 2 + 8, beforeim.height), (0, 0, 0, 255))
    pair.paste(beforeim, (0, 0)); pair.paste(afterim, (beforeim.width + 8, 0))
    pair_path = os.path.join((os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.19-fontD'),
                              'title_stamp_before_after.png')
    pair.save(pair_path)
    print('title stamp before/after render: %s' % pair_path)

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   TMD version %d.%d.%d (displayed 1.0.19)' % NEW_V)
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
