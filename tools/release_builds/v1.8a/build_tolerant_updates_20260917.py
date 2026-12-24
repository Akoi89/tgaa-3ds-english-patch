# -*- coding: utf-8 -*-
r"""Rebuild the four UPDATE xdeltas so a GodMode9 card-sourced dump is accepted.

Diagnosis: _rhdn_work/CARTDUMP_DIAGNOSIS_20260917.md. On TGAA1 exactly 2,708 bytes of the
decrypted image differ between a CIA dump of the installed title and a CIA built from the
card's .3ds, all of it in the NCSD card info block, the game NCCH header plus the start of
its exheader, and the manual NCCH header. The builder already scrubs 0x1010 +0x30 at encode
time so the random card seed cannot break an apply; this widens that to the whole NCSD header
and the first 0xA00 of every partition, which covers each NCCH header and its exheader with
margin.

Not touched here: the two -base banner patches (their output IS the user's own image, so
scrubbing those regions would hand a card user this machine's headers), and the DLC patches
(their source is an eShop-only download with no card route).

Resumable: an output that already exists and passes its proofs is left alone.
Usage: python _rhdn_work\build_tolerant_updates_20260917.py [--only TGAA1|TGAA2]
"""
import argparse, hashlib, os, shutil, struct, subprocess, sys, time

R = os.environ['TGAA_ROOT']
XD = os.path.join(R, 'patches', 'xdelta3.exe')
OUT = os.path.join(R, '_rhdn_work', '_tolerant')
WORK = os.path.join(R, '_rhdn_work', '_tolerant', '_work')
BIG = '1073741824'
MARGIN = 0xA00  # NCCH header 0x200 + exheader 0x800

JOBS = [
    dict(name='TGAA1-v1.8-update-tolerant',
         src=r'_sources\TGAA1 - Base-decrypted.cci',
         tgt=r'Final\_CURRENT\TGAA1-base-3.2.4.cia',
         old=r'_rhdn_work\_out18\TGAA1-v1.8-update.xdelta'),
    dict(name='TGAA1-v1.8-jpvoice-update-tolerant',
         src=r'_sources\TGAA1 - Base-decrypted.cci',
         tgt=r'jpvoice\_out\TGAA1-base-3.2.4-jpvoice.cia',
         old=r'jpvoice\_patches\TGAA1-v1.8-jpvoice-update.xdelta'),
    dict(name='TGAA2-v1.8-update-tolerant',
         src=r'_sources\DGS2 - Base-decrypted.cci',
         tgt=r'Final\_CURRENT\TGAA2-base-1.0.16.cia',
         old=r'_rhdn_work\_out18\TGAA2-v1.8-update.xdelta'),
    dict(name='TGAA2-v1.8-jpvoice-update-tolerant',
         src=r'_sources\DGS2 - Base-decrypted.cci',
         tgt=r'jpvoice\_out\TGAA2-base-1.0.16-jpvoice.cia',
         old=r'jpvoice\_patches\TGAA2-v1.8-jpvoice-update.xdelta'),
]
# a second decrypt of the same card, used as an extra case when TGAA1_SECOND_DECRYPT names one
SECOND_DECRYPT = dict(TGAA1=os.environ.get('TGAA1_SECOND_DECRYPT', ''))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return r.returncode, (r.stderr or '').strip().splitlines()


def scrub_regions(cci):
    """NCSD header plus the first MARGIN bytes of every populated partition."""
    with open(cci, 'rb') as f:
        f.seek(0x120)
        t = f.read(0x40)
    regs = [(0, 0x4000)]
    for i in range(8):
        off, size = struct.unpack_from('<II', t, i * 8)
        if size:
            regs.append((off * 0x200, min(MARGIN, size * 0x200)))
    return regs


def perturbed(src, path, regs):
    shutil.copyfile(src, path)
    with open(path, 'r+b') as f:
        for off, n in regs:
            f.seek(off)
            f.write(os.urandom(n))
    return path


def build(job):
    src, tgt = os.path.join(R, job['src']), os.path.join(R, job['tgt'])
    xd = os.path.join(OUT, job['name'] + '.xdelta')
    regs = scrub_regions(src)
    print('%s\n  source %s\n  target %s\n  scrub  %s'
          % (job['name'], os.path.basename(src), os.path.basename(tgt),
             ' '.join('0x%x+0x%x' % r for r in regs)))
    tgt_sha = sha(tgt)

    if not os.path.exists(xd):
        enc = perturbed(src, os.path.join(WORK, 'enc_src.bin'), regs)
        t0 = time.time()
        rc, err = run(XD, '-e', '-f', '-a', '-A', '-9', '-S', 'djw', '-B', BIG, '-s', enc, tgt, xd)
        os.remove(enc)
        if rc != 0:
            print('  ENCODE FAILED', err[:1])
            return False
        print('  encoded in %.0f s, %d bytes' % (time.time() - t0, os.path.getsize(xd)))
    else:
        print('  already built, %d bytes, proving it' % os.path.getsize(xd))
    if os.path.exists(os.path.join(R, job['old'])):
        print('  shipped patch %d bytes' % os.path.getsize(os.path.join(R, job['old'])))

    out = os.path.join(WORK, 'applied.bin')
    cases = [('real source', src)]
    rep = SECOND_DECRYPT.get(job['name'].split('-')[0])
    if rep and os.path.exists(rep):
        cases.append(('second decrypt', rep))
    for n in (1, 2):
        cases.append(('perturbed %d' % n,
                      perturbed(src, os.path.join(WORK, 'pert%d.bin' % n), regs)))
    ok = True
    for label, s in cases:
        rc, err = run(XD, '-d', '-f', '-B', BIG, '-s', s, xd, out)
        if rc != 0:
            print('  %-22s FAILED %s' % (label, err[:1]))
            ok = False
        else:
            good = sha(out) == tgt_sha
            print('  %-22s %s' % (label, 'target reproduced' if good else 'WRONG OUTPUT'))
            ok = ok and good
        if label.startswith('perturbed'):
            os.remove(s)
    if os.path.exists(out):
        os.remove(out)
    if ok:
        print('  sha256 %s' % sha(xd))
    print('  %s\n' % ('PASS' if ok else 'FAIL'))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only')
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    jobs = [j for j in JOBS if not a.only or j['name'].startswith(a.only)]
    results = [(j['name'], build(j)) for j in jobs]
    print('=' * 60)
    for n, ok in results:
        print('%-40s %s' % (n, 'PASS' if ok else 'FAIL'))
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == '__main__':
    main()
