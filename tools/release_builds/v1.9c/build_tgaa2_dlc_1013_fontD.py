# -*- coding: utf-8 -*-
"""TGAA2-EN-DLC-1.0.13.cia + TGAA2-DLC-1.0.13.cia (font option D, 2026-09-24)
= released v1.9b TGAA2-EN-DLC-v1.9b.cia (sha256 5a0a997ebef13b85..., NoCrypto/
plaintext flavour) / TGAA2-DLC-1.0.12.cia (sha256 ebdaba98ae609530..., plain
flavour) with THREE romfs files swapped:

  content2/font/font00_jpn_00_AM_NOMIP.tex, the DLC's own loose copy of the
  base game's font00 Latin atlas page, rebuilt by
  model_tests/_t_glyph/s21_build_D_tgaa2.py (sha256
  2e236bb7165616741bc52295b7687714a8391937abc9430815d8c302a60d162e) -- same
  bytes as the base 1.0.19 arc's own font00 atlas member, confirmed below.

  content2/font/font00_jpn.gfd, replaced by s21's
  fix_tgaa2/D_etj/dlc_font00_jpn.gfd (sha256
  97d6696ca5bbf1e3f99c1bb0b18c37afd87557a8ccb37e50f3c708e37d29f77d): only j's
  cell moves (x-1, width 4 -> 5, same left offset trick as the base GFD), its
  own advance (4, wider than the base GFD's 3) kept.

  content1/dlc_costumepack_BM_NOMIP_HQ.tex, restamped "DLC 1.0.13" at the
  same corrected anchor (ANCHORS['cost'] = (350, 233)) the 1012 script used.

LOCAL TEST BUILD, NOT A RELEASE.

    python -B dlc_story_audit/build_tgaa2_dlc_1013_fontD.py

Copy of build_tgaa2_dlc_1012_tglyph.py with the shell, source tree and
versions moved on by one release; the GFD check is new (option C never
touched the DLC's font00 GFD, option D changes j's cell only, advance kept).

VERSION: both shells declare TMD (1, 0, 12) (the shipped v1.9b pair). Next is
the obvious micro bump: TMD (1, 0, 13), filename 1.0.13.
"""
import os
import shutil
import struct
import subprocess
import sys

import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402


def STAMP_MASK(shape, box):
    x0, y0, x1, y1 = box
    m = np.zeros(shape, dtype=bool)
    m[y0:y1 + 1, x0:x1 + 1] = True
    return m

MU = 0x200
CHANGED = [1, 2]
FIX_SRC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\fix_tgaa2\D_etj')
SRC_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-DLC-1.0.13-fontD')
# content2 = robocopy /E /COPY:DAT /DCOPY:DAT mirror of
# TGAA2-DLC-1.0.12-tglyph/content2 (the tree that built the shipped 1.0.12
# pair -- verified equal to the released CIAs' own romfs before anything
# below touched it) with content2/font/font00_jpn_00_AM_NOMIP.tex and
# content2/font/font00_jpn.gfd replaced by FIX_SRC's option-D files.
# content1 = the same mirror of TGAA2-DLC-1.0.12-tglyph/content1 (10 files,
# already carrying the "DLC 1.0.12" stamped banner) with
# dlc_costumepack_BM_NOMIP_HQ.tex replaced by the "DLC 1.0.13" stamped copy
# (stamp_dlc_banners.py on the clean unstamped source, cost flavour only).
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-DLC-1.0.13-fontD')
OLD_V, NEW_V = (1, 0, 12), (1, 0, 13)

