# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.22 FINAL build (v1.9f full fix set, 2026-09-26) =
shipped v1.9e TGAA2-base-1.0.21.cia (sha256 d8f419bf8b503b1757d73c91c28c6b0
f8784c337a2327a77703f850bbf61c8bb) with EIGHT romfs files REPLACED in place
(no new files, no removed files), plus the title stamp.

Extends build_tgaa2_1022_placecard.py (the first v1.9f build, placard/
explain-content only) with the widget-sweep W01/W01b/W27 rewrap fixes from
`model_tests/_widgetsweep/fix/TGAA2/`:

  Placecard pass (unchanged from the first v1.9f build):
    msg/explain_content_jpn.gmd, from
      <TGAA_WORK>/model_tests/_placecard/v19f/TGAA2/msg/explain_content_jpn.gmd
    archive/UI_cmn_jpn.arc, from (rev4, supersedes _placecard/v19f/TGAA2/archive/)
      <TGAA_WORK>/model_tests/_capT/out/TGAA2_LS/UI_cmn_jpn.arc: the placecard arc + font00 T/V/W advance -1 + file.gui m_name_jpn LetterSpace -1 -> 0 (rev4)

  Widget-sweep pass (NEW in this build), from
  <TGAA_WORK>/model_tests/_widgetsweep/fix/TGAA2/c00/:
    archive/msg_cmn_jpn.arc (W27 document-body rewraps, 5 txtcut gmds inside)
    msg/explain_support_jpn.gmd (approved shortening, entry 32 line 1)
    script/_output/_sce01_c002_0050_jpn.gmd (L_0_SEARCH_PRESENT_0 rewrap)
    script/_output/_sce02_c202_0060_jpn.gmd (W01b inverted-furniture rewrap)
    script/_output/_sce02_c202_0080_jpn.gmd (L_0_SEARCH_NO_1 rewrap +
      L_1_SEARCH_NO_1 page-split + W01b inverted-furniture rewrap)
    script/_output/_sce02_c303_0020_jpn.gmd (L_EXAM_02_MSG rewrap)
    script/_output/_sce03_c103_0000_jpn.gmd (L_START rewrap)
    script/_output/_sce03_c203_0040_jpn.gmd (FONT-2 rewrap, reinstated
      pass-3-fonts)

Every fix/ file was built from `model_tests/_widgetsweep/src/`, which equals
shipped v1.9e except the two placecard files above. This script asserts the
SHIPPED v1.9e copy (fresh extraction) of every widget-sweep target file is
byte-identical to its recorded EXPECT_BASE_SHA (the src/ baseline the fix was
built from), so nothing from v1.9e is lost by the replacement.

TGAA2's version display is a painted texture, not a .code string, so no
ExeFS/.code changes are made here (checked below: outside-romfs bytes must
be identical between shell and built CIA except the header size fields).

Starts from a FRESH extraction of the shipped v1.9e CIA (not a robocopied
tree): extracted into
model_tests/_rebuild/TGAA2-base-1.0.22-final/fresh/, copied once into the
work tree, and only the 8 romfs files + the title tex are changed there.
Every target path is asserted to already exist in that fresh v1.9e tree
before being overwritten (replacement only).

TMD version: (3, 1, 5) -> (3, 1, 6), same displayed/TMD number as the first
v1.9f build (this is a rebuild of the same version with more fixes, not a
new version).

LOCAL TEST BUILD, NOT A RELEASE.

    python -B testimony_pipeline/build_tgaa2_1022_final.py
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
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.21.cia')
EXPECT_SHELL_SHA = 'd8f419bf8b503b1757d73c91c28c6b0f8784c337a2327a77703f850bbf61c8bb'
PLACECARD_DIR = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_placecard\v19f\TGAA2')
FIX_DIR = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_widgetsweep\fix\TGAA2\c00')
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-base-1.0.22-final')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9f'))
OUT = os.path.join(OUT_ROOT, 'TGAA2-base-1.0.22.cia')
VERIFY = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-base-1.0.22-final')
OLD_V, NEW_V = (3, 1, 5), (3, 1, 6)
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'

PLACECARD_FILES = ['msg/explain_content_jpn.gmd', 'archive/UI_cmn_jpn.arc']
FIX_FILES = [
    'archive/msg_cmn_jpn.arc',
    'msg/explain_support_jpn.gmd',
    'script/_output/_sce01_c002_0050_jpn.gmd',
    'script/_output/_sce02_c202_0060_jpn.gmd',
    'script/_output/_sce02_c202_0080_jpn.gmd',
    'script/_output/_sce02_c303_0020_jpn.gmd',
    'script/_output/_sce03_c103_0000_jpn.gmd',
    'script/_output/_sce03_c203_0040_jpn.gmd',
]
REPL_FILES = PLACECARD_FILES + FIX_FILES
REPL_SRC = {n: PLACECARD_DIR for n in PLACECARD_FILES}
REPL_SRC.update({n: FIX_DIR for n in FIX_FILES})
# rev4: UI_cmn_jpn.arc now comes from the LetterSpace + font00 T/V/W -1 pass,
# not the original placecard arc directory. That source dir holds the file
# flat (no archive/ subfolder), so it is joined directly rather than via REPL_SRC.
UI_CMN_SRC_FILE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_capT\out\TGAA2_LS\UI_cmn_jpn.arc')

