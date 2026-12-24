# -*- coding: utf-8 -*-
"""v1.9l TGAA2 HOME-menu banner candidate (picture #469) + its banner xdelta, built the way the shipped
TGAA2-Base-enbanner.xdelta was (= _rhdn_work/build_rhdn_patches_v15.py build_base(): banner image = the decrypted
cartridge with only the ExeFS changed, card seed zeroed in the target, encode -a -A -9 -S djw against a source whose
NCSD header 0..0x4000 is random, then prove).

  1. Apply the SHIPPED Final/_CURRENT/TGAA2-Base-enbanner.xdelta to _sources/DGS2 - Base-decrypted.cci -> cur.cci
     (the shipped banner image; proves the shipped patch still applies here).
  2. exefs_splice.py cur.cci new.cci banner=469_banner_new.bin (icon and every other ExeFS file kept).
  3. new.cci vs cur.cci: bytes differ only inside partition 0's ExeFS region and the NCCH ExeFS superblock hash;
     new.cci vs the source: p1.cfa, exheader, romfs, logo identical (3dstool), exefs differs.
  4. Banner read back out of new.cci == 469_banner_new.bin; its logo TXOB payload == 469_new.etc1a4 byte for byte.
  5. xdelta (-e -f -a -A -9 -S djw) from a copy of the source with 0..0x4000 random -> new.cci.
  6. Prove: apply to the real source; to two copies with the whole NCSD header 0..0x4000 randomised; to two copies
     with only the card seed 0x1010..0x103F randomised. Each must give new.cci byte for byte.
  7. Scan the xdelta: VCD_APPHEADER bit clear, no drive letter or local folder name literals.
  8. Banner CIA: banner_tools/cci_to_cia.py new.cci "Final/_CURRENT/TGAA2 - Base.cia" -> v1.9l/TGAA2-Base-enbanner.cia;
     banner.bin read back with ctrtool == 469_banner_new.bin.
Outputs: Final/_new/v1.9l/TGAA2-Base-enbanner.xdelta, TGAA2-Base-enbanner.cia; work in v1.9l_work/banner/.
    python -B build_banner_t2.py
"""
import hashlib, os, shutil, struct, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
R = os.environ['TGAA_ROOT']
BT = os.path.join(R, 'banner_tools')
sys.path.insert(0, BT)
import importlib.util   # noqa: E402
spec = importlib.util.spec_from_file_location('bb2', os.path.join(BT, 'banner_build2.py'))
bb2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(bb2)

T3 = os.path.join(R, '3dstool', '3dstool.exe')
CT = os.path.join(R, 'ctrtool.exe')
XD = os.path.join(R, 'patches', 'xdelta3.exe')
SEED_OFF, SEED_LEN = 0x1010, 0x30
BIG = '1073741824'
SRC = os.path.join(R, '_sources', 'DGS2 - Base-decrypted.cci')
CUR_XD = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-Base-enbanner.xdelta')
CUR_XD_SHA = '941fe17b998474a217963afa283258f19c1cfc5cd46120ba3450fa95b0a4cdd0'
REF_CIA = os.path.join(R, 'Final', '_CURRENT', 'TGAA2 - Base.cia')
NEWBIN = os.path.join(R, '_gaps', 'image_fix_20261009', 'T2', '469_banner_new.bin')
NEWPAY = os.path.join(R, '_gaps', 'image_fix_20261009', 'T2', '469_new.etc1a4')
W = os.path.join(R, 'Final', '_new', 'v1.9l_work', 'banner')
OUTD = os.path.join(R, 'Final', '_new', 'v1.9l')
OUT_XD = os.path.join(OUTD, 'TGAA2-Base-enbanner.xdelta')
OUT_CIA = os.path.join(OUTD, 'TGAA2-Base-enbanner.cia')
MU = 0x200


