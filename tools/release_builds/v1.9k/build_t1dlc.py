# -*- coding: utf-8 -*-
"""TGAA1 DLC 1.0.21 (v1.9k), both forms, = the shipped v1.9j pair (Final/_CURRENT, TMD 3.1.4)
  TGAA1-EN-DLC-v1.9j.cia (NoCrypto, sha256 f2d1827a...) -> Final/_new/v1.9k/TGAA1-EN-DLC-v1.9k.cia
  TGAA1-DLC-1.0.20.cia   (Capcom NCCH crypto on 2-15, 138cc2b6...) -> Final/_new/v1.9k/TGAA1-DLC-1.0.21.cia
with: the 13 gmds of fix_t1dlc/ (round 1: stray rejoin spaces removed; round 2: judgement, dashes, BGM spaces,
"(<E014>[") and the Episode 0 cover restamped
"DLC 1.0.21". Copied from v1.9j_work/build_t1dlc.py; constants retargeted by retarget_builds.py.

Recipe = Final/_new/v1.9f_work/BUILD_LOG_dlc.md (build_tgaa1_dlc_1018_tree.py + build_tgaa1_dlc_1018.py), retargeted:
  - tree = fresh extraction of the shipped EN form (fresh_t1dlc, rebuild_common.extract_cia) + fix gmds + cover.
  - cover: stamp_dlc_covers.draw_stamp('DLC 1.0.20') on dlc_story_audit/cover_build/simple_out_lama/aoc00.png must
    reproduce the SHIPPED 1.0.20 cover byte for byte, then 'DLC 1.0.21'.
  - VERSION: convention file 1.0.N = TMD 3.1.(N-16) (1.0.19 = 3.1.3, 1.0.20 = 3.1.4), so 1.0.21 = (3, 1, 5).
  - CHANGED contents = the contents with a changed file (asserted == CONTENTS_EXPECTED); all others byte-identical to the shell.

    python -B build_t1dlc.py
"""
import hashlib, os, shutil, struct, subprocess, sys
import numpy as np
from PIL import Image

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402
import stamp_dlc_covers as SC                          # noqa: E402

MU = 0x200
W = os.path.join(R, 'Final', '_new', 'v1.9k_work')
REF = os.path.join(W, 'fresh_t1dlc')
FIX = os.path.join(W, 'fix_t1dlc')
TREE = os.path.join(W, 'tree_t1dlc')
WORKROOT = os.path.join(W, 'build_t1dlc')
OUT_ROOT = os.path.join(R, 'Final', '_new', 'v1.9k')
OLD_V, NEW_V = (3, 1, 4), (3, 1, 5)
CONTENTS_EXPECTED = [2, 3, 4, 6, 7, 8, 9, 10, 15]      # round 2 adds content 15 (sce07_c013_0001/0003)
STAMP_OLD, STAMP_NEW = 'DLC 1.0.20', 'DLC 1.0.21'
COVER_SRC = os.path.join(R, 'dlc_story_audit', 'cover_build', 'simple_out_lama', 'aoc00.png')
COVER_REL = 'content2/tex/' + SC.TEX % 0
FLAVOURS = [
    dict(name='TGAA1-EN-DLC-v1.9k', shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-EN-DLC-v1.9j.cia'),
         shell_sha='f2d1827a5aab29497d2c4769b365dd486ee0f7493ee186a9511eedbe4076d7c8'),
    dict(name='TGAA1-DLC-1.0.21', shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-DLC-1.0.20.cia'),
         shell_sha='138cc2b670d8011b2fcf7fc2947033dad189b307edcb8c0d54d5c69b4f43c1ae'),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def stamped_cover(version):
    donor = open(os.path.join(REF, *COVER_REL.split('/')), 'rb').read()
    rgba = np.asarray(Image.open(COVER_SRC).convert('RGBA'))
    rgba = SC.draw_stamp(rgba, version)
    return SC.encode_rgba8(donor, rgba[:, :, :3], rgba[:, :, 3]), rgba


def prepare_tree():
    if os.path.isdir(TREE):
        shutil.rmtree(TREE)
    shutil.copytree(REF, TREE)
    expected = []
    for dp, _, fs in os.walk(FIX):
        for f in fs:
            rel = os.path.relpath(os.path.join(dp, f), FIX).replace(os.sep, '/')
            t = os.path.join(TREE, *rel.split('/'))
            assert os.path.isfile(t), 'would be a NEW file: %s' % rel
            shutil.copyfile(os.path.join(dp, f), t)
            expected.append(rel)
    print('gmds replaced: %s' % sorted(expected))
    shipped = open(os.path.join(REF, *COVER_REL.split('/')), 'rb').read()
    again, old_rgba = stamped_cover(STAMP_OLD)
    print('cover: stamp method with "%s" reproduces the SHIPPED 1.0.20 cover byte for byte: %s (sha256 %s)'
          % (STAMP_OLD, again == shipped, sha(shipped)[:16]))
    assert again == shipped, 'stamp method does not reproduce the shipped cover; stop'
    new_cover, rgba = stamped_cover(STAMP_NEW)
    open(os.path.join(TREE, *COVER_REL.split('/')), 'wb').write(new_cover)
    expected.append(COVER_REL)
    diff = np.any(np.asarray(old_rgba) != np.asarray(rgba), axis=2)
    ys, xs = np.nonzero(diff)
    print('cover "%s": %d px differ from "%s", bbox x%d-%d y%d-%d; sha256 %s'
          % (STAMP_NEW, int(diff.sum()), STAMP_OLD, xs.min(), xs.max(), ys.min(), ys.max(), sha(new_cover)[:16]))
    Image.fromarray(rgba).save(os.path.join(W, 'TGAA1-DLC-1.0.21_cover.png'))
    pair = Image.new('RGBA', (rgba.shape[1] * 2 + 10, rgba.shape[0]), (30, 30, 30, 255))
    pair.paste(Image.fromarray(old_rgba), (0, 0))
    pair.paste(Image.fromarray(rgba), (rgba.shape[1] + 10, 0))
    pair.save(os.path.join(W, 'TGAA1-DLC-1.0.21_cover_before_after.png'))
    crop = pair.crop((0, 0, pair.width, 40)).resize((pair.width * 3, 120), Image.NEAREST)
    crop.save(os.path.join(W, 'TGAA1-DLC-1.0.21_cover_stamp_3x.png'))
    changed, contents = [], set()
    for i in range(16):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(REF, 'content%d' % i), os.path.join(TREE, 'content%d' % i))
        assert not ma and not mb
        changed += ['content%d/%s' % (i, x) for x in d]
        if d:
            contents.add(i)
    print('tree vs shipped 1.0.20: %d files differ %s; contents %s' % (len(changed), sorted(changed), sorted(contents)))
    assert sorted(changed) == sorted(expected) and sorted(contents) == CONTENTS_EXPECTED
    return sorted(contents)


