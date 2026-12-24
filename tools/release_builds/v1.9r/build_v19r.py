# -*- coding: utf-8 -*-
"""Build the v1.9r candidate TGAA2 update CIA.
Start: v1.9q TGAA2-base-1.0.32.cia. Lock-fix revert: the four romfs members the six-digit fix touched
(3 sce04 gmds, chr303_jpn.arc) are replaced with v1.9p's TGAA2-base-1.0.31.cia members (proved by
cmp_members.py/cmp_text.py to differ from v1.9q ONLY in the lock-fix strings / arm texture).
Then the seven-wheel changes as in build_wheel7c_cia.py: scene/lock/lock.lcm added, ExeFS .code replaced.
Usage: python build_v19r.py <work_dir> <out.cia> [code.bin] [lock.lcm]   (defaults: code7c.bin, lock7.lcm)"""
import hashlib, os, shutil, struct, subprocess, sys
R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
from cia import Cia
import ncch as NC
from patch_code_string import exefs_files
T3 = os.path.join(R, '3dstool', '3dstool.exe')
W = (os.environ['TGAA_WORK'] + r'\wheel7')
SRC = os.path.join(R, 'Final', '_new', 'v1.9q', 'TGAA2-base-1.0.32.cia')
SRC_SHA = '0e28c869969d1def939eb4b022cdb33fe775fc1f3e25875e129011effba6e631'
PCIA = os.path.join(R, 'Final', '_superseded', 'v1.9p', 'TGAA2-base-1.0.31.cia')
PCIA_SHA = 'c16064f5ba2b7f07c385ee909027fe489acd52422609d6d9bae652af57ae6701'
REVERT = ['script/_output/_sce04_bg0500_0_check_jpn.gmd', 'script/_output/_sce04_c104_0000_jpn.gmd',
          'script/_output/_sce04_c104_0090_jpn.gmd', 'archive/chr303_jpn.arc']
CODE7 = sys.argv[3] if len(sys.argv) > 3 else os.path.join(W, 'code7c.bin')
LCM = sys.argv[4] if len(sys.argv) > 4 else os.path.join(W, 'lock7.lcm')
MU = 0x200
work, out = sys.argv[1:3]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def t3(*a):
    r = subprocess.run([T3] + list(a), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('3dstool failed: %s\n%s%s' % (a, r.stdout, r.stderr))


def romfs_tree(nc, d, tag):
    cxi = os.path.join(d, tag + '.cxi'); rfs = os.path.join(d, tag + '_romfs.bin'); tree = os.path.join(d, tag + '_tree')
    open(cxi, 'wb').write(nc)
    t3('-xtf', 'cxi', cxi, '--romfs', rfs)
    os.remove(cxi)
    t3('-xtf', 'romfs', rfs, '--romfs-dir', tree)
    return rfs, tree


assert sha(open(SRC, 'rb').read()) == SRC_SHA, 'source CIA hash mismatch'
assert sha(open(PCIA, 'rb').read()) == PCIA_SHA, 'v1.9p CIA hash mismatch'
if CODE7 == os.path.join(W, 'code7c.bin'):
    assert sha(open(CODE7, 'rb').read()) == '418c4e10904e4b04762e66ac5fd0be77f80eaf0da5d8762c8ababd973bf6974f'
print('code file', CODE7, sha(open(CODE7, 'rb').read()))
print('lcm file', LCM, sha(open(LCM, 'rb').read()))
if os.path.exists(work):
    shutil.rmtree(work)
os.makedirs(work)

c = Cia(SRC)
nc = c.contents[0]
assert nc[0x100:0x104] == b'NCCH' and nc[0x18F] & 4
ro, rs = struct.unpack_from('<II', nc, 0x1B0)
old_romfs = nc[ro * MU:(ro + rs) * MU]
print('source content0: %d B, romfs %d B' % (len(nc), len(old_romfs)))

rfs, tree = romfs_tree(nc, work, 'q')
assert not os.path.exists(os.path.join(tree, 'scene')), 'scene\\ already exists'
ctl = os.path.join(work, 'romfs_ctl.bin')
t3('-ctf', 'romfs', ctl, '--romfs-dir', tree)
print('control rebuild of UNCHANGED tree identical to extracted romfs:', open(ctl, 'rb').read() == open(rfs, 'rb').read())
os.remove(ctl)

# lock-fix revert from v1.9p
pc = Cia(PCIA)
assert bytes(pc.raw[pc.tmd + 0x18C:pc.tmd + 0x194]).hex() == '0004000e001ae200' and pc.count == 2
_, ptree = romfs_tree(pc.contents[0], work, 'p')
for m in REVERT:
    src = os.path.join(ptree, *m.split('/')); dst = os.path.join(tree, *m.split('/'))
    assert os.path.exists(dst)
    before = sha(open(dst, 'rb').read())
    shutil.copyfile(src, dst)
    print('reverted %s: %s -> %s' % (m, before[:16], sha(open(dst, 'rb').read())[:16]))

# seven-wheel lock model
os.makedirs(os.path.join(tree, 'scene', 'lock'))
shutil.copyfile(LCM, os.path.join(tree, 'scene', 'lock', 'lock.lcm'))
new_rfs = os.path.join(work, 'romfs_new.bin')
t3('-ctf', 'romfs', new_rfs, '--romfs-dir', tree)
new_romfs = open(new_rfs, 'rb').read()
print('new romfs: %d B (old %d B)' % (len(new_romfs), len(old_romfs)))
mh_old = struct.unpack_from('<I', old_romfs, 8)[0]; mh_new = struct.unpack_from('<I', new_romfs, 8)[0]
print('IVFC master hash size old %d new %d, NCCH hash region (MU) %d' % (mh_old, mh_new, NC.fields(nc)['hash_region']))
assert mh_old == mh_new, 'master hash size changed; hash region size would need to change'

d = bytearray(NC.splice(nc, new_romfs))
exo, files = exefs_files(d)
hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
code7 = open(CODE7, 'rb').read()
for i, name, start, size in files:
    if name == b'.code':
        assert size == len(code7), (size, len(code7))
        d[start:start + size] = code7
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(code7).digest()
        break
else:
    raise SystemExit('no .code')
d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
new_nc = bytes(d)

chk = c.write(out, replace={0: new_nc})
print('wrote %s: %d B, %d contents, version %d.%d.%d' % (out, os.path.getsize(out), chk.count, *chk.version()))
shutil.rmtree(work)