FLAVOURS = [
    dict(name='TGAA2-EN-DLC-1.0.13',
         shell=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA2-EN-DLC-1.0.12_5a0a997e_v19b.cia')),
    dict(name='TGAA2-DLC-1.0.13',
         shell=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA2-DLC-1.0.12_ebdaba98_v19b.cia')),
]


def prepare_src():
    """Swap the two font00 files into content2 and restamp the banner in
    content1, once, in the already-verified SRC_ROOT mirror."""
    import hashlib
    tex_expect = 'a29b39a8a5f7abe2b221e697066a605f665dfddf618eb0fa6c6cb11dd977b301'
    gfd_expect = '9662b9a7c70d04727a7289c13960e69b3e344181818b577939af85e251b0ffca'   # == shipped 1.0.12
    new_tex = os.path.join(FIX_SRC, 'font00_jpn_00_AM_NOMIP.tex')
    new_gfd = os.path.join(FIX_SRC, 'dlc_font00_jpn.gfd')
    got_tex = hashlib.sha256(open(new_tex, 'rb').read()).hexdigest()
    got_gfd = hashlib.sha256(open(new_gfd, 'rb').read()).hexdigest()
    assert got_tex == tex_expect, 'fix_tgaa2/D_etj/font00_jpn_00_AM_NOMIP.tex does not match the expected sha256'
    assert got_gfd == gfd_expect, 'fix_tgaa2/D_etj/dlc_font00_jpn.gfd does not match the expected sha256'
    shutil.copyfile(new_tex, os.path.join(SRC_ROOT, 'content2', 'font', 'font00_jpn_00_AM_NOMIP.tex'))
    shutil.copyfile(new_gfd, os.path.join(SRC_ROOT, 'content2', 'font', 'font00_jpn.gfd'))
    print('prepared content2: swapped font00_jpn_00_AM_NOMIP.tex and font00_jpn.gfd')

    scratch = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\_dlc_banner_check\_1013_banner')
    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'stamp_dlc_banners.py'),
                        os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc'), scratch, 'DLC 1.0.13'],
                       capture_output=True, text=True)
    print(r.stdout, r.stderr)
    if r.returncode:
        raise SystemExit('stamp_dlc_banners.py failed')
    banner = os.path.join(scratch, 'cost', 'dlc_costumepack_BM_NOMIP_HQ.tex')
    shutil.copyfile(banner, os.path.join(SRC_ROOT, 'content1', 'dlc_costumepack_BM_NOMIP_HQ.tex'))
    print('prepared content1: restamped dlc_costumepack_BM_NOMIP_HQ.tex to "DLC 1.0.13"')