def run(*a, cwd=None):
    a = [os.path.normpath(str(x)) if ('/' in str(x) or '\\' in str(x)) else str(x) for x in a]
    r = subprocess.run(a, capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        raise SystemExit('FAILED (%d): %s\n%s\n%s' % (r.returncode, ' '.join(a), r.stdout, r.stderr))
    return r.stdout


def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def same(a, b):
    return os.path.getsize(a) == os.path.getsize(b) and sha_file(a) == sha_file(b)


def randomised(src, path, regions):
    shutil.copyfile(src, path)
    with open(path, 'r+b') as f:
        for off, n in regions:
            f.seek(off); f.write(os.urandom(n))
    return path


def exefs_info(path):
    with open(path, 'rb') as f:
        h = f.read(0x4000 + 0x200)
        p0 = struct.unpack_from('<I', h, 0x120)[0] * MU
        f.seek(p0); n = f.read(0x200)
        ex_off, ex_size = struct.unpack_from('<II', n, 0x1A0)
        base = p0 + ex_off * MU
        f.seek(base); hdr = f.read(0x200)
        files = {}
        for i in range(10):
            name = hdr[i * 16:i * 16 + 8].rstrip(b'\0')
            off, size = struct.unpack_from('<II', hdr, i * 16 + 8)
            if name:
                f.seek(base + 0x200 + off); files[name] = f.read(size)
    return p0, base, ex_size * MU, files


def diff_ranges(a, b, chunk=1 << 22):
    out = []
    with open(a, 'rb') as fa, open(b, 'rb') as fb:
        pos = 0
        while True:
            x, y = fa.read(chunk), fb.read(chunk)
            if not x and not y:
                break
            if x != y:
                for i in range(min(len(x), len(y))):
                    if x[i] != y[i]:
                        if out and out[-1][1] == pos + i:
                            out[-1][1] += 1
                        else:
                            out.append([pos + i, pos + i + 1])
            pos += len(x)
    return out


def logo_payload(binbytes):
    offs = struct.unpack_from('<14I', binbytes, 8); cw = struct.unpack_from('<I', binbytes, 0x84)[0]
    ends = [o for o in offs if o] + [cw]
    d = bb2.unlz(binbytes[offs[0]:ends[1]])
    o, fmt, n, data = bb2.txob(bytearray(d), (256, 256), 13)
    return bytes(d[data:data + n])


def main():
    os.makedirs(W, exist_ok=True); os.makedirs(OUTD, exist_ok=True)
    assert sha_file(CUR_XD) == CUR_XD_SHA, 'shipped banner xdelta is not 941fe17b'
    print('source', SRC, os.path.getsize(SRC), 'bytes, sha256', sha_file(SRC))
    print('shipped banner xdelta sha256 OK', CUR_XD_SHA)
    cur = os.path.join(W, 'cur.cci')
    run(XD, '-d', '-f', '-B', BIG, '-s', SRC, CUR_XD, cur)
    print('1. shipped xdelta applied to the source -> cur.cci, %d bytes, sha256 %s' % (os.path.getsize(cur), sha_file(cur)))
    with open(cur, 'rb') as f:
        f.seek(SEED_OFF); print('   cur.cci card seed zeroed: %s' % (f.read(SEED_LEN) == bytes(SEED_LEN)))

    new = os.path.join(W, 'new.cci')
    print(run(sys.executable, '-B', os.path.join(BT, 'exefs_splice.py'), cur, new, 'banner=' + NEWBIN, cwd=W).strip())
    p0, base, ex_size, fcur = exefs_info(cur)
    _, _, _, fnew = exefs_info(new)
    print('2. ExeFS files cur: %s' % {k.decode(): len(v) for k, v in fcur.items()})
    print('   ExeFS files new: %s' % {k.decode(): len(v) for k, v in fnew.items()})
    for k in fcur:
        if k != b'banner':
            assert fcur[k] == fnew[k], 'ExeFS %s changed' % k
    print('   every ExeFS file other than banner byte-identical: True')
    dr = diff_ranges(cur, new)
    allowed = [(base, base + ex_size), (p0 + 0x1C0, p0 + 0x1E0)]
    bad = [r for r in dr if not any(r[0] >= lo and r[1] <= hi for lo, hi in allowed)]
    print('3. new.cci vs cur.cci: %d differing ranges, %d bytes, span 0x%X-0x%X; outside ExeFS region / superblock hash: %s'
          % (len(dr), sum(b - a for a, b in dr), dr[0][0], dr[-1][1], bad))
    assert not bad and os.path.getsize(cur) == os.path.getsize(new)

    w3 = os.path.join(W, '_parts'); shutil.rmtree(w3, ignore_errors=True)
    for tagn, p in (('a', SRC), ('b', new)):
        d = os.path.join(w3, tagn); os.makedirs(d)
        run(T3, '-xtf', 'cci', p, '-0', d + '/p0.cxi', '-1', d + '/p1.cfa')
        run(T3, '-xtf', 'cxi', d + '/p0.cxi', '--exh', d + '/exh.bin', '--exefs', d + '/exefs.bin',
            '--romfs', d + '/romfs.bin', '--logo', d + '/logo.bin')
        os.remove(d + '/p0.cxi')
    res = {f: same(w3 + '/a/' + f, w3 + '/b/' + f) for f in ('p1.cfa', 'exh.bin', 'romfs.bin', 'logo.bin', 'exefs.bin')}
    print('   new.cci vs SOURCE (3dstool): identical %s' % res)
    assert all(res[f] for f in ('p1.cfa', 'exh.bin', 'romfs.bin', 'logo.bin')) and not res['exefs.bin']
    shutil.rmtree(w3)
    info = run(CT, '-i', new)
    assert 'Crypto Key           None' in info, 'banner CCI is not NoCrypto'

    nb = open(NEWBIN, 'rb').read()
    print('4. banner in new.cci == 469_banner_new.bin: %s (%d bytes, sha256 %s; shipped banner %d bytes)'
          % (fnew[b'banner'] == nb, len(nb), hashlib.sha256(nb).hexdigest(), len(fcur[b'banner'])))
    assert fnew[b'banner'] == nb
    pay = logo_payload(fnew[b'banner'])
    print('   logo TXOB payload read back (LZ11 decode) == 469_new.etc1a4 byte for byte: %s (%d bytes)'
          % (pay == open(NEWPAY, 'rb').read(), len(pay)))
    assert pay == open(NEWPAY, 'rb').read()
    print('   logo payload differs from the shipped banner logo: %s' % (pay != logo_payload(fcur[b'banner'])))

    enc = randomised(SRC, os.path.join(W, 'enc_src.bin'), [(0, 0x4000)])
    if os.path.exists(OUT_XD):
        os.remove(OUT_XD)
    run(XD, '-e', '-f', '-a', '-A', '-9', '-S', 'djw', '-B', BIG, '-s', enc, new, OUT_XD)
    os.remove(enc)
    print('5. encoded %s: %d bytes, sha256 %s' % (OUT_XD, os.path.getsize(OUT_XD), sha_file(OUT_XD)))

    chk = os.path.join(W, 'applied.cci')
    cases = [('real decrypted source', None)] + [('whole NCSD header 0..0x4000 randomised #%d' % i, [(0, 0x4000)]) for i in (1, 2)] \
        + [('card seed 0x1010..0x103F randomised #%d' % i, [(SEED_OFF, SEED_LEN)]) for i in (1, 2)]
    for label, regs in cases:
        s = SRC if regs is None else randomised(SRC, os.path.join(W, 'pert_src.bin'), regs)
        run(XD, '-d', '-f', '-B', BIG, '-s', s, OUT_XD, chk)
        ok = same(chk, new)
        print('6. apply to %s -> output == new.cci: %s' % (label, ok))
        assert ok
        if regs is not None:
            os.remove(s)
    os.remove(chk)

    raw = open(OUT_XD, 'rb').read()
    hdr_ind = raw[4]
    root = os.path.normpath(os.environ['TGAA_ROOT'])   # local folder names that must not appear in the patch
    local = [os.path.splitdrive(root)[0] + os.sep, os.path.basename(os.path.dirname(root)), os.path.basename(root)]
    lits = [x.encode() for x in local if x] + [b'_sources', b'decrypted']
    found = {l.decode(): raw.count(l) for l in lits}
    print('7. xdelta header indicator 0x%02X, VCD_APPHEADER (0x04) set: %s; literal scan %s' % (hdr_ind, bool(hdr_ind & 4), found))
    assert not (hdr_ind & 4) and not any(found.values())

    if os.path.exists(OUT_CIA):
        os.remove(OUT_CIA)
    print(run(sys.executable, '-B', os.path.join(BT, 'cci_to_cia.py'), new, REF_CIA, OUT_CIA, cwd=W).strip()[-600:])
    tmp = os.path.join(W, '_v'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    subprocess.run([CT, '--contents=' + os.path.join(tmp, 'c'), OUT_CIA], capture_output=True)
    c0 = [f for f in os.listdir(tmp) if f.startswith('c.0000')][0]
    subprocess.run([CT, '--exefsdir=' + os.path.join(tmp, 'x'), os.path.join(tmp, c0)], capture_output=True)
    okc = open(os.path.join(tmp, 'x', 'banner.bin'), 'rb').read() == nb
    oki = open(os.path.join(tmp, 'x', 'icon.bin'), 'rb').read() == fcur[b'icon']
    shutil.rmtree(tmp)
    print('8. banner CIA %s: %d bytes, sha256 %s; ctrtool banner.bin == 469_banner_new.bin: %s; icon == shipped: %s'
          % (OUT_CIA, os.path.getsize(OUT_CIA), sha_file(OUT_CIA), okc, oki))
    assert okc and oki
    print('new.cci (kept in banner/, the image the xdelta produces): %d bytes, sha256 %s' % (os.path.getsize(new), sha_file(new)))
    os.remove(cur)
    print('ALL BANNER CHECKS PASSED')


if __name__ == '__main__':
    main()
