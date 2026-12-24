"""Build the installable CIA of one proven CCI target and verify it.

    python build_cia.py TGAA1 A|B

Env: TGAA_ROOT (needed), TGAA_MANUAL_OUT (default TGAA_ROOT/_manual_build). Needs cci_to_cia_mk016.py beside it.
"""
import hashlib, os, re, shutil, struct, subprocess, sys

R = os.environ['TGAA_ROOT']
J = os.environ.get('TGAA_MANUAL_OUT') or os.path.join(R, '_manual_build')
CT = R + r'\ctrtool.exe'
CUR = R + r'\Final\_CURRENT'
C2C = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cci_to_cia_mk016.py')   # makerom v0.16 (v0.19 ignores -ver)
REF = {'TGAA1': CUR + r'\TGAA1 - Base.cia', 'TGAA2': CUR + r'\TGAA2 - Base.cia'}
TID = {'TGAA1': '000400000014ad00', 'TGAA2': '00040000001ae200'}
VER = {'TGAA1': 0, 'TGAA2': 32}


def sha(p, off=0, n=None):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        f.seek(off)
        left = n
        while True:
            b = f.read((1 << 24) if left is None else min(1 << 24, left))
            if not b:
                break
            h.update(b)
            if left is not None:
                left -= len(b)
    return h.hexdigest()


def main(g, v):
    name = '%s-Base-%s' % (g, 'enmanual' if v == 'A' else 'enbanner-enmanual')
    cci = J + '\\' + name + '.cci'
    cia = J + '\\' + name + '.cia'
    cia2 = J + '\\' + name + '_second.cia'
    subprocess.run(['python', C2C, cci, REF[g], cia], check=True, capture_output=True)
    subprocess.run(['python', C2C, cci, REF[g], cia2], check=True, capture_output=True)
    h1, h2 = sha(cia), sha(cia2)
    print(name, 'CIA bytes', os.path.getsize(cia), 'sha256', h1)
    print('  second makerom build identical:', h1 == h2, '(second sha256 %s, %d bytes)' % (h2, os.path.getsize(cia2)))
    # how do they differ
    a, b = open(cia, 'rb').read(), open(cia2, 'rb').read()
    if a != b and len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        print('  differing bytes:', len(d), 'first', hex(d[0]), 'last', hex(d[-1]))
    del a, b
    os.remove(cia2)
    # reference TMD
    ri = subprocess.run([CT, REF[g]], capture_output=True, text=True).stdout
    r = subprocess.run([CT, '--verify', cia], capture_output=True, text=True).stdout
    os.makedirs(J + '\\logs', exist_ok=True)
    open(J + '\\logs\\' + name + '_ctrtool_verify.txt', 'w').write(r)
    tid = re.search(r'TitleMetaData:.*?TitleId:\s+(\w+)', r, re.S).group(1)
    ver = re.search(r'TitleMetaData:.*?TitleVersion:\s+([\d.]+)', r, re.S).group(1)
    print('  TMD title id', tid, 'version', ver)
    rr = subprocess.run([CT, '--verify', REF[g]], capture_output=True, text=True).stdout
    tid_r = re.search(r'TitleMetaData:.*?TitleId:\s+(\w+)', rr, re.S).group(1)
    ver_r = re.search(r'TitleMetaData:.*?TitleVersion:\s+([\d.]+)', rr, re.S).group(1)
    print('  reference JP base CIA TMD title id', tid_r, 'version', ver_r, '-> equal:', (tid, ver) == (tid_r, ver_r))
    tm = r[r.index('TitleMetaData:'):]
    hashes = re.findall(r'Hash: \((\w+)\)', tm)
    print('  TMD content hashes:', hashes, '| ctrtool --verify content count/Encrypted:', re.findall(r'Encrypted:\s+(\w+)', tm))
    # contents
    d = J + '\\work\\cia_' + name
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    subprocess.run([CT, '--contents=' + d + '\\c', cia], capture_output=True)
    files = sorted(os.listdir(d))
    print('  contents:', files)
    c0 = d + '\\' + files[0]; c1 = d + '\\' + files[1]
    # expected content 0: partition 0 of the CCI; content 1: our manual
    with open(cci, 'rb') as f:
        hdr = f.read(0x200)
    (o0, n0), (o1, n1) = [struct.unpack_from('<II', hdr, 0x120 + 8 * i) for i in (0, 1)]
    e0 = sha(cci, o0 * 0x200, n0 * 0x200)
    man = sha(J + '\\manual\\%s\\c.0001.00000001' % g)
    print('  content 0 sha256', sha(c0), '== CCI partition 0:', sha(c0) == e0)
    a1 = open(c1, 'rb').read(); b1 = open(J + r'\manual\%s\c.0001.00000001' % g, 'rb').read()
    dif = [i for i in range(len(a1)) if a1[i] != b1[i]]
    print('  content 1 sha256', sha(c1), '| size', len(a1), '== manual file:', sha(c1) == man)
    print('  content 1 vs manual file: %d differing bytes, offsets %s .. %s; all inside 0x0-0xff (NCCH signature) or 0x11c (program id): %s' % (
        len(dif), hex(dif[0]) if dif else '-', hex(dif[-1]) if dif else '-', all(i < 0x100 or i == 0x11c for i in dif)))
    print('  content 1 with header 0x0-0x1ff zeroed equals manual with header zeroed:', a1[0x200:] == b1[0x200:])
    del a1, b1
    if v == 'A':
        src = {'TGAA1': R + r'\_sources\TGAA1 - Base-decrypted.cci', 'TGAA2': R + r'\_sources\DGS2 - Base-decrypted.cci'}[g]
        s0 = sha(src, o0 * 0x200, n0 * 0x200)
        print('  content 0 == source JP CCI partition 0:', sha(c0) == s0)
    else:
        s0 = sha(J + r'\work\%s_enbanner_shipped.cci' % g,o0 * 0x200, n0 * 0x200)
        print('  content 0 == shipped English-banner CCI partition 0:', sha(c0) == s0)
    shutil.rmtree(d)
    print('  ctrtool --verify: signatures FAIL expected; hashes:', 'GOOD x%d' % hashes.count('GOOD'), 'other', [x for x in hashes if x != 'GOOD'])
    print('  signature lines:', re.findall(r'DigitalSignature: \((\w+)\)', r))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
