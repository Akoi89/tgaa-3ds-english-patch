# -*- coding: utf-8 -*-
"""Replace one same-length string inside an update CIA's .code, repairing the hash chain.

    python patch_code_string.py <in.cia> <out.cia> "ENG 3.2.0" "ENG 3.2.1"

WHY THIS EXISTS
`TGAA1-base-3.2.1.cia` (released as v1.4) was an icon-only rebuild of 3.2.0, and the
version the title screen paints is a literal in .code, so it shipped saying `ENG 3.2.0`
while every document said 3.2.1. Same class of defect as the DLC cover stamp: the number
a build SHOWS was never checked against the number it IS.

The string must occur exactly once and the replacement must be the same length. Hash
chain: ExeFS per-file hash (header, file 0 last), NCCH ExeFS superblock hash at 0x1C0,
then the CIA/TMD chain via cia.Cia.write. Written to <out.cia>.part, re-read and
verified, and only then renamed to <out.cia>.
"""
import hashlib
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cia import Cia   # noqa: E402

MU = 0x200


def exefs_files(ncch):
    exo = struct.unpack_from('<I', ncch, 0x1A0)[0] * MU
    hdr = ncch[exo:exo + 0x200]
    out = []
    for i in range(10):
        name = hdr[i * 16:i * 16 + 8].split(b'\0')[0]
        o, s = struct.unpack_from('<II', hdr, i * 16 + 8)
        if name:
            out.append((i, name, exo + 0x200 + o, s))
    return exo, out


def patch(ncch, old, new):
    d = bytearray(ncch)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content is not NoCrypto'
    exo, files = exefs_files(d)
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytes(d[start:start + size])
        n = code.count(old)
        assert n == 1, '%r occurs %d times in .code, need exactly 1' % (old, n)
        code = code.replace(old, new)
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(code).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def verify(ncch, new):
    exo, files = exefs_files(ncch)
    hreg = struct.unpack_from('<I', ncch, 0x1A8)[0] * MU
    ok_sb = hashlib.sha256(ncch[exo:exo + hreg]).digest() == ncch[0x1C0:0x1E0]
    for i, name, start, size in files:
        blob = ncch[start:start + size]
        ok_file = hashlib.sha256(blob).digest() == ncch[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20]
        assert ok_file, 'ExeFS hash bad for %r' % name
        if name == b'.code':
            assert blob.count(new) == 1, 'replacement not found once in .code'
    assert ok_sb, 'ExeFS superblock hash bad'


def main():
    src, out, old, new = sys.argv[1:5]
    old, new = old.encode(), new.encode()
    assert len(old) == len(new), 'replacement must be the same length'
    c = Cia(src)
    new0 = patch(c.contents[0], old, new)
    part = out + '.part'
    if os.path.lexists(part):
        raise SystemExit('refusing: %s already exists; remove it first' % part)
    open(part, 'xb').close()        # claim the name: ours to delete from here on
    try:
        c.write(part, replace={0: new0})
        v = Cia(part)
        verify(v.contents[0], new)
        os.replace(part, out)
    finally:
        if os.path.lexists(part):   # still there only if something failed
            os.remove(part)
    print('%s: version %d.%d.%d, .code now carries %r, ExeFS file and superblock hashes OK, TMD chain re-verified'
          % (os.path.basename(out), *v.version(), new))


if __name__ == '__main__':
    main()
