# -*- coding: utf-8 -*-
"""TGAA2 DLC 1.0.16 (v1.9l), both forms, = the shipped v1.9h pair (Final/_CURRENT, TMD 1.0.15)
  TGAA2-EN-DLC-v1.9h.cia (NoCrypto, sha256 d6fe0ed9...) -> Final/_new/v1.9l/TGAA2-EN-DLC-v1.9l.cia
  TGAA2-DLC-1.0.15.cia   (NCCH crypto on 1-2, 280b2de5...) -> Final/_new/v1.9l/TGAA2-DLC-1.0.16.cia
with: picture #463 (fix_t2dlc/content2, dlc_scenario01) and the costume-pack banner restamped "DLC 1.0.16".

Recipe = Final/_new/v1.9f_work/BUILD_LOG_dlc2.md (dlc_story_audit/build_tgaa2_dlc_1014.py), retargeted:
  - tree = fresh extraction of the shipped EN form (fresh_t2dlc) + fix gmds + banner.
  - banner: testimony_pipeline/stamp_dlc_banners.py "DLC 1.0.15" must reproduce the SHIPPED 1.0.15 banner byte for
    byte, then "DLC 1.0.16".
  - VERSION: file 1.0.N = TMD 1.0.N up to 1.0.15 (0x040F, the last 4-bit micro). v1.9l: file 1.0.16 declares TMD
    (1, 1, 0) = 0x0410, the smallest encodable version above 1.0.15.
  - CHANGED contents asserted == [1, 2]; content 0 byte-identical to the shell.

    python -B build_t2dlc.py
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
from tex_rgba8 import decode_rgba8                     # noqa: E402

MU = 0x200
W = os.path.join(R, 'Final', '_new', 'v1.9l_work')
REF = os.path.join(W, 'fresh_t2dlc')
FIX = os.path.join(W, 'fix_t2dlc')
TREE = os.path.join(W, 'tree_t2dlc')
WORKROOT = os.path.join(W, 'build_t2dlc')
STAMP_SCRATCH = os.path.join(W, 'stamp_scratch_t2')
OUT_ROOT = os.path.join(R, 'Final', '_new', 'v1.9l')
OLD_V, NEW_V = (1, 0, 15), (1, 1, 0)      # v1.9l: 1.0.16 is not encodable (micro is 4 bits); next value up = 1.1.0 = 0x0410
STAMP_OLD, STAMP_NEW = 'DLC 1.0.15', 'DLC 1.0.16'
BANNER_SRC = os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc')
BAN_REL = 'content1/dlc_costumepack_BM_NOMIP_HQ.tex'
DRAW = (24, 8, 423, 247)            # banner drawable area (stamp_dlc_banners.py)
STAMP_BOX = (350, 233, 418, 244)    # the 1.0.15 script's box incl. its +1 px for the wider final digit
FLAVOURS = [
    dict(name='TGAA2-EN-DLC-v1.9l', shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA2-EN-DLC-v1.9h.cia'),
         shell_sha='d6fe0ed958fe583dc83b3be50c368974dcaf518d7fd6cf36bd781ecb1be271cc'),
    dict(name='TGAA2-DLC-1.0.16', shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA2-DLC-1.0.15.cia'),
         shell_sha='280b2de55bfda0603d1b2709964d577657af4524b92183fe2ed914bfd19a4a19'),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run_stamp(out_dir, text):
    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'stamp_dlc_banners.py'),
                        BANNER_SRC, out_dir, text], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    if r.returncode:
        raise SystemExit('stamp_dlc_banners.py failed')
    return open(os.path.join(out_dir, 'cost', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()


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
    shipped = open(os.path.join(REF, *BAN_REL.split('/')), 'rb').read()
    repro = run_stamp(os.path.join(STAMP_SCRATCH, '_repro_1015'), STAMP_OLD)
    print('banner: "%s" reproduces the SHIPPED 1.0.15 banner byte for byte: %s (%d bytes, sha256 %s)'
          % (STAMP_OLD, repro == shipped, len(shipped), sha(shipped)[:16]))
    assert repro == shipped, 'stamp mechanism no longer reproduces the shipped banner; stop'
    newban = run_stamp(os.path.join(STAMP_SCRATCH, '_1016'), STAMP_NEW)
    open(os.path.join(TREE, *BAN_REL.split('/')), 'wb').write(newban)
    expected.append(BAN_REL)
    changed, contents = [], set()
    for i in range(3):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(REF, 'content%d' % i), os.path.join(TREE, 'content%d' % i))
        assert not ma and not mb
        changed += ['content%d/%s' % (i, x) for x in d]
        if d:
            contents.add(i)
    print('tree vs shipped 1.0.15: %d files differ %s; contents %s' % (len(changed), sorted(changed), sorted(contents)))
    assert sorted(changed) == sorted(expected) and sorted(contents) == [1, 2]
    render_stamp(shipped, newban)
    return sorted(contents)


def render_stamp(old, new):
    rgbS, aS = decode_rgba8(old)
    rgbN, aN = decode_rgba8(new)
    diff = (np.abs(rgbS.astype(int) - rgbN.astype(int)).max(axis=2) > 0) | (aS != aN)
    ys, xs = np.nonzero(diff)

    def outside_of(box):
        x0, y0, x1, y1 = box
        m = np.zeros(diff.shape, bool)
        m[y0:y1 + 1, x0:x1 + 1] = True
        return int((diff & ~m).sum())
    a0 = int((diff & (aS == 0)).sum())
    print('banner pixel diff: %d changed, bbox x%d-%d y%d-%d; outside stamp box %s: %d; outside drawable %s: %d; '
          'alpha-0 pixels changed %d' % (int(diff.sum()), xs.min(), xs.max(), ys.min(), ys.max(), STAMP_BOX,
                                         outside_of(STAMP_BOX), DRAW, outside_of(DRAW), a0))
    assert outside_of(STAMP_BOX) == 0 and outside_of(DRAW) == 0 and a0 == 0
    cy0, cy1, cx0, cx1 = 225, 250, 340, 425
    before = Image.fromarray(np.dstack([rgbS, aS])[cy0:cy1, cx0:cx1]).convert('RGB')
    after = Image.fromarray(np.dstack([rgbN, aN])[cy0:cy1, cx0:cx1]).convert('RGB')
    pair = Image.new('RGB', (before.width * 2 + 8, before.height), (0, 0, 0))
    pair.paste(before, (0, 0)); pair.paste(after, (before.width + 8, 0))
    pair.resize((pair.width * 4, pair.height * 4), Image.NEAREST).save(
        os.path.join(W, 'TGAA2-DLC-1.0.16_stamp_before_after_4x.png'))
    Image.fromarray(np.dstack([rgbN, aN])).convert('RGB').save(os.path.join(W, 'TGAA2-DLC-1.0.16_costume_banner.png'))
    print('renders: TGAA2-DLC-1.0.16_stamp_before_after_4x.png, TGAA2-DLC-1.0.16_costume_banner.png')


def build_one(flavour, changed):
    name, shell = flavour['name'], flavour['shell']
    out = os.path.join(OUT_ROOT, '%s.cia' % name)
    work = os.path.join(WORKROOT, name, 'tree')
    verify = os.path.join(WORKROOT, 'verify', name)
    os.makedirs(OUT_ROOT, exist_ok=True)
    if os.path.isdir(os.path.join(WORKROOT, name)):
        shutil.rmtree(os.path.join(WORKROOT, name))
    assert RC.sha256_file(shell) == flavour['shell_sha'], '%s is not the shipped 1.0.15' % shell
    shell_c = Cia(shell)
    assert shell_c.version() == OLD_V and shell_c.count == 3, (shell_c.version(), shell_c.count)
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
        print('  content %d NCCH flags[7] shell 0x%02X built 0x%02X' % (i, a[0x18F], b[0x18F]))
        assert a[0x18B:0x190] == b[0x18B:0x190], 'crypto flags changed on content %d' % i
        if i not in changed:
            assert a == b, 'content %d changed but was not in the replace set' % i
            print('  content %d (untouched) byte-identical to shell: True' % i)
    for i in changed:
        a, b = shell_c.contents[i], out_c.contents[i]
        romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
        outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
        hf = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
        bad = [x for x in outside if not any(x[0] >= lo and x[1] <= hi for lo, hi in hf)]
        print('  content %d size %d -> %d  header diffs outside romfs %s unexpected %s' % (i, len(a), len(b), outside, bad))
        assert not bad
    RC.extract_cia(out, verify)
    tot = [0, 0, 0]
    for i in range(3):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(TREE, 'content%d' % i), os.path.join(verify, 'content%d' % i))
        tot[0] += len(d); tot[1] += len(ma); tot[2] += len(mb)
    print('romfs vs 1.0.16 tree, all 3 contents: %d differ, %d missing-in-built, %d extra-in-built' % tuple(tot))
    assert tot == [0, 0, 0]
    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h, verify


def main():
    changed = prepare_tree()
    res = {f['name']: build_one(f, changed) for f in FLAVOURS}
    pv, ev = res['TGAA2-EN-DLC-v1.9l'][2], res['TGAA2-DLC-1.0.16'][2]
    tot = [0, 0, 0]
    for i in range(3):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(pv, 'content%d' % i), os.path.join(ev, 'content%d' % i))
        tot[0] += len(d); tot[1] += len(ma); tot[2] += len(mb)
    print('plain vs encrypted form, romfs identical: %d differ, %d missing, %d extra (3 contents)' % tuple(tot))
    assert tot == [0, 0, 0]
    print('\nALL CHECKS PASSED')
    for name, (out, h, _) in res.items():
        print('%s  sha256 %s  %d bytes' % (out, h, os.path.getsize(out)))


if __name__ == '__main__':
    main()
