"""Build + prove the English-eManual xdelta for one game and one variant.

    python build_manual.py TGAA1 A      # source CCI -> same CCI with only the manual (partition 1) replaced
    python build_manual.py TGAA1 B [banner-only.xdelta]   # English-banner CCI -> same with the manual replaced

Follows tools\build_rhdn_patches_v15.py (encode_and_prove): -a -A -9 -S djw -B 1GB, whole
NCSD header scrubbed in the encode-time source, card seed zeroed in the target, apply-back check and
perturbed-source applies.  Nothing here writes outside the output folder.

Env: TGAA_ROOT (needed), TGAA_MANUAL_OUT (default TGAA_ROOT/_manual_build), THREEDSTOOL. Run step1_extract.py first.
"""
import hashlib, os, shutil, struct, subprocess, sys

R = os.environ['TGAA_ROOT']
J = os.environ.get('TGAA_MANUAL_OUT') or os.path.join(R, '_manual_build')
W = J + r'\work'
XD = R + r'\patches\xdelta3.exe'
CT = R + r'\ctrtool.exe'
T3 = os.environ.get('THREEDSTOOL') or R + r'\3dstool\3dstool.exe'
CUR = R + r'\Final\_CURRENT'
SEED_OFF, SEED_LEN = 0x1010, 0x30
BIG = '1073741824'