def build_one(flavour, changed):
    name, shell = flavour['name'], flavour['shell']
    out = os.path.join(OUT_ROOT, '%s.cia' % name)
    work = os.path.join(WORKROOT, name, 'tree')
    verify = os.path.join(WORKROOT, 'verify', name)
    os.makedirs(OUT_ROOT, exist_ok=True)
    if os.path.isdir(os.path.join(WORKROOT, name)):
        shutil.rmtree(os.path.join(WORKROOT, name))
    assert RC.sha256_file(shell) == flavour['shell_sha'], '%s is not the shipped 1.0.20' % shell
    shell_c = Cia(shell)
    assert shell_c.version() == OLD_V and shell_c.count == 16, (shell_c.version(), shell_c.count)
    print('== %s ==  shell %s version %s contents %d' % (name, os.path.basename(shell), shell_c.version(), shell_c.count))
    os.makedirs(work, exist_ok=True)
    for i in changed:
        shutil.copytree(os.path.join(TREE, 'content%d' % i), os.path.join(work, 'content%d' % i))
    args = [sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'), shell, out, '%d.%d.%d' % NEW_V]
    args += ['%d=%s' % (i, os.path.join(work, 'content%d' % i)) for i in changed]
    r = subprocess.run(args, capture_output=True, text=True)
    print(r.stdout[-2500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed for %s' % name)
    out_c = Cia(out)
    assert out_c.version() == NEW_V, out_c.version()
    sid = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    oid = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id 0x%016X / count / indexes match: %s' % (oid[0], sid == oid))
    assert sid == oid
    for i in range(shell_c.count):
        a, b = bytes(shell_c.contents[i]), bytes(out_c.contents[i])
        assert a[0x18B:0x190] == b[0x18B:0x190], 'crypto flags changed on content %d' % i
        if i not in changed:
            assert a == b, 'content %d changed but was not in the replace set' % i
    print('untouched contents byte-identical to shell: True; NCCH flags unchanged on all 16')
    for i in changed:
        a, b = shell_c.contents[i], out_c.contents[i]
        romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
        outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
        hf = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
        bad = [x for x in outside if not any(x[0] >= lo and x[1] <= hi for lo, hi in hf)]
        print('  content %-2d size %d -> %d  header diffs outside romfs %s unexpected %s' % (i, len(a), len(b), outside, bad))
        assert not bad
    RC.extract_cia(out, verify)
    tot = [0, 0, 0]
    for i in range(16):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(TREE, 'content%d' % i), os.path.join(verify, 'content%d' % i))
        tot[0] += len(d); tot[1] += len(ma); tot[2] += len(mb)
    print('romfs vs 1.0.21 tree, all 16 contents: %d differ, %d missing-in-built, %d extra-in-built' % tuple(tot))
    assert tot == [0, 0, 0]
    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h, verify


def main():
    changed = prepare_tree()
    res = {f['name']: build_one(f, changed) for f in FLAVOURS}
    pv, ev = res['TGAA1-EN-DLC-v1.9k'][2], res['TGAA1-DLC-1.0.21'][2]
    tot = [0, 0, 0]
    for i in range(16):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(pv, 'content%d' % i), os.path.join(ev, 'content%d' % i))
        tot[0] += len(d); tot[1] += len(ma); tot[2] += len(mb)
    print('plain vs encrypted form, romfs identical: %d differ, %d missing, %d extra (16 contents)' % tuple(tot))
    assert tot == [0, 0, 0]
    print('\nALL CHECKS PASSED')
    for name, (out, h, _) in res.items():
        print('%s  sha256 %s  %d bytes' % (out, h, os.path.getsize(out)))


if __name__ == '__main__':
    main()
