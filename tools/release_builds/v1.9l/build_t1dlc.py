# -*- coding: utf-8 -*-
"""TGAA1 DLC 1.0.22 (v1.9l), both forms, = the shipped v1.9k pair (Final/_CURRENT, TMD 3.1.5)
  TGAA1-EN-DLC-v1.9k.cia (NoCrypto, sha256 a7e7b392...) -> Final/_new/v1.9l/TGAA1-EN-DLC-v1.9l.cia
  TGAA1-DLC-1.0.21.cia   (Capcom NCCH crypto on 2-15, 57e5d539...) -> Final/_new/v1.9l/TGAA1-DLC-1.0.22.cia
with: the 53 Picture Book pictures of fix_t1dlc/ (PB/FIXES.tsv 'fixed', read and sha-checked at build time) and the
Episode 0 cover = picture #219 restamped "DLC 1.0.22". Copied from v1.9k_work/build_t1dlc.py; constants retargeted by
retarget_builds.py, cover/PB logic edited by hand (BUILD_LOG.md).

Recipe = Final/_new/v1.9f_work/BUILD_LOG_dlc.md (build_tgaa1_dlc_1018_tree.py + build_tgaa1_dlc_1018.py), retargeted:
  - tree = fresh extraction of the shipped EN form (fresh_t1dlc, rebuild_common.extract_cia) + fix files + cover.
  - cover: the v1.9k plate + 'DLC 1.0.21' must still reproduce the SHIPPED cover; the #219 plate (cover219_plate.png)
    + 'DLC 1.0.21' must reproduce the STAGED PB/219_new.tex byte for byte; then the #219 plate + 'DLC 1.0.22'.
  - VERSION: convention file 1.0.N = TMD 3.1.(N-16) (1.0.20 = 3.1.4, 1.0.21 = 3.1.5), so 1.0.22 = (3, 1, 6).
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
W = os.path.join(R, 'Final', '_new', 'v1.9l_work')
REF = os.path.join(W, 'fresh_t1dlc')
FIX = os.path.join(W, 'fix_t1dlc')
TREE = os.path.join(W, 'tree_t1dlc')
WORKROOT = os.path.join(W, 'build_t1dlc')
OUT_ROOT = os.path.join(R, 'Final', '_new', 'v1.9l')
OLD_V, NEW_V = (3, 1, 5), (3, 1, 6)
CONTENTS_EXPECTED = list(range(2, 16))      # v1.9l: PB pictures in contents 2-15
STAMP_OLD, STAMP_NEW = 'DLC 1.0.21', 'DLC 1.0.22'
OLD_COVER_SRC = os.path.join(R, 'dlc_story_audit', 'cover_build', 'simple_out_lama', 'aoc00.png')   # v1.9k plate
COVER_SRC = os.path.join(W, 'cover219_plate.png')        # v1.9l: picture #219 plate, make_cover219_plate.py
PB = os.path.join(R, '_gaps', 'image_fix_20261009', 'PB')
COVER_STAGED_SHA = 'a97d18b7b5fcfd992e27122c65605ff0747d4f44c2c9db0082879308a22e69ca'   # PB/FIXES.tsv row 219
COVER_REL = 'content2/tex/' + SC.TEX % 0
FLAVOURS = [
    dict(name='TGAA1-EN-DLC-v1.9l', shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-EN-DLC-v1.9k.cia'),
         shell_sha='a7e7b3927de9178cf9f403dc497654c1a7f5591b58362fd89e11faba56defbe2'),
    dict(name='TGAA1-DLC-1.0.22', shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-DLC-1.0.21.cia'),
         shell_sha='57e5d53920ddc962442833f497a942a6dc5f007c7c8aa1bd3d0acbd9d06e7bbb'),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def stamped_cover(version, src=None):
    donor = open(os.path.join(REF, *COVER_REL.split('/')), 'rb').read()
    rgba = np.asarray(Image.open(src or COVER_SRC).convert('RGBA'))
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
    print('fix files replaced: %s' % sorted(expected))
    print('pictures replaced: %d files from fix_t1dlc/' % len(expected))
    # PB staged pictures, read again at build time (227 and 254 were re-lettered on 2026-10-09): every fix_t1dlc file
    # must equal the staged PB/<id>_new.tex AND its PB/FIXES.tsv sha256 right now.
    import csv
    rows = [r for r in csv.DictReader(open(os.path.join(PB, 'FIXES.tsv'), encoding='utf-8'), delimiter='\t')
            if r['verdict'] == 'fixed']
    for r in rows:
        st = open(os.path.join(PB, r['id'] + '_new.tex'), 'rb').read()
        assert sha(st) == r['sha256'].strip(), 'PB %s staged != FIXES.tsv' % r['id']
        cidx, rest = r['member'].split('/', 1)
        rel = 'content%s/%s' % (cidx[1:], rest)
        if rel == COVER_REL:
            assert sha(st) == COVER_STAGED_SHA
            continue
        assert open(os.path.join(TREE, *rel.split('/')), 'rb').read() == st, 'tree file != staged PB %s' % r['id']
        if r['id'] in ('227', '254'):
            print('PB %s taken at build time: %s sha256 %s (== FIXES.tsv, == tree file)' % (r['id'], rel, sha(st)))
    print('PB/FIXES.tsv fixed rows: %d; all staged sha == FIXES.tsv; %d tree files == staged; cover 219 stamped below'
          % (len(rows), len(rows) - 1))
    # v1.9k method check, unchanged: the OLD plate + "DLC 1.0.21" == the SHIPPED cover
    shipped = open(os.path.join(REF, *COVER_REL.split('/')), 'rb').read()
    again_ship, _ = stamped_cover(STAMP_OLD, OLD_COVER_SRC)
    print('cover: old plate (simple_out_lama/aoc00.png) + "%s" reproduces the SHIPPED cover byte for byte: %s (sha256 %s)'
          % (STAMP_OLD, again_ship == shipped, sha(shipped)[:16]))
    assert again_ship == shipped
    # v1.9l: picture #219 = new plate (make_cover219_plate.py) + "DLC 1.0.21" must equal the STAGED 219 byte for byte
    staged219 = open(os.path.join(PB, '219_new.tex'), 'rb').read()
    again, old_rgba = stamped_cover(STAMP_OLD)
    print('cover: new #219 plate (cover219_plate.png) + "%s" reproduces the STAGED PB/219_new.tex byte for byte: %s (sha256 %s)'
          % (STAMP_OLD, again == staged219, sha(staged219)[:16]))
    assert again == staged219 and sha(staged219) == COVER_STAGED_SHA, 'stamp method does not reproduce staged 219; stop'
    new_cover, rgba = stamped_cover(STAMP_NEW)
    open(os.path.join(TREE, *COVER_REL.split('/')), 'wb').write(new_cover)
    expected.append(COVER_REL)
    diff = np.any(np.asarray(old_rgba) != np.asarray(rgba), axis=2)
    ys, xs = np.nonzero(diff)
    print('cover "%s": %d px differ from "%s", bbox x%d-%d y%d-%d; sha256 %s'
          % (STAMP_NEW, int(diff.sum()), STAMP_OLD, xs.min(), xs.max(), ys.min(), ys.max(), sha(new_cover)[:16]))
    Image.fromarray(rgba).save(os.path.join(W, 'TGAA1-DLC-1.0.22_cover.png'))
    pair = Image.new('RGBA', (rgba.shape[1] * 2 + 10, rgba.shape[0]), (30, 30, 30, 255))
    pair.paste(Image.fromarray(old_rgba), (0, 0))
    pair.paste(Image.fromarray(rgba), (rgba.shape[1] + 10, 0))
    pair.save(os.path.join(W, 'TGAA1-DLC-1.0.22_cover_before_after.png'))
    crop = pair.crop((0, 0, pair.width, 40)).resize((pair.width * 3, 120), Image.NEAREST)
    crop.save(os.path.join(W, 'TGAA1-DLC-1.0.22_cover_stamp_3x.png'))
    changed, contents = [], set()
    for i in range(16):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(REF, 'content%d' % i), os.path.join(TREE, 'content%d' % i))
        assert not ma and not mb
        changed += ['content%d/%s' % (i, x) for x in d]
        if d:
            contents.add(i)
    print('tree vs shipped 1.0.21: %d files differ %s; contents %s' % (len(changed), sorted(changed), sorted(contents)))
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
    assert RC.sha256_file(shell) == flavour['shell_sha'], '%s is not the shipped 1.0.21' % shell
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
    print('romfs vs 1.0.22 tree, all 16 contents: %d differ, %d missing-in-built, %d extra-in-built' % tuple(tot))
    assert tot == [0, 0, 0]
    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h, verify


def main():
    changed = prepare_tree()
    res = {f['name']: build_one(f, changed) for f in FLAVOURS}
    pv, ev = res['TGAA1-EN-DLC-v1.9l'][2], res['TGAA1-DLC-1.0.22'][2]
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
