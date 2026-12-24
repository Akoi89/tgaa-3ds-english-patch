# patch_touch.py IN_code7.bin OUT_code7b.bin
# Touch-rect width fix for the seven-wheel dial lock (TGAA2 3DS).
# The per-wheel tap rect is built in createWheels (0x27e6dc) from a static block at 0x5c66f0 that the
# uDialUnlockCtrl static init (0x5252fc) fills: [+8] = width 53 (step between rects and x1 of rect 0),
# [+0xc] = 180 (y max). Rect i = x [w*i, w*i + w], y [30, 180]. 53 px matched 6 wheels; 7 wheels are 45.82 px.
# Every site is checked against its expected ORIGINAL bytes before writing.
import sys, hashlib
from keystone import Ks, KS_ARCH_ARM, KS_MODE_ARM
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

B = 0x100000
# .code after make_patch.py and this script, starting from the original
# (sha256 0c3c6ad7...): the shipped one
SHIPPED = '418c4e10904e4b04762e66ac5fd0be77f80eaf0da5d8762c8ababd973bf6974f'
ks = Ks(KS_ARCH_ARM, KS_MODE_ARM)
cs = Cs(CS_ARCH_ARM, CS_MODE_ARM)

P = [
    (0x525354, '3510a0e3', 'mov r1, #0x2e',
     'static init: touch rect width/step 53 -> 46 px (stored to 0x5c66f8, read only by createWheels 0x27e718/0x27e810)'),
]

src, dst = sys.argv[1], sys.argv[2]
data = bytearray(open(src, 'rb').read())
size0 = len(data)
log = []
for va, old, new, note in P:
    off = va - B
    cur = bytes(data[off:off + 4])
    if cur != bytes.fromhex(old):
        raise SystemExit('MISMATCH at %#x: have %s want %s' % (va, cur.hex(), old))
    nb = bytes(ks.asm(new, va)[0])
    assert len(nb) == 4
    data[off:off + 4] = nb
    dis = next(cs.disasm(nb, va))
    oldd = next(cs.disasm(bytes.fromhex(old), va))
    log.append('%08x  file %07x  %s -> %s  (%s %s -> %s %s)  %s' % (
        va, off, old, nb.hex(), oldd.mnemonic, oldd.op_str, dis.mnemonic, dis.op_str, note))
assert len(data) == size0
got = hashlib.sha256(data).hexdigest()
if got != SHIPPED:
    raise SystemExit('result sha256 %s is not the shipped .code (%s); nothing written' % (got, SHIPPED))
open(dst, 'wb').write(data)
log.append('in  %s sha256 %s' % (src, hashlib.sha256(open(src, 'rb').read()).hexdigest()))
log.append('out %s sha256 %s size %d' % (dst, hashlib.sha256(data).hexdigest(), len(data)))
print('\n'.join(log))