CFG = {
    'TGAA1': dict(src=R + r'\_sources\TGAA1 - Base-decrypted.cci', shipped=CUR + r'\TGAA1-Base-enbanner.xdelta',
                  ref=CUR + r'\TGAA1 - Base.cia', manual=J + r'\manual\TGAA1\c.0001.00000001',
                  enb_sha='ef9ce06accf24a458bbf1854d14bc2a4a341babfdc0452ac630af35143595df4',
                  other=[R + r'\_sources\TGAA1-Official-Jap-decrypted.cci']),
    'TGAA2': dict(src=R + r'\_sources\DGS2 - Base-decrypted.cci', shipped=CUR + r'\TGAA2-Base-enbanner.xdelta',
                  ref=CUR + r'\TGAA2 - Base.cia', manual=J + r'\manual\TGAA2\c.0001.00000001',
                  enb_sha='26ed7ee4c6dfa980df99a83e6d70c885c22797d5562350949fb8787c7dffe715', other=[]),
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def run(*a, ok=(0,)):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode not in ok:
        raise SystemExit('FAILED (%d): %s\n%s\n%s' % (r.returncode, ' '.join(map(str, a)), r.stdout, r.stderr))
    return r


def scrubbed(src, path, regions):
    shutil.copyfile(src, path)
    with open(path, 'r+b') as f:
        for off, n in regions:
            f.seek(off)
            f.write(os.urandom(n))
    return path


def apply_and_compare(src, xd, target, label, work):
    out = work + r'\applied.bin'
    r = run(XD, '-d', '-f', '-B', BIG, '-s', src, xd, out, ok=(0, 1))
    good = r.returncode == 0 and os.path.getsize(out) == os.path.getsize(target) and sha(out) == sha(target)
    if os.path.exists(out):
        os.remove(out)
    print('  PROOF %-48s %s' % (label, 'PASS' if good else 'FAIL'), flush=True)
    return good


def main(g, variant):
    c = CFG[g]
    os.makedirs(W, exist_ok=True)
    work = W + '\\' + g + variant
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    src = c['src']
    manual = open(c['manual'], 'rb').read()
    assert len(manual) % 0x200 == 0 and manual[0x100:0x104] == b'NCCH'
    # starting image
    if variant == 'A':
        base = src
        base_label = 'source CCI'
    else:
        base = W + '\\%s_enbanner_shipped.cci' % g
        if not os.path.exists(base):
            banner = sys.argv[3] if len(sys.argv) > 3 else c['shipped']   # the banner-only patch
            run(XD, '-d', '-f', '-B', BIG, '-s', src, banner, base)
        assert sha(base) == c['enb_sha'], 'shipped banner patch does not give the recorded result hash'
        print('  shipped banner xdelta applied to the source gives the recorded result sha256', c['enb_sha'], flush=True)
        base_label = 'shipped English-banner CCI'
    name = '%s-Base-%s' % (g, 'enmanual' if variant == 'A' else 'enbanner-enmanual')
    target = J + '\\' + name + '.cci'
    xd = J + '\\' + name + '.xdelta'
    # build target: base up to partition 1, then our manual
    with open(base, 'rb') as f:
        hdr = f.read(0x4000)
    p1_off, p1_size = [x * 0x200 for x in struct.unpack_from('<II', hdr, 0x128)]
    assert p1_off + p1_size == os.path.getsize(base) and struct.unpack_from('<I', hdr, 0x300)[0] == p1_off + p1_size
    assert all(struct.unpack_from('<II', hdr, 0x130 + 8 * i) == (0, 0) for i in range(6)), 'partition 1 is not the last'
    with open(base, 'rb') as fi, open(target, 'wb') as fo:
        left = p1_off
        while left:
            b = fi.read(min(left, 1 << 26)); fo.write(b); left -= len(b)
        fo.write(manual)
        # header: partition 1 size (units) and MediaSizeUsed (bytes); card seed zeroed like build_base
        fo.seek(0x12C); fo.write(struct.pack('<I', len(manual) // 0x200))
        fo.seek(0x300); fo.write(struct.pack('<I', p1_off + len(manual)))
        fo.seek(SEED_OFF); fo.write(bytes(SEED_LEN))
    print('%s %s: partition 1 %#x bytes -> %#x bytes, file %d -> %d' % (g, variant, p1_size, len(manual), os.path.getsize(base), os.path.getsize(target)), flush=True)
    # which header bytes changed against the starting image
    with open(target, 'rb') as f:
        th = f.read(0x4000)
    diff = [i for i in range(0x4000) if th[i] != hdr[i]]
    ranges = []
    for i in diff:
        if ranges and i == ranges[-1][1] + 1:
            ranges[-1][1] = i
        else:
            ranges.append([i, i])
    print('  header bytes changed vs %s: %s' % (base_label, ', '.join('%#x-%#x' % tuple(r) for r in ranges)), flush=True)
    # everything between 0x4000 and partition 1 is byte-identical to the starting image
    with open(base, 'rb') as fa, open(target, 'rb') as fb:
        fa.seek(0x4000); fb.seek(0x4000); left = p1_off - 0x4000
        while left:
            a = fa.read(min(left, 1 << 24)); b = fb.read(len(a))
            assert a == b, 'target differs from the starting image before partition 1'
            left -= len(a)
    print('  bytes 0x4000..%#x identical to the starting image (partition 0 untouched)' % p1_off, flush=True)
    # 3dstool structure check: partition 1 out of the target == our manual, partition 0 out == starting image's
    w = work + r'\t3'; os.makedirs(w)
    for t, p in (('a', base), ('b', target)):
        run(T3, '-xtf', 'cci', p, '-0', w + '\\' + t + '0.cxi', '-1', w + '\\' + t + '1.cfa')
    assert open(w + r'\b1.cfa', 'rb').read() == manual, '3dstool partition 1 != manual'
    assert sha(w + r'\a0.cxi') == sha(w + r'\b0.cxi'), '3dstool partition 0 differs'
    print('  3dstool -xtf cci: partition 1 == our manual, partition 0 identical to the starting image', flush=True)
    shutil.rmtree(w)
    ci = run(CT, '-i', target).stdout
    assert 'Crypto Key           None' in ci
    for line in ci.splitlines():
        if 'Partition 1' in line or 'Area:' in line or 'Used' in line:
            print('   ctrtool -i:', line.strip())
    # encode
    enc_src = scrubbed(src, work + r'\enc_src.bin', [(0, 0x4000)])
    run(XD, '-e', '-f', '-a', '-A', '-9', '-S', 'djw', '-B', BIG, '-s', enc_src, target, xd)
    os.remove(enc_src)
    print('  encoded', xd, os.path.getsize(xd), flush=True)
    ok = True
    ok &= apply_and_compare(src, xd, target, '1 real source', work)
    p = scrubbed(src, work + r'\pert.bin', [(0, 0x4000)])
    ok &= apply_and_compare(p, xd, target, '2a whole NCSD header (0..0x4000) randomised', work)
    os.remove(p)
    p = scrubbed(src, work + r'\pert.bin', [(0, 0x4000), (SEED_OFF, SEED_LEN)])
    ok &= apply_and_compare(p, xd, target, '2b header randomised again (second run)', work)
    os.remove(p)
    for o in c['other']:
        ok &= apply_and_compare(o, xd, target, '3 other decrypt on disk ' + os.path.basename(o), work)
    # informational: the CIA dump of the installed title (not a CCI)
    apply_and_compare(c['ref'], xd, target, 'INFO the JP base .cia (expect FAIL: not a CCI)', work)
    shutil.rmtree(work, ignore_errors=True)
    print('%s %s RESULT %s  target %s sha256 %s' % (g, variant, 'PASS' if ok else 'FAIL', target, sha(target)), flush=True)
    if not ok:
        sys.exit(2)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
