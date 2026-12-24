# -*- coding: utf-8 -*-
r"""Build the romhacking.net patch set: one xdelta per game against the user's own
DECRYPTED Japanese cartridge dump, plus one xdelta per DLC against the decrypted
Japanese DLC CIA. Every step is verified by extraction or by applying the patch back.

What the base patch does: takes the decrypted, untrimmed Japanese .cci and produces a
.cci with my update baked in (update .code, update exheader, update icon, English
HOME banner, base romfs overlaid with the update romfs). No separate update title is
needed; the result boots directly in Azahar/Citra or converts to CIA with GodMode9.

Lessons that cost a rebuild each (do not re-derive):
  * 3dstool `-cvtf cxi` ENCRYPTS the payload by default even when the header says
    NoCrypto. Pass --not-encrypt. Without it the xdelta matches nothing.
  * 3dstool `-cvtf cci` pads to the 1 GB card size. Pass --not-pad; the decrypted dumps
    from the Batch decryptor are trimmed to the used size.
  * My DLC CIAs keep Capcom's contents AES-encrypted inside the NCCH although the TMD
    says plain. nocrypto_cia.py rewrites them as plaintext, byte-exact in size.
  * xdelta3 3.2.0 embeds a whole-file BLAKE3 of the SOURCE ('armor') and refuses any other
    source at apply time; encode with -a so the seed/ticket scrubbing below can work.
  * xdelta3 -B takes a plain integer (no M/G suffix); use 1073741824 so the whole
    source image is one window.

Usage: python build_rhdn_patches.py [--work DIR] [--out DIR] [--tag v1.4]
"""
import argparse, hashlib, os, shutil, struct, subprocess, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get('TGAA_ROOT', os.path.join(HERE, '..'))   # the project folder (holds 3dstool, _sources, Final, ...)
T3 = os.environ.get('THREEDSTOOL') or os.path.join(R, '3dstool', '3dstool.exe')
CT = os.path.join(R, 'ctrtool.exe')
XD = os.path.join(R, 'patches', 'xdelta3.exe')
SEED_OFF, SEED_LEN = 0x1010, 0x30   # makerom's random card seed block in the NCSD card info header

GAMES = {
    'TGAA1': dict(cci=r'_sources\TGAA1 - Base-decrypted.cci',
                  update=r'Final\_CURRENT\TGAA1-base-3.2.1.cia',
                  enbanner=r'banner_tools\_out\TGAA1-Base-enbanner.cci',
                  dlc=r'Final\_CURRENT\TGAA1-DLC-1.0.10.cia',
                  dlc_jp=r'_sources\TGAA1-Official-Jap (DLC)-decrypted.cia'),
    'TGAA2': dict(cci=r'_sources\DGS2 - Base-decrypted.cci',
                  update=r'Final\_CURRENT\TGAA2-base-1.0.14.cia',
                  enbanner=r'banner_tools\_out\TGAA2-Base-enbanner.cci',
                  dlc=r'Final\_CURRENT\TGAA2-DLC-1.0.8.cia',
                  dlc_jp=r'_sources\DGS2-Jap-DLC (DLC)-decrypted.cia'),
}


def run(*a, **kw):
    # ctrtool refuses a path that mixes '/' and '\'; normalise every path-like argument
    a = [os.path.normpath(str(x)) if ('/' in str(x) or '\\' in str(x)) else str(x) for x in a]
    r = subprocess.run(a, capture_output=True, text=True, **kw)
    if r.returncode:
        raise SystemExit('FAILED (%d): %s\n%s\n%s' % (r.returncode, ' '.join(str(x) for x in a), r.stdout, r.stderr))
    return r.stdout


def digest(p):
    h = hashlib.sha256(); c = 0; n = 0
    with open(p, 'rb') as f:
        while True:
            b = f.read(1 << 24)
            if not b:
                break
            h.update(b); c = zlib.crc32(b, c); n += len(b)
    return h.hexdigest(), '%08X' % (c & 0xffffffff), n


def same(a, b):
    return digest(a)[0] == digest(b)[0]


def tree_equal(a, b):
    fa = sorted(os.path.relpath(os.path.join(r, f), a) for r, _, fs in os.walk(a) for f in fs)
    fb = sorted(os.path.relpath(os.path.join(r, f), b) for r, _, fs in os.walk(b) for f in fs)
    if fa != fb:
        return False
    for rel in fa:
        with open(os.path.join(a, rel), 'rb') as x, open(os.path.join(b, rel), 'rb') as y:
            if x.read() != y.read():
                return False
    return True