EXPECT_INPUT_SHA = {
    'msg/explain_content_jpn.gmd': '28135e6a068237a3c90429a233be1be9abca1701befd093d690f6088b4b703f8',
    'archive/UI_cmn_jpn.arc': 'f511a3b468bbfa8ea20318c876f79d8c1b98c7188fa08c5cb0aaf74281cc8081',
    'archive/msg_cmn_jpn.arc': 'f1a44668b7f576cb982fd80fdf9f0aeb56786af2bd68a514f7833ce03e786ef3',
    'msg/explain_support_jpn.gmd': '42656679fcfc3a300ad2f0ccc437989a773b8f3e3dc19ddb7f67e1c42ec1b909',
    'script/_output/_sce01_c002_0050_jpn.gmd': 'f7ad3ace62cc9b0a887ef981ac581092955a03b1a6c91e7543f127c8c36a8b40',
    'script/_output/_sce02_c202_0060_jpn.gmd': '267e9e377eefccd893ec7a1397e54ad02765827147a9dc064b0cef67644655ab',
    'script/_output/_sce02_c202_0080_jpn.gmd': 'b650ba1100c4d68cb70e98520add3528105188e23b223209c591e73442227c87',
    'script/_output/_sce02_c303_0020_jpn.gmd': '442d9d84b74ce9172fe8ab16151c7c8f0f609989b2696d22d0deb149540eda43',
    'script/_output/_sce03_c103_0000_jpn.gmd': '66e25de9a21064343f6719380402851e8e1659ba9ac4feb35fcdf0314cdf733b',
    'script/_output/_sce03_c203_0040_jpn.gmd': '8dd8579b106c2fef957065593adcccb1ab8d1cbcef9cac1b2576c7e3b8fb1d88',
}
# base sha the widget-sweep fix files were built FROM (== shipped v1.9e), so
# the pre-replacement content extracted fresh from the shell can be checked
# against it: proves nothing already in v1.9e is lost by the swap.
EXPECT_BASE_SHA = {
    'archive/msg_cmn_jpn.arc': '7561ddef4ace5e1e0e1544c44e39107004ce27abd57055ed5d1f69505330ec9a',
    'msg/explain_support_jpn.gmd': '53e55a0844a78fb325432538b8d81eb140c5bce1a1f8feb11750bcba07ca2be0',
    'script/_output/_sce01_c002_0050_jpn.gmd': 'a4f4369597a7c776f58a0751d60bf64690481f8315fabddc37b191d8d82e49fc',
    'script/_output/_sce02_c202_0060_jpn.gmd': '20a24e1666b35a41679de43518c897d108e5e9df23a8c23fd235f600d64ed1fb',
    'script/_output/_sce02_c202_0080_jpn.gmd': '4cee44124dfd30f021dc0233f1da66bb2751a19deec9ab25b477f8a71caedcbd',
    'script/_output/_sce02_c303_0020_jpn.gmd': 'f1c619d9c4efb451dd9369985020b049216d0ee486fffa2b98ee3026154bbe23',
    'script/_output/_sce03_c103_0000_jpn.gmd': '64a18672bc3cb5f69214b9bd518883adcc522d8ef106ecbd6de2ccbc405c96c6',
    'script/_output/_sce03_c203_0040_jpn.gmd': '5daf7b1c954b8bb20140acf9f14884d04fdf46aa8bf31e1ef230705b8fdc9839',
}
EXPECT_CHANGED = sorted(REPL_FILES + [TITLE_REL])
EXPECT_NEW = []
WORK_PNG = (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9f_work\tgaa2_stamp_1022.png')
WORK_PNG_4X = (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9f_work\tgaa2_stamp_1022_4x.png')


def src_path(n):
    if n == 'archive/UI_cmn_jpn.arc':
        return UI_CMN_SRC_FILE
    return os.path.join(REPL_SRC[n], n.replace('/', os.sep))


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(OUT_ROOT, exist_ok=True)
    os.makedirs(os.path.dirname(WORK_PNG), exist_ok=True)

    got_shell_sha = RC.sha256_file(SHELL)
    assert got_shell_sha == EXPECT_SHELL_SHA, 'shipped v1.9e TGAA2 shell does not match the expected sha256: %s' % got_shell_sha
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
    assert shell_c.version() == OLD_V, 'shell is not the shipped v1.9e (1.0.21): %r' % (shell_c.version(),)
    print('shell', os.path.basename(SHELL), 'version', shell_c.version(), 'contents', shell_c.count)

    # FRESH extraction of the shipped v1.9e CIA -- not an old _merge tree.
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    print('fresh extraction of shipped v1.9e CIA:', fresh0)

    # placecard arc base check (same as the first v1.9f build)
    base_arc_sha = RC.sha256_file(os.path.join(fresh0, 'archive', 'UI_cmn_jpn.arc'))
    EXPECT_BASE_ARC_SHA = 'b1b6b34d82c83faca735c9a462bb47ec988eee0e7fec9b0bc1bb6eade9128852'
    assert base_arc_sha == EXPECT_BASE_ARC_SHA, (
        'shipped v1.9e archive/UI_cmn_jpn.arc does not match the base the v19f arc was built from: %s' % base_arc_sha)
    print('shipped v1.9e archive/UI_cmn_jpn.arc matches the base the v19f arc was built from:', base_arc_sha)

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

    # restamp the title texture "ENG 1.0.22"
    import stamp_title_versions as stv
    CLEAN_SRC = os.path.join(R, 'jpvoice', '_v17', 'title_jpn_01_BM_NOMIP_HQ_fixed.tex')
    clean = open(CLEAN_SRC, 'rb').read()

    # reproduction proof: stamp_tex(clean, "ENG 1.0.21") must reproduce the
    # shipped v1.9e title tex byte for byte before stamping 1.0.22.
    shipped_title = open(os.path.join(fresh0, TITLE_REL), 'rb').read()
    reproduced_1021, _ = stv.stamp_tex(clean, 'ENG 1.0.21')
    assert reproduced_1021 == shipped_title, (
        'stamp_tex does not reproduce the shipped v1.9e title tex from the clean source -- '
        'do not stamp 1.0.22 until this is fixed')
    print('title reproduction proof: stamp_tex(clean, "ENG 1.0.21") == shipped v1.9e title tex, '
          '%d bytes, 0 differ' % len(shipped_title))

    new_title, _ = stv.stamp_tex(clean, 'ENG 1.0.22')
    open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)
    print('prepared WORK: swapped %d files and restamped %s' % (len(REPL_FILES), TITLE_REL))

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.6', '0=%s' % WORK], capture_output=True, text=True)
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

    # vs the SHIPPED v1.9e CIA: only the named files and the title tex may
    # differ, nothing new, nothing missing.
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    print('vs shipped v1.9e (d8f419bf): %d files differ (expect exactly %d), %d extra (expect %s), '
          '%d missing (expect 0)' % (len(d2), len(EXPECT_CHANGED), len(ma2), EXPECT_NEW, len(mb2)))
    print('  differing files: %s' % sorted(d2))
    print('  extra-in-built files: %s' % sorted(ma2))
    assert sorted(d2) == EXPECT_CHANGED, 'unexpected romfs differences vs the shipped v1.9e CIA'
    assert sorted(ma2) == EXPECT_NEW, 'extra-in-built files do not match expected: %s' % ma2
    assert not mb2, 'unexpected missing-in-built files: %s' % mb2

    # each built file must equal its input file exactly
    for n in REPL_FILES:
        built_sha = RC.sha256_file(os.path.join(tree0, n.replace('/', os.sep)))
        assert built_sha == input_sha[n], 'built %s does not match input (%s != %s)' % (n, built_sha, input_sha[n])
    print('all %d replaced files match their input files byte for byte' % len(REPL_FILES))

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

    # save a before/after PNG of the title stamp, and a 4x nearest-neighbour
    # upscale of the same pair for readability.
    from PIL import Image
    beforeim = Image.fromarray(np.dstack([rgbS, aS])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    afterim = Image.fromarray(np.dstack([rgbN, aN])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    pair = Image.new('RGBA', (beforeim.width * 2 + 8, beforeim.height), (0, 0, 0, 255))
    pair.paste(beforeim, (0, 0)); pair.paste(afterim, (beforeim.width + 8, 0))
    pair.save(WORK_PNG)
    print('title stamp before/after render: %s' % WORK_PNG)
    pair4x = pair.convert('RGB').resize((pair.width * 4, pair.height * 4), Image.NEAREST)
    pair4x.save(WORK_PNG_4X)
    print('title stamp before/after render (4x nearest-neighbour): %s' % WORK_PNG_4X)

    h = RC.sha256_file(OUT)
    print('\nOK %s' % OUT)
    print('   TMD version %d.%d.%d (displayed 1.0.22)' % NEW_V)
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
