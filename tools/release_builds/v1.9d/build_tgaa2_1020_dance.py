# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.20 (Dance of Deduction note-card font fix, v1.9d, 2026-09-25) =
shipped v1.9c TGAA2-base-1.0.19.cia (sha256 bacef22241cab7fa7b8a0adeca52db
39910f507bfe123ecb4e4e8bc3f465d575) with TWO romfs files swapped:

  content0/archive/UI_cmn_jpn.arc, replaced by the chosen option C
  arc (model_tests/_dancefont/out/TGAA2/C_fit_engine/UI_cmn_jpn.arc, sha256
  b1b6b34d82c83faca735c9a462bb47ec988eee0e7fec9b0bc1bb6eade9128852). Only the
  5 font_tag members (Dance of Deduction note-card font) differ from the
  shipped arc; every other member is byte-identical (checked below).

  UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex, restamped "ENG 1.0.20"
  by testimony_pipeline/stamp_title_versions.stamp_tex() from the same clean
  source (jpvoice/_v17/title_jpn_01_BM_NOMIP_HQ_fixed.tex) as every earlier
  TGAA2 title stamp. This build's own reproduction proof confirms
  stamp_tex(clean, "ENG 1.0.19") reproduces the shipped v1.9c title tex byte
  for byte before stamping 1.0.20.

TGAA2's version display is a painted texture, not a .code string, so no
ExeFS/.code changes are made here (checked below: outside-romfs bytes must
be identical between shell and built CIA except the header size fields).

Unlike the fontD builders this one starts from a FRESH extraction of the
shipped v1.9c CIA (not a robocopied _merge tree): the shipped CIA is
extracted straight into model_tests/_rebuild/TGAA2-base-1.0.20-dance/fresh/,
copied once into the work tree, and only the two files are swapped there.

TMD version: the pattern observed across every TGAA2 build since 1.0.16 is
TMD micro = displayed micro - 16 (1.0.16->TMD(3,1,0), 1.0.17->(3,1,1),
1.0.18->(3,1,2), 1.0.19->(3,1,3)); 1.0.20 -> TMD (3, 1, 4), still inside the
4-bit micro field's 0-15 range.

