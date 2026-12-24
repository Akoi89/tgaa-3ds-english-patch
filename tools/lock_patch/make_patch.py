# make_patch.py IN_code.bin OUT_code.bin
# Seven-wheel dial lock patch for TGAA2 (DGS2) English update 1.0.32 code.bin (== official EN v2.3.3 code).
# Every site is checked against its expected ORIGINAL bytes before writing.
import sys, struct, hashlib
from keystone import Ks, KS_ARCH_ARM, KS_MODE_ARM
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

B = 0x100000
ks = Ks(KS_ARCH_ARM, KS_MODE_ARM)
cs = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def asm(src, va):
    enc, _ = ks.asm(src, va)
    return bytes(enc)

def f32(x):
    return struct.pack('<f', x)

# camera: 0.7836 -> 0.9 deg (lock.lcm); visible width = 2*2223.0935*tan(fov/2)
import math
def vis(fov):
    return 2 * 2223.0935 * math.tan(math.radians(fov / 2))
OLD_FOV = struct.unpack('<f', bytes.fromhex('c597483f'))[0]
NEW_FOV = 0.9
W6, W7 = vis(OLD_FOV), vis(NEW_FOV)
SPACING_PX = 5.0 / W7 * 320.0                    # cursor px per wheel (old: 53.0 for 5/W6*320 = 52.6)
OLD_X0 = -12.5 / W6 * 320.0                      # wheel 0 screen x vs centre (old)
NEW_X0 = -15.0 / W7 * 320.0
# The shipped value. NEW_X0 - OLD_X0 (-5.89) was only the first estimate.
DELTA = -2.4
CAVE = 0x569f80

# (va, old_hex, new_bytes or asm text, note)
P = [
    # A. object size 0xf0 -> 0x100 (factory + DTI)
    (0x27de04, 'f060a0e3', 'mov r6, #0x100', 'factory alloc size'),
    (0x525328, 'f030a0e3', 'mov r3, #0x100', 'DTI size uDialUnlockCtrl'),
    # B. wheel-handle array count 6 -> 7 (vec ctor / vec dtor)
    (0x27ebb0, '0630a0e3', 'mov r3, #7', 'ctor __aeabi_vec_ctor count'),
    (0x27ede4, '0630a0e3', 'mov r3, #7', 'dtor __aeabi_vec_dtor count'),
    # C. move the lock-model handle from +0x90 to +0xf0 (+0x9c -> +0xfc)
    (0x27ebc8, '645080e5', 'str r5, [r0, #0xc4]', 'ctor: handle+4 (obj+0xf4)'),
    (0x27ebd0, '606080e2', 'add r6, r0, #0xc0', 'ctor: handle base (obj+0xf0)'),
    (0x27ebd4, '685080e5', 'str r5, [r0, #0xc8]', 'ctor: handle+8 (obj+0xf8)'),
    (0x27e3bc, '9c6094e5', 'ldr r6, [r4, #0xfc]', 'init'),
    (0x27e4e8, '9c0094e5', 'ldr r0, [r4, #0xfc]', 'release'),
    (0x27e504, '9c0084e5', 'str r0, [r4, #0xfc]', 'release'),
    (0x27e880, '90b084e2', 'add fp, r4, #0xf0', 'createWheels: lock model handle'),
    (0x27e8ec, '9c0094e5', 'ldr r0, [r4, #0xfc]', 'createWheels'),
    (0x27e908, '9c2094e5', 'ldr r2, [r4, #0xfc]', 'createWheels'),
    (0x27eae0, '9ca094e5', 'ldr sl, [r4, #0xfc]', 'createWheels'),
    (0x27ed5c, '9c0094e5', 'ldr r0, [r4, #0xfc]', 'dtor'),
    (0x27ed78, '9c0084e5', 'str r0, [r4, #0xfc]', 'dtor'),
    (0x27edc8, '905084e2', 'add r5, r4, #0xf0', 'dtor'),
    (0x27edcc, '900084e5', 'str r0, [r4, #0xf0]', 'dtor'),
    # D. per-wheel loops 6 -> 7
    (0x27d744, '060052e3', 'cmp r2, #7', 'allStopped'),
    (0x27da98, '060055e3', 'cmp r5, #7', 'touch hit loop'),
    (0x27db04, '060053e3', 'cmp r3, #7', 'setVisible'),
    (0x27e430, '060055e3', 'cmp r5, #7', 'init reset wheels'),
    (0x27e4e0, '060055e3', 'cmp r5, #7', 'release wheels'),
    (0x27e5f8, '060051e3', 'cmp r1, #7', 'update: any wheel moving'),
    (0x27e648, '060056e3', 'cmp r6, #7', 'update: reset wheels'),
    (0x27e6c8, '060052e3', 'cmp r2, #7', 'update: any wheel moving'),
    (0x27e850, '060059e3', 'cmp sb, #7', 'createWheels loop'),
    (0x27eb54, '060058e3', 'cmp r8, #7', 'createWheels reset loop'),
    (0x27eca4, '060051e3', 'cmp r1, #7', 'ctor clear loop'),
    (0x27ed54, '060055e3', 'cmp r5, #7', 'dtor kill loop'),
    # E. cursor right clamp: index >= 6 -> 5  becomes  >= 7 -> 6
    (0x27dbd8, '060051e3', 'cmp r1, #7', 'cursor clamp'),
    (0x27dbdc, '0500a0a3', 'movge r0, #6', 'cursor clamp value'),
    # F. answer check loops start at the last wheel
    (0x27dd78, '0520a0e3', 'mov r2, #6', 'check (pad path)'),
    (0x27e318, '0520a0e3', 'mov r2, #6', 'checkAnswer'),
    # G. answer 523104 -> 5231045
    (0x27ecd0, '60fb0700', struct.pack('<I', 5231045), 'answer literal'),
    # H. first wheel x 12.5 -> 15.0 (spacing 5.0 kept)
    (0x27ea20, '00004841', f32(15.0), 'wheel 0 x'),
    # I. cursor spacing 53.0 -> 5/W7*320
    (0x27ece4, '00005442', f32(round(SPACING_PX, 2)), 'cursor px per wheel'),
    # J. cursor base shift via cave: vmul -> bl cave
    (0x27e5a8, '800a20ee', 'bl #0x%x' % CAVE, 'cursor x = spacing*idx + delta'),
    (CAVE, '00' * 20, None, 'cave'),
]