def rm(p):
    if os.path.isdir(p):
        shutil.rmtree(p)
    elif os.path.exists(p):
        os.remove(p)


def build_base(g, cfg, work, out, tag):
    w = os.path.join(work, g); rm(w); os.makedirs(w)
    src = os.path.join(R, cfg['cci']); upd_cia = os.path.join(R, cfg['update']); enb = os.path.join(R, cfg['enbanner'])
    b, u, e = [os.path.join(w, x) for x in ('base', 'upd', 'enb')]
    for d in (b, u, e):
        os.makedirs(d)
    # base cartridge
    run(T3, '-xtf', 'cci', src, '--header', b + '/ncsd.bin', '-0', b + '/p0.cxi', '-1', b + '/p1.cfa')
    run(T3, '-xtf', 'cxi', b + '/p0.cxi', '--header', b + '/ncch.bin', '--exh', b + '/exh.bin', '--exefs', b + '/exefs.bin',
        '--romfs', b + '/romfs.bin', '--logo', b + '/logo.bin', '--plain', b + '/plain.bin')
    run(T3, '-xtf', 'exefs', b + '/exefs.bin', '--header', b + '/exefs_hdr.bin', '--exefs-dir', b + '/exefs')
    run(T3, '-xtf', 'romfs', b + '/romfs.bin', '--romfs-dir', b + '/romfs')
    os.remove(b + '/p0.cxi'); os.remove(b + '/romfs.bin')
    # update title (content 0 of the CIA)
    run(CT, '--contents=' + u + '/c', upd_cia)
    c0 = [f for f in os.listdir(u) if f.startswith('c.0000')][0]
    run(T3, '-xtf', 'cxi', os.path.join(u, c0), '--exh', u + '/exh.bin', '--exefs', u + '/exefs.bin', '--romfs', u + '/romfs.bin')
    run(T3, '-xtf', 'exefs', u + '/exefs.bin', '--exefs-dir', u + '/exefs')
    run(T3, '-xtf', 'romfs', u + '/romfs.bin', '--romfs-dir', u + '/romfs')
    # English HOME banner from the banner build (only banner.bnr is taken from it)
    run(T3, '-xtf', 'cci', enb, '-0', e + '/p0.cxi')
    run(T3, '-xtf', 'cxi', e + '/p0.cxi', '--exefs', e + '/exefs.bin')
    run(T3, '-xtf', 'exefs', e + '/exefs.bin', '--exefs-dir', e + '/exefs')
    os.remove(e + '/p0.cxi')
    # overlay: every update file must already exist in the base tree (it is an overlay, not new content)
    n_over = 0
    for r_, _, fs in os.walk(u + '/romfs'):
        for f in fs:
            rel = os.path.relpath(os.path.join(r_, f), u + '/romfs')
            dst = os.path.join(b, 'romfs', rel)
            if not os.path.exists(dst):
                raise SystemExit('update file not in base tree: ' + rel)
            shutil.copyfile(os.path.join(r_, f), dst); n_over += 1
    print('%s: overlaid %d update files onto %d base files' % (g, n_over, sum(len(fs) for _, _, fs in os.walk(b + '/romfs'))))
    # merged exefs: update code + update icon + English banner
    mx = os.path.join(w, 'mx'); os.makedirs(mx + '/exefs')
    shutil.copyfile(u + '/exefs/code.bin', mx + '/exefs/code.bin')
    shutil.copyfile(u + '/exefs/icon.icn', mx + '/exefs/icon.icn')
    shutil.copyfile(e + '/exefs/banner.bnr', mx + '/exefs/banner.bnr')
    run(T3, '-ctf', 'exefs', mx + '/exefs.bin', '--exefs-dir', mx + '/exefs', '--header', b + '/exefs_hdr.bin')
    run(T3, '-ctf', 'romfs', mx + '/romfs.bin', '--romfs-dir', b + '/romfs')
    run(T3, '-ctf', 'cxi', mx + '/p0.cxi', '--header', b + '/ncch.bin', '--exh', u + '/exh.bin', '--exefs', mx + '/exefs.bin',
        '--romfs', mx + '/romfs.bin', '--logo', b + '/logo.bin', '--plain', b + '/plain.bin', '--not-encrypt')
    merged = os.path.join(out, '%s-%s-game-merged.cci' % (g, tag))
    run(T3, '-ctf', 'cci', merged, '--header', b + '/ncsd.bin', '-0', mx + '/p0.cxi', '-1', b + '/p1.cfa', '--not-pad')
    # The Batch decryptor's makerom writes a RANDOM card seed at 0x1010..0x103B of every CCI it
    # makes (measured: two decryptions of the same game differ in exactly those 44 bytes and
    # nowhere else). Zero that region in the target so xdelta stores it as literal bytes and the
    # patch applies to anyone's decryption. The console never reads the card seed from a CIA.
    with open(merged, 'r+b') as f:
        f.seek(SEED_OFF); f.write(bytes(SEED_LEN))
    info = run(CT, '-i', merged)
    assert 'Crypto Key           None' in info, 'merged CCI is not NoCrypto'
    # verify by re-extraction
    v = os.path.join(w, 'verify'); os.makedirs(v)
    run(T3, '-xtf', 'cci', merged, '-0', v + '/p0.cxi', '-1', v + '/p1.cfa')
    run(T3, '-xtf', 'cxi', v + '/p0.cxi', '--exh', v + '/exh.bin', '--exefs', v + '/exefs.bin', '--romfs', v + '/romfs.bin', '--logo', v + '/logo.bin')
    run(T3, '-xtf', 'exefs', v + '/exefs.bin', '--exefs-dir', v + '/exefs')
    run(T3, '-xtf', 'romfs', v + '/romfs.bin', '--romfs-dir', v + '/romfs')
    assert same(v + '/p1.cfa', b + '/p1.cfa'), 'manual partition changed'
    assert same(v + '/exh.bin', u + '/exh.bin'), 'exheader is not the update exheader'
    assert same(v + '/logo.bin', b + '/logo.bin'), 'logo changed'
    for f in ('code.bin', 'icon.icn', 'banner.bnr'):
        assert same(v + '/exefs/' + f, mx + '/exefs/' + f), 'exefs ' + f
    assert tree_equal(v + '/romfs', b + '/romfs'), 'romfs tree differs from base+update overlay'
    print('%s: merged CCI verified by re-extraction' % g)
    # xdelta and apply-back check
    xd = os.path.join(out, '%s-%s-game.xdelta' % (g, tag))
    # Encode against a copy whose seed block is random garbage, so xdelta never copies from
    # those source offsets (it would otherwise match the zeroed target bytes against the
    # source's own zero padding at 0x103C.., which a user's file also has, but a byte-exact
    # copy from inside the random block is what broke the first perturbed-source test).
    def scrubbed(path, off, n):
        shutil.copyfile(src, path)
        with open(path, 'r+b') as f:
            f.seek(off); f.write(os.urandom(n))
        return path
    # Scrub the WHOLE 0x4000 NCSD header at encode time, not just the 44 random bytes: a
    # short match anchored right next to the random block extends into it by one byte with
    # probability 1/256, and over 680 MB that happened about 20 times. With the whole header
    # random, no anchor can sit next to the block; the only bytes a user's file differs in
    # (0x1010..0x103B) are then never copied. Everything else in the header is deterministic.
    enc_src = scrubbed(os.path.join(w, 'scrubbed_source.cci'), 0, 0x4000)
    run(XD, '-e', '-f', '-a', '-A', '-9', '-S', 'djw', '-B', '1073741824', '-s', enc_src, merged, xd)
    os.remove(enc_src)
    chk = os.path.join(w, 'applied.cci')
    run(XD, '-d', '-f', '-B', '1073741824', '-s', src, xd, chk)
    assert same(chk, merged), 'xdelta does not reproduce the merged CCI'
    # robustness: the same patch must apply to a decryption with a different random card seed
    for _ in range(2):
        pert = scrubbed(os.path.join(w, 'perturbed_source.cci'), SEED_OFF, SEED_LEN)
        run(XD, '-d', '-f', '-B', '1073741824', '-s', pert, xd, chk)
        assert same(chk, merged), 'xdelta FAILS against a source with a different card seed'
    print('%s: patch also applies to a source with a different random card seed' % g)
    os.remove(pert); os.remove(chk); shutil.rmtree(v); shutil.rmtree(b + '/romfs'); shutil.rmtree(u + '/romfs'); os.remove(mx + '/romfs.bin'); os.remove(mx + '/p0.cxi')
    return src, merged, xd


