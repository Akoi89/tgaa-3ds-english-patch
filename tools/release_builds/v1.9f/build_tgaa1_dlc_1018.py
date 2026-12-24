# -*- coding: utf-8 -*-
"""TGAA1-EN-DLC-v1.9f.cia + TGAA1-DLC-1.0.18.cia = shipped TGAA1-EN-DLC-v1.9c.cia /
TGAA1-DLC-1.0.17.cia (both TMD 3.1.1) + the 66 Picture Book commentary pages (t glyph edit,
option B) and the Episode 0 cover restamp "DLC 1.0.18" from
model_tests/_merge/TGAA1-DLC-1.0.18-tree (dlc_picturebook/build_tgaa1_dlc_1018_tree.py; see
model_tests/_merge/TGAA1-DLC-1.0.18-tree_CHANGES.txt for the 67 changed files).

Candidate build, not a release. No push, no emulator. Copy of build_tgaa1_dlc_1017.py,
same "both flavours from one tree" structure, retargeted:
  - shells are the SHIPPED 1.0.17 CIAs (Final/_CURRENT, v1.9c), checked by sha256.
  - CHANGED contents are 2-10 (manifest.tsv: the 66 pages and the cover live in content2-10;
    11-15 are untouched this time, so they must come out byte-identical to the shell).
  - VERSION: shipped TMD is (3, 1, 1); this build is (3, 1, 2). Micro is 4 bits (max 15), no carry.
  - the encrypted flavour keeps Capcom's NCCH encryption: build.py rebuilds encrypted CFAs through
    3dstool, which re-encrypts (null-tested per content inside build.py).

    python -B dlc_story_audit/build_tgaa1_dlc_1018.py
"""
import hashlib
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
CHANGED = [2, 3, 4, 5, 6, 7, 8, 9, 10]
SRC_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-DLC-1.0.18-tree')
if not os.path.exists(os.path.join(SRC_ROOT, '_TREE_OK')):
    raise SystemExit('tree has no _TREE_OK marker: run dlc_picturebook/build_tgaa1_dlc_1018_tree.py to completion first')
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA1-DLC-1.0.18-merged')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9f'))
OLD_V, NEW_V = (3, 1, 1), (3, 1, 2)

FLAVOURS = [
    dict(name='TGAA1-EN-DLC-v1.9f',
         shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-EN-DLC-v1.9c.cia'),
         shell_sha='63f6a79acdacda46c83c56ef37b3edfb92fb0ec9b319c9fa897e401a2b87b53a'),
    dict(name='TGAA1-DLC-1.0.18',
         shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-DLC-1.0.17.cia'),
         shell_sha='652b9385c003de3c7ba6683af39bc175338b3b21e94cc11fb3acd4eb08f59576'),
]


def build_one(flavour):
    name, shell = flavour['name'], flavour['shell']
    out = os.path.join(OUT_ROOT, '%s.cia' % name)
    work = os.path.join(WORKROOT, name, 'tree')
    verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\%s') % name
    os.makedirs(OUT_ROOT, exist_ok=True)
    if os.path.isdir(os.path.join(WORKROOT, name)):
        shutil.rmtree(os.path.join(WORKROOT, name))

    assert RC.sha256_file(shell) == flavour['shell_sha'], '%s is not the shipped 1.0.17' % shell
    shell_c = Cia(shell)
    assert shell_c.version() == OLD_V, '%s is not the shipped 1.0.17: %r' % (shell, shell_c.version())
    assert shell_c.count == 16, shell_c.count
    print('== %s ==' % name)
    print('shell', os.path.basename(shell), 'version', shell_c.version(), 'contents', shell_c.count)

    os.makedirs(work, exist_ok=True)
    for i in CHANGED:
        shutil.copytree(os.path.join(SRC_ROOT, 'content%d' % i), os.path.join(work, 'content%d' % i))

    args = [sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'), shell, out, '%d.%d.%d' % NEW_V]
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
    print('untouched contents (0, 1, 11-15) byte-identical to shell: %s' % unchanged_ok)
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
    print('romfs vs 1.0.18 tree input, all 16 contents: %d differ, %d missing-in-built, %d extra-in-built'
          % (all_diffs, all_missing_a, all_missing_b))
    assert all_diffs == 0 and all_missing_a == 0 and all_missing_b == 0

    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h, verify


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    results = {}
    for flavour in FLAVOURS:
        out, h, verify = build_one(flavour)
        results[flavour['name']] = (out, h, verify)

    plain_verify = results['TGAA1-EN-DLC-v1.9f'][2]
    enc_verify = results['TGAA1-DLC-1.0.18'][2]
    all_diffs = all_missing_a = all_missing_b = 0
    for i in range(16):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(plain_verify, 'content%d' % i),
                                          os.path.join(enc_verify, 'content%d' % i))
        all_diffs += len(d); all_missing_a += len(ma); all_missing_b += len(mb)
    print('plain vs encrypted flavour, romfs identical: %d differ, %d missing, %d extra (16 contents)'
          % (all_diffs, all_missing_a, all_missing_b))
    assert all_diffs == 0 and all_missing_a == 0 and all_missing_b == 0

    tree_cover = os.path.join(SRC_ROOT, 'content2', 'tex', 'aoc00_magazine_BM_NOMIP_HQ.tex')
    for name, (out, h, verify) in results.items():
        built_cover = os.path.join(verify, 'content2', 'tex', 'aoc00_magazine_BM_NOMIP_HQ.tex')
        same = open(tree_cover, 'rb').read() == open(built_cover, 'rb').read()
        print('%-22s cover matches 1.0.18 tree: %s' % (name, same))
        assert same

    print('\nALL CHECKS PASSED')
    for name, (out, h, verify) in results.items():
        print('%s  sha256 %s  %d bytes' % (out, h, os.path.getsize(out)))


if __name__ == '__main__':
    main()