def cave_bytes():
    src = 'vmul.f32 s0, s1, s0; vldr s2, [pc, #4]; vadd.f32 s0, s0, s2; bx lr'
    return asm(src, CAVE) + f32(round(DELTA, 2))

def main():
    src, dst = sys.argv[1], sys.argv[2]
    c = bytearray(open(src, 'rb').read())
    print('in  sha256', hashlib.sha256(c).hexdigest())
    print('W6 %.3f W7 %.3f spacing %.2f px (old 53.0) old x0 %.2f new x0 %.2f delta %.2f px'
          % (W6, W7, SPACING_PX, OLD_X0, NEW_X0, DELTA))
    for va, old, new, note in P:
        o = va - B
        ob = bytes.fromhex(old)
        if bytes(c[o:o + len(ob)]) != ob:
            raise SystemExit('MISMATCH at %#x (%s): have %s want %s' % (va, note, c[o:o + len(ob)].hex(), old))
        if new is None:
            nb = cave_bytes()
        elif isinstance(new, str):
            nb = asm(new, va)
        else:
            nb = new
        if va != CAVE:
            assert len(nb) == len(ob), (hex(va), nb.hex())
        c[o:o + len(nb)] = nb
        dis = '; '.join('%s %s' % (i.mnemonic, i.op_str) for i in cs.disasm(nb, va)) if va not in (0x27ecd0, 0x27ea20, 0x27ece4) else ''
        print('%#08x file %#07x  %s -> %s  %-28s %s' % (va, o, old[:16], nb.hex(), note, dis))
    open(dst, 'wb').write(c)
    print('out sha256', hashlib.sha256(c).hexdigest(), 'sites', len(P))

if __name__ == '__main__':
    main()