def build_dlc(g, cfg, work, out, tag):
    src = os.path.join(R, cfg['dlc_jp']); ours = os.path.join(R, cfg['dlc'])
    nc = os.path.join(out, '%s-%s-DLC.cia' % (g, tag))
    run(sys.executable, os.path.join(HERE, 'nocrypto_cia.py'), ours, nc)
    info = run(CT, '-i', nc)
    assert 'Crypto Key           None' in info and 'Crypto Key           Secure' not in info, 'DLC still encrypted'
    xd = os.path.join(out, '%s-%s-DLC.xdelta' % (g, tag))
    # The Batch decryptor's makerom seeds the TICKET (title key + ticket id) from the clock, so
    # every user's decrypted DLC differs from mine inside the 0x350-byte ticket. Encode against
    # a copy whose ticket is random garbage: xdelta then never copies from that region and the
    # patch applies to any decryption. Ticket offset from the CIA header (sizes 64-byte aligned).
    hdr = open(src, 'rb').read(0x20)
    hsz, _, _, csz, tsz, msz = struct.unpack_from('<IHHIII', hdr, 0)
    a64 = lambda x: (x + 63) // 64 * 64
    tik_off = a64(hsz) + a64(csz)
    coff = tik_off + a64(tsz) + a64(msz)          # first content byte; the wrapper ends here
    def scrubbed(path, off, n):
        shutil.copyfile(src, path)
        with open(path, 'r+b') as f:
            f.seek(off); f.write(os.urandom(n))
        return path
    # scrub the whole CIA wrapper (header, certs, ticket, TMD) at encode time, same reasoning
    # as the CCI header: no match may sit next to the random ticket bytes
    enc_src = scrubbed(os.path.join(work, g + '_dlc_scrubbed_source.cia'), 0, coff)
    run(XD, '-e', '-f', '-a', '-A', '-9', '-S', 'djw', '-B', '1073741824', '-s', enc_src, nc, xd)
    chk = os.path.join(work, g + '_dlc_applied.cia')
    run(XD, '-d', '-f', '-B', '1073741824', '-s', src, xd, chk)
    assert same(chk, nc), 'DLC xdelta does not reproduce the NoCrypto CIA'
    for _ in range(2):
        pert = scrubbed(os.path.join(work, g + '_dlc_perturbed_source.cia'), tik_off, tsz)
        run(XD, '-d', '-f', '-B', '1073741824', '-s', pert, xd, chk)
        assert same(chk, nc), 'DLC xdelta FAILS against a source with a different ticket'
    print('%s: DLC patch also applies to a source with a different ticket' % g)
    os.remove(chk); os.remove(pert); os.remove(enc_src)
    return src, nc, xd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default=os.path.join(HERE, '_build'))
    ap.add_argument('--out', default=os.path.join(HERE, '_out'))
    ap.add_argument('--tag', default='v1.4')
    ap.add_argument('--only', choices=['TGAA1', 'TGAA2'])
    ap.add_argument('--final', default='_CURRENT', help='Final sub-folder to take the update and DLC CIAs from')
    a = ap.parse_args()
    for cfg in GAMES.values():
        for k in ('update', 'dlc'):
            cfg[k] = cfg[k].replace(r'Final\_CURRENT', r'Final' + '\\' + a.final)
    os.makedirs(a.work, exist_ok=True); os.makedirs(a.out, exist_ok=True)
    rows = []
    for g, cfg in GAMES.items():
        if a.only and g != a.only:
            continue
        for kind, fn in (('game', build_base), ('DLC', build_dlc)):
            src, tgt, xd = fn(g, cfg, a.work, a.out, a.tag)
            for label, p in (('source', src), ('result', tgt), ('patch', xd)):
                s, c, n = digest(p)
                rows.append((g, kind, label, os.path.basename(p), n, c, s))
                print('%s %-4s %-6s %-48s %12d crc32=%s sha256=%s' % (g, kind, label, os.path.basename(p), n, c, s))
    with open(os.path.join(a.out, 'HASHES_%s.txt' % a.tag), 'w') as f:
        for r_ in rows:
            f.write('%s\t%s\t%s\t%s\t%d\t%s\t%s\n' % r_)
    print('done; hashes in', os.path.join(a.out, 'HASHES_%s.txt' % a.tag))


if __name__ == '__main__':
    main()
