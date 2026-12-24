# -*- coding: utf-8 -*-
"""TGAA2-EN-DLC-1.0.12.cia + TGAA2-DLC-1.0.12.cia (v1.9b, Tenth pass / t-glyph
fix) = released v1.9a TGAA2-EN-DLC-v1.9.cia (sha256 3fe748fe...) /
TGAA2-DLC-1.0.11.cia (sha256 570b01b3...) with ONE romfs file swapped:
content2/font/font00_jpn_00_AM_NOMIP.tex, the DLC's own loose copy of the base
game's font00 Latin atlas page (same sha256 9fe671f5... as
UI_cmn_jpn.arc::UI/0_system/00_font/font00_jpn_00_AM_NOMIP.tex, confirmed
before use), thickened at t and e only (2 glyphs / 14 px) by
model_tests/_t_glyph/s12_fix_thicken_tgaa2.py's build_tex_only(), reusing the
same TGAA2-base GFD cell coordinates the base-game build used (t: x774 y1
6x23, e: x646 y1 8x23). LOCAL STAGING, NOT A RELEASE.

    python -B dlc_story_audit/build_tgaa2_dlc_1012_tglyph.py

Copy of build_tgaa2_dlc_1011_realign.py (the script that built the shipped
v1.9/v1.9a 1.0.11 pair -- confirmed by rebuilding-unchanged-first reasoning:
its own SRC_ROOT tree, model_tests/_realigned/TGAA2-EN-DLC-v1.8a/content2,
copied with CHANGED=[2] onto the same two shells this script uses, IS what
produced the byte-identical 3fe748fe.../570b01b3... pair now in
Final/_new/v1.9a and Final/_new/merge_20260923 -- verified by hash before
writing this script). BOTH FLAVOURS FROM ONE TREE, same reasoning as the
1.0.11 script: the romfs is byte-identical between the plain (NoCrypto,
"EN-DLC") and encrypted ("DLC") shells, so one content2 tree feeds both.

VERSION: both shells declare TMD (1, 0, 11) (the shipped v1.9a pair). Next is
the obvious micro bump: TMD (1, 0, 12), filename 1.0.12.

BANNER STAMP -- APPLIED (2026-09-24, second pass:
the anchor, not font drift). The shipped banner read "DLC 1.0.10" since
1.0.10 (1.0.11 never restamped it) while the README/zip docs have said
"DLC 1.0.11" since v1.9, a public-docs mismatch. FIRST attempt used the old
TARGET=(358,233) and did not reproduce the shipped "DLC 1.0.10" banner byte
for byte (2,481/524,308 bytes differed) -- wrongly attributed to font
rendering drift. REVIEW CAUGHT THE REAL CAUSE: that anchor ran "DLC 1.0.12"'s
ink to x 358..425, 2 px past the banner's own drawable edge (x 423, alpha 0
beyond it) -- a clipped stamp, not a font issue. Fixed in
`testimony_pipeline/stamp_dlc_banners.py` (backed up first,
`.bak_pre_anchor_fix_20260924`): TARGET is now a per-banner `ANCHORS` dict,
`cost` moved to x 350 (`ANCHORS['cost'] = (350, 233)`). PROVEN: `ANCHORS['cost']`
(350,233) rendering "DLC 1.0.10" reproduces the shipped v1.9a costume banner
BYTE FOR BYTE, 0 of 524,308 bytes differ (`prove_reproduction()` below,
run every time this script runs, hard-fails if it ever stops matching).
"DLC 1.0.12" from the same anchor lands at x 350..417, comfortably inside
the drawable edge. Content1's `dlc_costumepack_BM_NOMIP_HQ.tex` is stamped
with the corrected anchor; every changed pixel vs the shipped v1.9a banner is
proven inside box x350..417/y233..244 (102 px, since "DLC 1.0.1" is unchanged
text at an unchanged position and only the final digit's shape differs), and
0 pixels with alpha 0 in the shipped banner changed. `CHANGED` is `[1, 2]`.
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
SRC_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-DLC-1.0.12-tglyph')
# content2 = robocopy /E /COPY:DAT /DCOPY:DAT mirror of
# model_tests/_realigned/TGAA2-EN-DLC-v1.8a/content2 (the tree that built the
# shipped 1.0.11 pair) with content2/font/font00_jpn_00_AM_NOMIP.tex replaced
# by the t/e-thickened copy.
# content1 = extraction of the shipped 1.0.11 content1 (10 files) with
# dlc_costumepack_BM_NOMIP_HQ.tex replaced by the "DLC 1.0.12" stamped copy
# (stamp_dlc_banners.py on the clean source, cost flavour only).
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-DLC-1.0.12-tglyph')
OLD_V, NEW_V = (1, 0, 11), (1, 0, 12)

FLAVOURS = [
    dict(name='TGAA2-EN-DLC-1.0.12',
         shell=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA2-EN-DLC-1.0.11_3fe748fe_v19a.cia')),
    dict(name='TGAA2-DLC-1.0.12',
         shell=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_prev_candidates\TGAA2-DLC-1.0.11_570b01b3_v19a.cia')),
]


def build_one(flavour):
    name, shell = flavour['name'], flavour['shell']
    out_root = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9b'))
    out = os.path.join(out_root, '%s.cia' % name)
    work = os.path.join(WORKROOT, name, 'tree')
    verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\%s') % name
    os.makedirs(out_root, exist_ok=True)
    if os.path.isdir(os.path.join(WORKROOT, name)):
        shutil.rmtree(os.path.join(WORKROOT, name))

    shell_c = Cia(shell)
    assert shell_c.version() == OLD_V, '%s is not the released 1.0.11: %r' % (shell, shell_c.version())
    assert shell_c.count == 3, shell_c.count
    print('== %s ==' % name)
    print('shell', os.path.basename(shell), 'version', shell_c.version(), 'contents', shell_c.count)

    os.makedirs(work, exist_ok=True)
    for i in CHANGED:
        shutil.copytree(os.path.join(SRC_ROOT, 'content%d' % i), os.path.join(work, 'content%d' % i))

    args = [sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'), shell, out, '1.0.12']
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
    print('romfs vs tglyph input tree, content %s: %d differ, %d missing-in-built, %d extra-in-built'
          % (CHANGED, all_diffs, all_missing_a, all_missing_b))
    assert all_diffs == 0 and all_missing_a == 0 and all_missing_b == 0

    # vs the released v1.9a shell: content2 must differ by exactly the one
    # font tex, content1 by exactly the one banner tex.
    shell_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\%s-shell-recheck') % name
    RC.extract_cia(shell, shell_verify)
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(os.path.join(shell_verify, 'content2'), os.path.join(verify, 'content2'))
    print('vs released v1.9a shell content2: %d differ (expect exactly [font/font00_jpn_00_AM_NOMIP.tex]), '
          '%d extra (expect 0), %d missing (expect 0)' % (len(d2), len(ma2), len(mb2)))
    assert sorted(d2) == ['font/font00_jpn_00_AM_NOMIP.tex']
    assert not ma2 and not mb2

    d1, ma1, mb1, na1, nb1 = RC.tree_diff(os.path.join(shell_verify, 'content1'), os.path.join(verify, 'content1'))
    print('vs released v1.9a shell content1: %d differ (expect exactly [dlc_costumepack_BM_NOMIP_HQ.tex]), '
          '%d extra (expect 0), %d missing (expect 0)' % (len(d1), len(ma1), len(mb1)))
    assert sorted(d1) == ['dlc_costumepack_BM_NOMIP_HQ.tex']
    assert not ma1 and not mb1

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
    # x0,y0,x1,y1 inclusive -- the corrected anchor's own box (stamp_dlc_banners.py
    # ANCHORS['cost'] = (350,233); reviewer-set upper bound x417/y244, the
    # measured "DLC 1.0.N" ink box at that anchor, well inside the banner's
    # drawable edge (x423).
    STAMP_BOX = (350, 233, 417, 244)
    outside = int((diffmask & ~STAMP_MASK(diffmask.shape, STAMP_BOX)).sum())
    print('banner pixel diff: %d changed, bbox x%d-%d y%d-%d, %d outside the stamp box %s'
          % (int(diffmask.sum()), xs.min(), xs.max(), ys.min(), ys.max(), outside, STAMP_BOX))
    assert outside == 0, 'banner changed outside the stamp box'

    # no pixel with alpha 0 in the shipped v1.9a banner may have changed
    # (the stamp must never paint into the transparent/undrawn region).
    zero_alpha_changed = int(((aS == 0) & diffmask).sum())
    print('pixels with alpha 0 in the shipped banner that changed: %d (expect 0)' % zero_alpha_changed)
    assert zero_alpha_changed == 0, 'stamp touched a transparent (alpha=0) pixel'

    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h


def prove_reproduction():
    """The corrected anchor, stamping the shipped banner's OWN version
    ("DLC 1.0.10"), must reproduce the shipped v1.9a costume banner byte for
    byte. If this ever stops matching, the anchor (or the source art) has
    drifted and the build must not proceed."""
    import subprocess
    scratch = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\_dlc_banner_check\_repro_check')
    subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'stamp_dlc_banners.py'),
                    os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc'), scratch, 'DLC 1.0.10'],
                   check=True, capture_output=True)
    reproduced = open(os.path.join(scratch, 'cost', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()
    shipped_shell = FLAVOURS[0]['shell']  # TGAA2-EN-DLC-1.0.11, NoCrypto, content1 plaintext
    shell_c = Cia(shipped_shell)
    shell_verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\TGAA2-EN-DLC-1.0.11-banner-repro-check')
    RC.extract_cia(shipped_shell, shell_verify)
    shipped = open(os.path.join(shell_verify, 'content1', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()
    import hashlib
    print('reproduction proof: ANCHORS["cost"]=(350,233) + "DLC 1.0.10" vs shipped v1.9a banner: '
          '%d bytes, sha256 %s vs %s, equal %s'
          % (len(reproduced), hashlib.sha256(reproduced).hexdigest()[:16],
             hashlib.sha256(shipped).hexdigest()[:16], reproduced == shipped))
    assert reproduced == shipped, 'stamp mechanism no longer reproduces the shipped banner -- do not proceed'


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    prove_reproduction()
    for flavour in FLAVOURS:
        build_one(flavour)


if __name__ == '__main__':
    main()