LOCAL TEST BUILD, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa2_1020_dance.py
"""
import os
import shutil
import struct
import subprocess
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402
from dgs2tool.arc import parse_arc                      # noqa: E402

MU = 0x200
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.19.cia')
EXPECT_SHELL_SHA = 'bacef22241cab7fa7b8a0adeca52db39910f507bfe123ecb4e4e8bc3f465d575'
DANCE_ARC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_dancefont\out\TGAA2\C_fit_engine\UI_cmn_jpn.arc')
EXPECT_ARC_SHA = 'b1b6b34d82c83faca735c9a462bb47ec988eee0e7fec9b0bc1bb6eade9128852'
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-base-1.0.20-dance')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9d'))
OUT = os.path.join(OUT_ROOT, 'TGAA2-base-1.0.20.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.20-dance')
PREV_CIA = SHELL
OLD_V, NEW_V = (3, 1, 3), (3, 1, 4)
ARC_REL = 'archive/UI_cmn_jpn.arc'
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'
EXPECT_CHANGED = sorted([ARC_REL, TITLE_REL])
EXPECT_NEW = []
FONT_TAG_MEMBERS = sorted([
    'UI/0_system/00_font/together/font_tag_topic01_jpn.gfd',
    'UI/0_system/00_font/together/font_tag_topic01_jpn_00_AM_NOMIP.tex',
    'UI/0_system/00_font/together/font_tag_conc01_jpn.gfd',
    'UI/0_system/00_font/together/font_tag_conc01_jpn_00_AM_NOMIP.tex',
    'UI/0_system/00_font/together/font_tag_conc01_jpn_01_AM_NOMIP.tex',
])
WORK_PNG = (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9d_work\tgaa2_stamp_1020.png')


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(OUT_ROOT, exist_ok=True)
    os.makedirs(os.path.dirname(WORK_PNG), exist_ok=True)

    got_shell_sha = RC.sha256_file(SHELL)
    assert got_shell_sha == EXPECT_SHELL_SHA, 'shipped v1.9c TGAA2 shell does not match the expected sha256: %s' % got_shell_sha
    got_arc_sha = RC.sha256_file(DANCE_ARC)
    assert got_arc_sha == EXPECT_ARC_SHA, 'approved dance-font arc does not match the expected sha256: %s' % got_arc_sha
    print('shell sha256 OK, dance arc sha256 OK')

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the shipped v1.9c (1.0.19): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    # FRESH extraction of the shipped v1.9c CIA -- not an old _merge tree.
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    print('fresh extraction of shipped v1.9c CIA:', fresh0)

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)

    # swap in the approved arc, and prove only the 5 font_tag members changed
    old_arc = parse_arc(open(os.path.join(WORK, ARC_REL), 'rb').read())
    new_arc = parse_arc(open(DANCE_ARC, 'rb').read())
    om = {e.name: e.data for e in old_arc['entries']}
    nm = {e.name: e.data for e in new_arc['entries']}
    assert set(om) == set(nm), 'arc member set changed: %s' % (set(om) ^ set(nm))
    arc_diff = sorted(n for n in om if om[n] != nm[n])
    print('archive/UI_cmn_jpn.arc members that differ from v1.9c: %d (expect exactly %s)' % (len(arc_diff), FONT_TAG_MEMBERS))
    assert arc_diff == FONT_TAG_MEMBERS, 'unexpected arc member set changed: %s' % arc_diff
    shutil.copyfile(DANCE_ARC, os.path.join(WORK, ARC_REL))

    # restamp the title texture "ENG 1.0.20"
    import stamp_title_versions as stv
    CLEAN_SRC = os.path.join(R, 'jpvoice', '_v17', 'title_jpn_01_BM_NOMIP_HQ_fixed.tex')
    clean = open(CLEAN_SRC, 'rb').read()

    # reproduction proof: stamp_tex(clean, "ENG 1.0.19") must reproduce the
    # shipped v1.9c title tex byte for byte before stamping 1.0.20.
    shipped_title = open(os.path.join(fresh0, TITLE_REL), 'rb').read()
    reproduced_1019, _ = stv.stamp_tex(clean, 'ENG 1.0.19')
    assert reproduced_1019 == shipped_title, (
        'stamp_tex does not reproduce the shipped v1.9c title tex from the clean source -- '
        'do not stamp 1.0.20 until this is fixed')
    print('title reproduction proof: stamp_tex(clean, "ENG 1.0.19") == shipped v1.9c title tex, '
          '%d bytes, 0 differ' % len(shipped_title))

    new_title, _ = stv.stamp_tex(clean, 'ENG 1.0.20')
    open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)
    print('prepared WORK: swapped %s and restamped %s' % (ARC_REL, TITLE_REL))

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.4', '0=%s' % WORK], capture_output=True, text=True)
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
    assert not unexpected, 'unexpected header bytes changed by the splice (this build makes no ExeFS/.code changes)'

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

    _, extracted = RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    diffs, missing_a, missing_b, na, nb = RC.tree_diff(WORK, tree0)
    print('romfs vs WORK input tree: %d files (input) vs %d files (built), %d differ, %d missing-in-built, %d extra-in-built'
          % (na, nb, len(diffs), len(missing_a), len(missing_b)))
    assert not diffs and not missing_a and not missing_b, (diffs[:10], missing_a[:10], missing_b[:10])

    # vs the SHIPPED v1.9c CIA (sha256 bacef222...): only the arc and the
    # title tex may differ, nothing else, nothing new, nothing missing.
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    print('vs shipped v1.9c (bacef222): %d files differ (expect exactly %s), %d extra (expect %s), '
          '%d missing (expect 0)' % (len(d2), EXPECT_CHANGED, len(ma2), EXPECT_NEW, len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_CHANGED, 'unexpected romfs differences vs the shipped v1.9c CIA'
    assert sorted(ma2) == EXPECT_NEW, 'extra-in-built files do not match expected: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    built_arc_sha = RC.sha256_file(os.path.join(tree0, ARC_REL))
    print('built arc sha256:', built_arc_sha, 'match approved:', built_arc_sha == EXPECT_ARC_SHA)
    assert built_arc_sha == EXPECT_ARC_SHA

    # title-screen stamp: pixel-box + alpha checks, render before/after PNG.
    import numpy as np
    import tex_rgba8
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

    # save a before/after PNG of the title stamp
    from PIL import Image
    beforeim = Image.fromarray(np.dstack([rgbS, aS])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    afterim = Image.fromarray(np.dstack([rgbN, aN])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    pair = Image.new('RGBA', (beforeim.width * 2 + 8, beforeim.height), (0, 0, 0, 255))
    pair.paste(beforeim, (0, 0)); pair.paste(afterim, (beforeim.width + 8, 0))
    pair.save(WORK_PNG)
    print('title stamp before/after render: %s' % WORK_PNG)

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   TMD version %d.%d.%d (displayed 1.0.20)' % NEW_V)
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
