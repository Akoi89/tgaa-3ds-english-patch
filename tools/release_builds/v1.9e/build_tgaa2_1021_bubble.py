# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.21 (speech-bubble line-wrap fix, v1.9e, 2026-09-26) =
shipped v1.9d TGAA2-base-1.0.20.cia (sha256 020c1a5d941beca930704cea9e4189
f0bd327c8e2883cb61bbdf7808602471a1) with 30 romfs script files REPLACED in
place (no new files, no removed files), plus the title stamp:

  romfs script/_output/*.gmd, 30 of them, listed in GMD_FILES below, each
  taken from model_tests/_bubble/out/TGAA2/script/_output/. These are the
  finished, emulator-checked re-wraps so no bubble line runs past the
  bottom-screen bubble. sha256 of every input file is asserted below and
  printed in full in the build log.

  UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex, restamped "ENG
  1.0.21" by testimony_pipeline/stamp_title_versions.stamp_tex() from the
  same clean source (jpvoice/_v17/title_jpn_01_BM_NOMIP_HQ_fixed.tex) as
  every earlier TGAA2 title stamp. This build's own reproduction proof
  confirms stamp_tex(clean, "ENG 1.0.20") reproduces the shipped v1.9d
  title tex byte for byte before stamping 1.0.21.

TGAA2's version display is a painted texture, not a .code string, so no
ExeFS/.code changes are made here (checked below: outside-romfs bytes must
be identical between shell and built CIA except the header size fields).

Starts from a FRESH extraction of the shipped v1.9d CIA (not a robocopied
tree): extracted straight into
model_tests/_rebuild/TGAA2-base-1.0.21-bubble/fresh/, copied once into the
work tree, and only the 30 gmds + the title tex are changed there. Every
gmd target path is asserted to already exist in that fresh v1.9d tree
before being overwritten (replacement only).

TMD version: TMD micro = displayed micro - 16, the pattern used since 1.0.16
(1.0.20 -> TMD (3,1,4)); 1.0.21 -> TMD (3, 1, 5), still inside the 4-bit
micro field's 0-15 range.

LOCAL TEST BUILD, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa2_1021_bubble.py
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

MU = 0x200
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.20.cia')
EXPECT_SHELL_SHA = '020c1a5d941beca930704cea9e4189f0bd327c8e2883cb61bbdf7808602471a1'
SRC_DIR = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_bubble\out\TGAA2\script\_output')
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-base-1.0.21-bubble')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9e'))
OUT = os.path.join(OUT_ROOT, 'TGAA2-base-1.0.21.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.21-bubble')
OLD_V, NEW_V = (3, 1, 4), (3, 1, 5)
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'

GMD_FILES = sorted([
    '_macro00_jpn.gmd', '_macro01_jpn.gmd', '_macro02_jpn.gmd', '_macro03_jpn.gmd', '_macro04_jpn.gmd',
    '_sce00_c003_0010_jpn.gmd', '_sce00_c006_0050_jpn.gmd', '_sce00_evidence_jpn.gmd',
    '_sce01_c002_0050_jpn.gmd', '_sce01_c002_0060_jpn.gmd', '_sce01_c104_0030_jpn.gmd',
    '_sce01_c104_0040_jpn.gmd', '_sce01_evidence_jpn.gmd', '_sce02_bg0304_1_check_jpn.gmd',
    '_sce02_c003_0070_jpn.gmd', '_sce02_c003_0080_jpn.gmd', '_sce02_c202_0080_jpn.gmd',
    '_sce02_c202_0085_jpn.gmd', '_sce02_c202_0100_jpn.gmd', '_sce02_evidence_jpn.gmd',
    '_sce03_c203_0030_jpn.gmd', '_sce03_c203_0040_jpn.gmd', '_sce03_evidence_jpn.gmd',
    '_sce04_c102_0030_jpn.gmd', '_sce04_c104_0050_jpn.gmd', '_sce04_c104_0060_jpn.gmd',
    '_sce04_c104_0070_jpn.gmd', '_sce04_c104_0080_jpn.gmd', '_sce04_c104_0090_jpn.gmd',
    '_sce04_evidence_jpn.gmd',
])
assert len(GMD_FILES) == 30
GMD_REL = ['script/_output/%s' % n for n in GMD_FILES]
EXPECT_CHANGED = sorted(GMD_REL + [TITLE_REL])
EXPECT_NEW = []
WORK_PNG = (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9e_work\tgaa2_stamp_1021.png')


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(OUT_ROOT, exist_ok=True)
    os.makedirs(os.path.dirname(WORK_PNG), exist_ok=True)

    got_shell_sha = RC.sha256_file(SHELL)
    assert got_shell_sha == EXPECT_SHELL_SHA, 'shipped v1.9d TGAA2 shell does not match the expected sha256: %s' % got_shell_sha
    print('shell sha256 OK')

    print('input gmd sha256:')
    input_sha = {}
    for n in GMD_FILES:
        p = os.path.join(SRC_DIR, n)
        h = RC.sha256_file(p)
        input_sha[n] = h
        print('  %-32s %s  %d bytes' % (n, h, os.path.getsize(p)))

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, 'shell is not the shipped v1.9d (1.0.20): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    # FRESH extraction of the shipped v1.9d CIA -- not an old _merge tree.
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    print('fresh extraction of shipped v1.9d CIA:', fresh0)

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)

    # replace only the 30 named script gmds; every target path must already exist.
    for n in GMD_FILES:
        target = os.path.join(WORK, 'script', '_output', n)
        assert os.path.isfile(target), 'target path missing in v1.9d romfs (would be a NEW file): %s' % target
        shutil.copyfile(os.path.join(SRC_DIR, n), target)
    print('replaced %d gmd files under script/_output/ (all target paths pre-existed)' % len(GMD_FILES))

    # restamp the title texture "ENG 1.0.21"
    import stamp_title_versions as stv
    CLEAN_SRC = os.path.join(R, 'jpvoice', '_v17', 'title_jpn_01_BM_NOMIP_HQ_fixed.tex')
    clean = open(CLEAN_SRC, 'rb').read()

    # reproduction proof: stamp_tex(clean, "ENG 1.0.20") must reproduce the
    # shipped v1.9d title tex byte for byte before stamping 1.0.21.
    shipped_title = open(os.path.join(fresh0, TITLE_REL), 'rb').read()
    reproduced_1020, _ = stv.stamp_tex(clean, 'ENG 1.0.20')
    assert reproduced_1020 == shipped_title, (
        'stamp_tex does not reproduce the shipped v1.9d title tex from the clean source -- '
        'do not stamp 1.0.21 until this is fixed')
    print('title reproduction proof: stamp_tex(clean, "ENG 1.0.20") == shipped v1.9d title tex, '
          '%d bytes, 0 differ' % len(shipped_title))

    new_title, _ = stv.stamp_tex(clean, 'ENG 1.0.21')
    open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)
    print('prepared WORK: swapped %d gmds and restamped %s' % (len(GMD_FILES), TITLE_REL))

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.5', '0=%s' % WORK], capture_output=True, text=True)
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

    # vs the SHIPPED v1.9d CIA: only the 30 gmds and the title tex may differ,
    # nothing new, nothing missing.
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    print('vs shipped v1.9d (020c1a5d): %d files differ (expect exactly %d), %d extra (expect %s), '
          '%d missing (expect 0)' % (len(d2), len(EXPECT_CHANGED), len(ma2), EXPECT_NEW, len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_CHANGED, 'unexpected romfs differences vs the shipped v1.9d CIA'
    assert sorted(ma2) == EXPECT_NEW, 'extra-in-built files do not match expected: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # each built gmd must equal its input file exactly
    for n in GMD_FILES:
        built_sha = RC.sha256_file(os.path.join(tree0, 'script', '_output', n))
        assert built_sha == input_sha[n], 'built gmd %s does not match input (%s != %s)' % (n, built_sha, input_sha[n])
    print('all %d built gmds match their input files byte for byte' % len(GMD_FILES))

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
    print('   TMD version %d.%d.%d (displayed 1.0.21)' % NEW_V)
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