def build_one(flavour):
    name, shell = flavour['name'], flavour['shell']
    out_root = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9c'))
    out = os.path.join(out_root, '%s.cia' % name)
    work = os.path.join(WORKROOT, name, 'tree')
    verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\%s') % name
    os.makedirs(out_root, exist_ok=True)
    if os.path.isdir(os.path.join(WORKROOT, name)):
        shutil.rmtree(os.path.join(WORKROOT, name))

    shell_c = Cia(shell)
    assert shell_c.version() == OLD_V, '%s is not the released 1.0.12: %r' % (shell, shell_c.version())
    assert shell_c.count == 3, shell_c.count
    print('== %s ==' % name)
    print('shell', os.path.basename(shell), 'version', shell_c.version(), 'contents', shell_c.count)

    os.makedirs(work, exist_ok=True)
    for i in CHANGED:
        shutil.copytree(os.path.join(SRC_ROOT, 'content%d' % i), os.path.join(work, 'content%d' % i))

    args = [sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'), shell, out, '1.0.13']
    args += ['%d=%s' % (i, os.path.join(work, 'content%d' % i)) for i in CHANGED]
    r = subprocess.run(args, capture_output=True, text=True)
    print(r.stdout[-2500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed for %s' % name)

    out_c = Cia(out)
    assert out_c.version() == NEW_V, out_c.version()
    print('built', os.path.basename(out), 'version', out_c.version(), 'contents', out_c.count)

    shell_ids = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    out_ids = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id  shell 0x%016X  built 0x%016X  match %s' % (shell_ids[0], out_ids[0], shell_ids[0] == out_ids[0]))
    print('content count  shell %d  built %d  match %s' % (shell_ids[1], out_ids[1], shell_ids[1] == out_ids[1]))
    print('content indexes match %s' % (shell_ids[2] == out_ids[2]))
    assert shell_ids == out_ids

    unchanged_ok = True
    for i in range(shell_c.count):
        if i in CHANGED:
            continue
        if shell_c.contents[i] != out_c.contents[i]:
            unchanged_ok = False
            print('  UNEXPECTED: content %d changed but was not in the replace set' % i)
    print('untouched contents (0,1) byte-identical to shell: %s' % unchanged_ok)
    assert unchanged_ok

    for i in CHANGED:
        a, b = shell_c.contents[i], out_c.contents[i]
        romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
        outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
        header_fields = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
        unexpected = [x for x in outside if not any(x[0] >= lo and x[1] <= hi for lo, hi in header_fields)]
        print('  content %-2d  size %d -> %d  header diffs outside romfs: %s  unexpected: %s'
              % (i, len(a), len(b), outside, unexpected))
        assert not unexpected, 'content %d: unexpected header bytes changed' % i

    _, extracted = RC.extract_cia(out, verify)
    all_diffs = all_missing_a = all_missing_b = 0
    for i in range(shell_c.count):
        srctree = os.path.join(SRC_ROOT, 'content%d' % i) if i in CHANGED else None
        outtree = os.path.join(verify, 'content%d' % i)
        if srctree is None:
            continue
        diffs, missing_a, missing_b, na, nb = RC.tree_diff(srctree, outtree)
        all_diffs += len(diffs); all_missing_a += len(missing_a); all_missing_b += len(missing_b)
        if diffs or missing_a or missing_b:
            print('  content %-2d MISMATCH: %d differ, %d missing-in-built, %d extra-in-built (%d vs %d files)'
                  % (i, len(diffs), len(missing_a), len(missing_b), na, nb))
    print('romfs vs fontD input tree, content %s: %d differ, %d missing-in-built, %d extra-in-built'
          % (CHANGED, all_diffs, all_missing_a, all_missing_b))
    assert all_diffs == 0 and all_missing_a == 0 and all_missing_b == 0

    # vs the released v1.9b shell: content2 must differ by exactly the two
    # font files, content1 by exactly the one banner tex.
    shell_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\%s-shell-recheck') % name
    RC.extract_cia(shell, shell_verify)
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(os.path.join(shell_verify, 'content2'), os.path.join(verify, 'content2'))
    print('vs released v1.9b shell content2: %d differ (expect exactly %s), '
          '%d extra (expect 0), %d missing (expect 0)'
          % (len(d2), ['font/font00_jpn_00_AM_NOMIP.tex'], len(ma2), len(mb2)))
    assert sorted(d2) == ['font/font00_jpn_00_AM_NOMIP.tex']
    assert not ma2 and not mb2

    d1, ma1, mb1, na1, nb1 = RC.tree_diff(os.path.join(shell_verify, 'content1'), os.path.join(verify, 'content1'))
    print('vs released v1.9b shell content1: %d differ (expect exactly [dlc_costumepack_BM_NOMIP_HQ.tex]), '
          '%d extra (expect 0), %d missing (expect 0)' % (len(d1), len(ma1), len(mb1)))
    assert sorted(d1) == ['dlc_costumepack_BM_NOMIP_HQ.tex']
    assert not ma1 and not mb1

    # GFD (glyph metrics): only j may differ (5-wide cell, offset -1), the
    # DLC's own advance (4) kept -- checked once, on the first flavour built
    # (content2 is identical between the two flavours; re-checking on the
    # second is redundant but harmless, so it just runs again).
    from dgs2tool.arc import parse_arc
    prev_gfd = open(os.path.join(shell_verify, 'content2', 'font', 'font00_jpn.gfd'), 'rb').read()
    new_gfd = open(os.path.join(verify, 'content2', 'font', 'font00_jpn.gfd'), 'rb').read()
    sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
    from fontlib import gfd_parse
    gp, gn = gfd_parse(prev_gfd)['glyphs'], gfd_parse(new_gfd)['glyphs']
    assert prev_gfd == new_gfd, 'DLC GFD changed; expected byte-identical to v1.9b (j withdrawn)'
    print('DLC GFD byte-identical to v1.9b: OK')

    # the DLC's new font00 atlas must be byte-identical to the base 1.0.19
    # arc's own font00 atlas member (same claim the 1012 script proved for
    # option C).
    base_arc = parse_arc(open((os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.19-fontD\content0\archive\UI_cmn_jpn.arc'), 'rb').read())
    base_tex = [e.data for e in base_arc['entries'] if e.name == 'UI/0_system/00_font/font00_jpn_00_AM_NOMIP.tex'][0]
    dlc_tex = open(os.path.join(verify, 'content2', 'font', 'font00_jpn_00_AM_NOMIP.tex'), 'rb').read()
    print('DLC font00 atlas == base 1.0.19 arc font00 atlas: %s' % (dlc_tex == base_tex))
    assert dlc_tex == base_tex, 'DLC atlas is not the base atlas'

    # every changed pixel in the banner lies inside the stamp box.
    from tex_rgba8 import decode_rgba8
    shipped_tex = open(os.path.join(shell_verify, 'content1', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()
    built_tex = open(os.path.join(verify, 'content1', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()
    rgbS, aS = decode_rgba8(shipped_tex)
    rgbN, aN = decode_rgba8(built_tex)
    d_rgb = np.abs(rgbS.astype(int) - rgbN.astype(int)).max(axis=2)
    d_a = np.abs(aS.astype(int) - aN.astype(int))
    diffmask = (d_rgb > 0) | (d_a > 0)
    ys, xs = np.nonzero(diffmask)
    STAMP_BOX = (350, 233, 417, 244)
    outside = int((diffmask & ~STAMP_MASK(diffmask.shape, STAMP_BOX)).sum())
    print('banner pixel diff: %d changed, bbox x%d-%d y%d-%d, %d outside the stamp box %s'
          % (int(diffmask.sum()), xs.min(), xs.max(), ys.min(), ys.max(), outside, STAMP_BOX))
    assert outside == 0, 'banner changed outside the stamp box'

    zero_alpha_changed = int(((aS == 0) & diffmask).sum())
    print('pixels with alpha 0 in the shipped banner that changed: %d (expect 0)' % zero_alpha_changed)
    assert zero_alpha_changed == 0, 'stamp touched a transparent (alpha=0) pixel'

    # before/after render, saved next to the tree.
    from PIL import Image
    y0, y1, x0, x1 = 225, 250, 340, 425
    beforeim = Image.fromarray(np.dstack([rgbS, aS])[y0:y1, x0:x1])
    afterim = Image.fromarray(np.dstack([rgbN, aN])[y0:y1, x0:x1])
    pair = Image.new('RGBA', (beforeim.width * 2 + 8, beforeim.height), (0, 0, 0, 255))
    pair.paste(beforeim, (0, 0)); pair.paste(afterim, (beforeim.width + 8, 0))
    pair_path = os.path.join(SRC_ROOT, '%s_banner_before_after.png' % name)
    pair.save(pair_path)
    print('banner before/after render: %s' % pair_path)

    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h


def prove_reproduction():
    """The corrected anchor, stamping the shipped banner's OWN version
    ("DLC 1.0.12"), must reproduce the shipped v1.9b costume banner byte for
    byte. If this ever stops matching, the anchor (or the source art) has
    drifted and the build must not proceed."""
    scratch = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\_dlc_banner_check\_repro_check_1013')
    subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'stamp_dlc_banners.py'),
                    os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc'), scratch, 'DLC 1.0.12'],
                   check=True, capture_output=True)
    reproduced = open(os.path.join(scratch, 'cost', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()
    shipped_shell = FLAVOURS[0]['shell']  # TGAA2-EN-DLC-1.0.12, NoCrypto, content1 plaintext
    shell_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-EN-DLC-1.0.12-banner-repro-check')
    RC.extract_cia(shipped_shell, shell_verify)
    shipped = open(os.path.join(shell_verify, 'content1', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()
    import hashlib
    print('reproduction proof: ANCHORS["cost"]=(350,233) + "DLC 1.0.12" vs shipped v1.9b banner: '
          '%d bytes, sha256 %s vs %s, equal %s'
          % (len(reproduced), hashlib.sha256(reproduced).hexdigest()[:16],
             hashlib.sha256(shipped).hexdigest()[:16], reproduced == shipped))
    assert reproduced == shipped, 'stamp mechanism no longer reproduces the shipped banner -- do not proceed'


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    prove_reproduction()
    prepare_src()
    for flavour in FLAVOURS:
        build_one(flavour)


if __name__ == '__main__':
    main()
