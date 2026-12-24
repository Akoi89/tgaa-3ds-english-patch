# -*- coding: utf-8 -*-
"""Rewrite a CIA so every NCCH content is NoCrypto (plaintext), byte-exact in size.

Why: my DLC CIAs keep Capcom's contents AES-encrypted inside the NCCH (flag 7 bit 2
clear) although the CIA/TMD layer says "not encrypted". An xdelta against the user's
DECRYPTED dump therefore matches nothing. Setting NoCrypto and writing the plaintext
romfs at the same offset keeps every size and every NCCH hash (hashes are over
plaintext), so cia.py only has to recompute the TMD content hashes.

Usage: python nocrypto_cia.py in.cia out.cia
Needs: 3dstool (THREEDSTOOL, else TGAA_ROOT/3dstool/3dstool.exe; does the AES with its built-in retail keyX).
"""
import os, struct, subprocess, sys, tempfile, shutil, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cia import Cia

HERE = os.path.dirname(os.path.abspath(__file__))
T3 = os.environ.get('THREEDSTOOL') or os.path.join(
    os.environ.get('TGAA_ROOT', os.path.join(HERE, '..')), '3dstool', '3dstool.exe')


def nocrypto(blob, idx, tmp):
    hdr = bytearray(blob[:0x200])
    assert hdr[0x100:0x104] == b'NCCH', 'content %d is not NCCH' % idx
    flags = hdr[0x188:0x190]
    if flags[7] & 4:
        return bytes(blob), 'already NoCrypto'
    assert flags[7] & 0x20 == 0, 'content %d uses seed crypto' % idx
    exh_size = struct.unpack_from('<I', hdr, 0x180)[0]
    exefs_off = struct.unpack_from('<I', hdr, 0x1A0)[0] * 0x200
    exefs_sz = struct.unpack_from('<I', hdr, 0x1A4)[0] * 0x200
    romfs_off = struct.unpack_from('<I', hdr, 0x1B0)[0] * 0x200
    romfs_sz = struct.unpack_from('<I', hdr, 0x1B4)[0] * 0x200
    assert exh_size == 0 and exefs_sz == 0, 'content %d is a CXI; only CFA handled' % idx
    src = os.path.join(tmp, 'c%d.cfa' % idx)
    open(src, 'wb').write(blob)
    rom = os.path.join(tmp, 'c%d.romfs' % idx)
    r = subprocess.run([T3, '-xtf', 'cfa', src, '--romfs', rom], capture_output=True, text=True)
    if r.returncode or not os.path.exists(rom):
        raise SystemExit('3dstool failed on content %d: %s %s' % (idx, r.stdout, r.stderr))
    plain = open(rom, 'rb').read()
    assert len(plain) == romfs_sz, 'romfs size %d != header %d' % (len(plain), romfs_sz)
    # the romfs superblock hash in the header is over the first hash-region bytes of plaintext
    hreg = struct.unpack_from('<I', hdr, 0x1B8)[0] * 0x200
    assert hashlib.sha256(plain[:hreg]).digest() == bytes(hdr[0x1E0:0x200]), 'romfs superblock hash mismatch on %d' % idx
    hdr[0x18F] |= 4
    out = bytearray(blob)
    out[:0x200] = hdr
    out[romfs_off:romfs_off + romfs_sz] = plain
    assert len(out) == len(blob)
    return bytes(out), 'decrypted %d bytes of romfs' % romfs_sz


def main(src, dst):
    if os.path.exists(dst) and os.path.samefile(src, dst):
        raise SystemExit('the output is the same file as the input: %s' % src)
    part = dst + '.part'
    if os.path.lexists(part):
        raise SystemExit('%s already exists, move it away first' % part)
    c = Cia(src)
    tmp = tempfile.mkdtemp(prefix='nocrypto_')
    rep = {}
    try:
        for i, blob in enumerate(c.contents):
            nb, why = nocrypto(blob, i, tmp)
            print('content %2d: %s' % (i, why))
            if nb != blob:
                rep[i] = nb
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    try:
        chk = c.write(part, replace=rep)
        os.replace(part, dst)
    finally:
        if os.path.lexists(part):
            os.remove(part)
    print('wrote %s: %d contents, version %d.%d.%d, size %d (in %d)' % (
        dst, chk.count, chk.version()[0], chk.version()[1], chk.version()[2],
        os.path.getsize(dst), os.path.getsize(src)))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
