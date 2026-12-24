# -*- coding: utf-8 -*-
"""TGAA2-EN-DLC-1.0.11.cia + TGAA2-DLC-1.0.11.cia = released TGAA2-EN-DLC-v1.8a.cia /
TGAA2-DLC-1.0.10.cia + the realigned romfs from
model_tests/_realigned/TGAA2-EN-DLC-v1.8a/content2 (fix for the .mca +0x34
data offset). LOCAL STAGING, NOT A RELEASE.

    python -B dlc_story_audit/build_tgaa2_dlc_1011_realign.py

BOTH FLAVOURS FROM ONE TREE, same reasoning as TGAA1's DLC pair (romfs byte-
identical between the plain and encrypted shells).

ONLY CONTENT 2 CHANGED (model_tests/_realigned/TGAA2-EN-DLC-v1.8a_log.txt: every
touched file is content2\...); contents 0 and 1 are left untouched.

VERSION: both shells declare TMD (1, 0, 10) (build_t2dlc_1010.py: "TGAA2's DLC
declares 1.0.x"). Next is the obvious micro bump: TMD (1, 0, 11), filename 1.0.11.
NAMING: same deviation as the TGAA1 DLC script -- the released plain flavour's
"-v1.8a" suffix is a whole-patch-release tag this local build has no equivalent
for, so both outputs use the DLC's own numeric scheme.

NOT DONE, ON PURPOSE: the costume-banner stamp ("DLC 1.0.10", stamp_dlc_banners.py)
is NOT re-painted, for the same reason as the TGAA1 cover: it needs external
clean-source art outside this spec's inputs and would break verification item 3
(romfs byte-identical to the realigned tree). Reported as a deviation.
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
CHANGED = [2]
SRC_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_realigned\TGAA2-EN-DLC-v1.8a')
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-DLC-1.0.11')
OLD_V, NEW_V = (1, 0, 10), (1, 0, 11)

FLAVOURS = [
    dict(name='TGAA2-EN-DLC-1.0.11',
         shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA2-EN-DLC-v1.8a.cia')),
    dict(name='TGAA2-DLC-1.0.11',
         shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA2-DLC-1.0.10.cia')),
]


def build_one(flavour):
    name, shell = flavour['name'], flavour['shell']
    out = (os.environ['TGAA_ROOT'] + r'\Final\_new\realign_20260922\%s.cia') % name
    work = os.path.join(WORKROOT, name, 'tree')
    verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\%s') % name
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.isdir(os.path.join(WORKROOT, name)):
        shutil.rmtree(os.path.join(WORKROOT, name))

    shell_c = Cia(shell)
    assert shell_c.version() == OLD_V, '%s is not the released 1.0.10: %r' % (shell, shell_c.version())
    assert shell_c.count == 3, shell_c.count
    print('== %s ==' % name)
    print('shell', os.path.basename(shell), 'version', shell_c.version(), 'contents', shell_c.count)

    os.makedirs(work, exist_ok=True)
    for i in CHANGED:
        shutil.copytree(os.path.join(SRC_ROOT, 'content%d' % i), os.path.join(work, 'content%d' % i))

    args = [sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'), shell, out, '1.0.11']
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
        srctree = os.path.join(SRC_ROOT, 'content%d' % i)
        outtree = os.path.join(verify, 'content%d' % i)
        diffs, missing_a, missing_b, na, nb = RC.tree_diff(srctree, outtree)
        all_diffs += len(diffs); all_missing_a += len(missing_a); all_missing_b += len(missing_b)
        if diffs or missing_a or missing_b:
            print('  content %-2d MISMATCH: %d differ, %d missing-in-built, %d extra-in-built (%d vs %d files)'
                  % (i, len(diffs), len(missing_a), len(missing_b), na, nb))
    print('romfs vs realigned input, all 3 contents: %d differ, %d missing-in-built, %d extra-in-built'
          % (all_diffs, all_missing_a, all_missing_b))
    assert all_diffs == 0 and all_missing_a == 0 and all_missing_b == 0

    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    for flavour in FLAVOURS:
        build_one(flavour)


if __name__ == '__main__':
    main()
