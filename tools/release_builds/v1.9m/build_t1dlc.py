# -*- coding: utf-8 -*-
"""TGAA1 DLC 1.0.23 (v1.9m), both forms, = the shipped v1.9l pair (Final/_CURRENT, TMD 3.1.6)
  TGAA1-EN-DLC-v1.9l.cia (NoCrypto, sha256 8598b5b9...) -> Final/_new/v1.9m/TGAA1-EN-DLC-v1.9m.cia
  TGAA1-DLC-1.0.22.cia   (Capcom NCCH crypto on 2-15, 5a8c25a5...) -> Final/_new/v1.9m/TGAA1-DLC-1.0.23.cia
with: picture 234 (content4/tex/aoc02_design_04_BM_NOMIP_HQ.tex, staged _gaps/v19m/imgfix/234_new.tex, fix_t1dlc/) and
the Episode 0 cover (#219, content2) restamped "DLC 1.0.23". Written from v1.9l_work/build_t1dlc.py by mk_build_t1dlc.py
(ordered, counted replacements; PB table logic removed).
  - tree = fresh extraction of the shipped EN form (fresh_t1dlc, rebuild_common.extract_cia) + fix file + cover.
  - cover: the #219 plate + 'DLC 1.0.22' must reproduce the SHIPPED v1.9l cover byte for byte; then plate + 'DLC 1.0.23'.
  - VERSION: convention file 1.0.N = TMD 3.1.(N-16), so 1.0.23 = (3, 1, 7).
  - CHANGED contents = the contents with a changed file (asserted == [2, 4]); all others byte-identical to the shell.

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
W = os.path.join(R, 'Final', '_new', 'v1.9m_work')
REF = os.path.join(W, 'fresh_t1dlc')
FIX = os.path.join(W, 'fix_t1dlc')
TREE = os.path.join(W, 'tree_t1dlc')
WORKROOT = os.path.join(W, 'build_t1dlc')
OUT_ROOT = os.path.join(R, 'Final', '_new', 'v1.9m')
OLD_V, NEW_V = (3, 1, 6), (3, 1, 7)
CONTENTS_EXPECTED = [2, 4]      # v1.9m: cover (content 2) + design_04 picture 234 (content 4)
STAMP_OLD, STAMP_NEW = 'DLC 1.0.22', 'DLC 1.0.23'
COVER_SRC = os.path.join(W, 'cover219_plate.png')        # v1.9l's #219 plate (copied from v1.9l_work, same file)
COVER_PLATE_SHA = '78a899a7da2d8ce17e047b0cb5485e61d9953f532721758d980c2aa1c7203e3f'
P234 = os.path.join(R, '_gaps', 'v19m', 'imgfix', '234_new.tex')
COVER_REL = 'content2/tex/' + SC.TEX % 0
FLAVOURS = [
    dict(name='TGAA1-EN-DLC-v1.9m', shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-EN-DLC-v1.9l.cia'),
         shell_sha='8598b5b9bf6924cc8b6bea67079dbd67634a9b87a4aa6a9f834f85f2b8274bc2'),
    dict(name='TGAA1-DLC-1.0.23', shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA1-DLC-1.0.22.cia'),
         shell_sha='5a8c25a57ef2504d20db53f3008f4ff33433cc75739ba7cc68a1a5b7c1667d01'),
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
    st234 = open(P234, 'rb').read()
    shipped234 = open(os.path.join(REF, 'content4', 'tex', 'aoc02_design_04_BM_NOMIP_HQ.tex'), 'rb').read()
    assert expected == ['content4/tex/aoc02_design_04_BM_NOMIP_HQ.tex'], expected
    assert open(os.path.join(TREE, *expected[0].split('/')), 'rb').read() == st234
    assert len(st234) == len(shipped234) and st234[:20] == shipped234[:20] and st234 != shipped234
    print('picture 234: tree file == staged imgfix/234_new.tex, sha256 %s (shipped v1.9l %s), same length %d and header'
          % (sha(st234), sha(shipped234), len(st234)))
    # cover: the v1.9l #219 plate + "DLC 1.0.22" must reproduce the SHIPPED v1.9l cover byte for byte
    assert sha(open(COVER_SRC, 'rb').read()) == COVER_PLATE_SHA
    shipped = open(os.path.join(REF, *COVER_REL.split('/')), 'rb').read()
    again, old_rgba = stamped_cover(STAMP_OLD)
    print('cover: #219 plate (cover219_plate.png) + "%s" reproduces the SHIPPED v1.9l cover byte for byte: %s (sha256 %s)'
          % (STAMP_OLD, again == shipped, sha(shipped)[:16]))
    assert again == shipped, 'stamp method does not reproduce the shipped cover; stop'
    new_cover, rgba = stamped_cover(STAMP_NEW)
    open(os.path.join(TREE, *COVER_REL.split('/')), 'wb').write(new_cover)
    expected.append(COVER_REL)
    diff = np.any(np.asarray(old_rgba) != np.asarray(rgba), axis=2)
    ys, xs = np.nonzero(diff)
    print('cover "%s": %d px differ from "%s", bbox x%d-%d y%d-%d; sha256 %s'
          % (STAMP_NEW, int(diff.sum()), STAMP_OLD, xs.min(), xs.max(), ys.min(), ys.max(), sha(new_cover)[:16]))
    Image.fromarray(rgba).save(os.path.join(W, 'TGAA1-DLC-1.0.23_cover.png'))
    pair = Image.new('RGBA', (rgba.shape[1] * 2 + 10, rgba.shape[0]), (30, 30, 30, 255))
    pair.paste(Image.fromarray(old_rgba), (0, 0))
    pair.paste(Image.fromarray(rgba), (rgba.shape[1] + 10, 0))
    pair.save(os.path.join(W, 'TGAA1-DLC-1.0.23_cover_before_after.png'))
    crop = pair.crop((0, 0, pair.width, 40)).resize((pair.width * 3, 120), Image.NEAREST)
    crop.save(os.path.join(W, 'TGAA1-DLC-1.0.23_cover_stamp_3x.png'))
    changed, contents = [], set()
    for i in range(16):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(REF, 'content%d' % i), os.path.join(TREE, 'content%d' % i))
        assert not ma and not mb
        changed += ['content%d/%s' % (i, x) for x in d]
        if d:
            contents.add(i)
    print('tree vs shipped v1.9l (1.0.22): %d files differ %s; contents %s' % (len(changed), sorted(changed), sorted(contents)))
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
    assert RC.sha256_file(shell) == flavour['shell_sha'], '%s is not the shipped v1.9l / 1.0.22' % shell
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
    print('romfs vs 1.0.23 tree, all 16 contents: %d differ, %d missing-in-built, %d extra-in-built' % tuple(tot))
    assert tot == [0, 0, 0]
    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h, verify


def main():
    changed = prepare_tree()
    res = {f['name']: build_one(f, changed) for f in FLAVOURS}
    pv, ev = res['TGAA1-EN-DLC-v1.9m'][2], res['TGAA1-DLC-1.0.23'][2]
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
