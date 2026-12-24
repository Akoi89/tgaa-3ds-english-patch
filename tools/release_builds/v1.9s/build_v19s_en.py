# -*- coding: utf-8 -*-
r"""v1.9s English packaging. Adapted from build_v19r_en.py.
Changes ONE thing against v1.9r: the base (banner) patch now targets the banner image PLUS the English manual
(base_manual targets). The update and DLC xdeltas of both games are
taken byte-identically from the v1.9r zips (hash-checked against HASHES_v1.9r.txt) and re-decoded here against
their real sources (updates also against two perturbed sources).
build_rhdn_patches_v15.build_base asserts partition 1 of the banner image equals the cartridge's; that assertion
is replaced here (base_check below): partition 1 must equal the release manual (content 1 of the release update
CIA), and exheader, romfs, logo must still equal the cartridge, exefs must differ.
Usage: python build_v19s_en.py <pack_dir> <old_zip_dir> <old_hashes>"""
import os
import sys
import zipfile
import hashlib
import shutil
import struct
import importlib.util

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
RH = (os.environ['TGAA_ROOT'] + r'\_rhdn_work')
sys.path.insert(0, RH)
import build_rhdn_patches_v15 as B  # noqa: E402
import release_set  # noqa: E402
from build_rhdn_patches import R, XD, T3, CT, SEED_OFF, SEED_LEN, run, digest, same, rm  # noqa: E402

spec = importlib.util.spec_from_file_location('ciamod', (os.environ['TGAA_ROOT'] + r'\testimony_pipeline\cia.py'))
ciamod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ciamod)

TAG = 'v1.9s'
OLDTAG = 'v1.9r'
BM = (os.environ['TGAA_WORK'] + r'\base_manual')
# the proven combined targets and patches (base_manual\RESULT.md)
COMBINED = {
    'TGAA1': dict(cci=BM + r'\TGAA1-Base-enbanner-enmanual.cci', xd=BM + r'\TGAA1-Base-enbanner-enmanual.xdelta',
                  cci_sha='c89376c2c8a1dc860c191a0faace565d57eb72fd96668fce921b51ee8f5d2312',
                  xd_sha='be68f364f020c8c24591708e69f406556a758223a86f8d739392d4beb62e87d7',
                  manual_sha='765c9cf480b19137a7e456243c2504bb6cc1cd229b3a4b069eeebde3377a87af', man_len=1970176),
    'TGAA2': dict(cci=BM + r'\TGAA2-Base-enbanner-enmanual.cci', xd=BM + r'\TGAA2-Base-enbanner-enmanual.xdelta',
                  cci_sha='28c5a789bbab62d62d917a41d6739aba946b087af3775bc5dca9642daf46a426',
                  xd_sha='8e922183d814576e55e2ced4516c7f4b4e48d9d6b6e49a2d92d9d848dbc2976a',
                  manual_sha='8555766b834692b2529966b72e86265529671638cb74e4294930786bcd81344d', man_len=1933312),
}
pack, oldzipdir, oldhashes = sys.argv[1], sys.argv[2], sys.argv[3]
out = os.path.join(pack, '_out'); work = os.path.join(pack, '_build')
os.makedirs(out, exist_ok=True); os.makedirs(work, exist_ok=True)

folder, found = release_set.resolve(R, TAG, None)
release_set.describe(folder, found)
for g, cfg in B.GAMES.items():
    cfg.update(update=found[g]['update'], dlc=found[g]['dlc'], en_dlc=found[g]['en_dlc'])

old = [l.rstrip('\n').split('\t') for l in open(oldhashes)]
oldpatch = {(g, k): (fn, int(n), s) for g, k, lab, fn, n, c, s in old if lab == 'patch'}


def sha_bytes(d):
    return hashlib.sha256(d).hexdigest()


def newname(fn):
    assert OLDTAG in fn, fn
    return fn.replace(OLDTAG, TAG)


def ncsd_parts(path):
    with open(path, 'rb') as f:
        f.seek(0x120)
        t = f.read(0x40)
    return [struct.unpack_from('<II', t, i * 8) for i in range(8)]


def base_check(g, src, target, manual_blob, w):
    """The replacement for build_base's 'p1.cfa same' assertion."""
    parts = ncsd_parts(target)
    p1o, p1n = parts[1][0] * 0x200, parts[1][1] * 0x200
    with open(target, 'rb') as f:
        f.seek(p1o)
        p1 = f.read(p1n)
        end = f.seek(0, 2)
    assert p1 == manual_blob, g + ': partition 1 of the target is not the release manual'
    assert end == p1o + p1n, g + ': target has bytes after partition 1'
    sp = ncsd_parts(src)
    assert parts[0] == sp[0], (g, 'partition 0 offset/size moved', parts[0], sp[0])
    rm(w); os.makedirs(w)
    for tagn, p in (('a', src), ('b', target)):
        d = os.path.join(w, tagn); os.makedirs(d)
        run(T3, '-xtf', 'cci', p, '-0', d + '/p0.cxi', '-1', d + '/p1.cfa')
        run(T3, '-xtf', 'cxi', d + '/p0.cxi', '--exh', d + '/exh.bin', '--exefs', d + '/exefs.bin',
            '--romfs', d + '/romfs.bin', '--logo', d + '/logo.bin')
        os.remove(d + '/p0.cxi')
    assert open(w + '/b/p1.cfa', 'rb').read() == manual_blob, g + ': 3dstool partition 1 != release manual'
    assert not same(w + '/a/p1.cfa', w + '/b/p1.cfa'), g + ': cartridge manual equals the new one?'
    for f in ('exh.bin', 'romfs.bin', 'logo.bin'):
        assert same(w + '/a/' + f, w + '/b/' + f), g + ': target differs from the cartridge in ' + f
    assert not same(w + '/a/exefs.bin', w + '/b/exefs.bin'), g + ': exefs unchanged?'
    shutil.rmtree(w)
    print('  %s: target = cartridge with exefs (banner/icon) changed and partition 1 = release manual (%d B, sha256 %s); '
          'exheader, romfs, logo identical to the cartridge' % (g, len(p1), sha_bytes(p1)[:8]))


def header_diff(a, b, n=0x4000):
    with open(a, 'rb') as f:
        x = f.read(n)
    with open(b, 'rb') as f:
        y = f.read(n)
    return [i for i in range(n) if x[i] != y[i]]


rows = []
for g, cfg in B.GAMES.items():
    src = os.path.join(R, cfg['cci'])
    dsrc = os.path.join(R, cfg['dlc_jp'])
    zp = os.path.join(oldzipdir, '%s-3DS-English-%s-xdelta.zip' % (g, OLDTAG))
    reused = {}
    with zipfile.ZipFile(zp) as z:
        for k in ('update', 'DLC', 'base'):
            fn, n, s = oldpatch[(g, k)]
            d = z.read(fn)
            assert len(d) == n and sha_bytes(d) == s, (g, k, 'v1.9r zip member differs from HASHES_v1.9r')
            if k == 'base':
                old_base = d      # v1.9r banner-only patch, used below only for the "rest unchanged" proof
                continue
            nn = newname(fn)
            open(os.path.join(out, nn), 'wb').write(d)
            reused[k] = os.path.join(out, nn)
            print('reused %s %s -> %s %d B sha256 %s (equals HASHES_v1.9r)' % (g, fn, nn, n, s[:8]))
    # update: reused, re-decoded from the real source and two perturbed sources
    upd = cfg['update']
    uxd = reused['update']
    utgt = os.path.join(out, os.path.basename(upd))
    shutil.copyfile(upd, utgt)
    regs = B.cci_tolerant_regions(src)
    chk = os.path.join(work, 'applied.bin')
    run(XD, '-d', '-f', '-B', B.BIG, '-s', src, uxd, chk)
    assert same(chk, utgt), g + ': reused update patch does not reproduce the folder CIA from the real source'
    for _ in range(2):
        ps = B.scrubbed_copy(src, os.path.join(work, 'pert_src.bin'), regs)
        run(XD, '-d', '-f', '-B', B.BIG, '-s', ps, uxd, chk)
        assert same(chk, utgt), g + ': reused update patch FAILS against a perturbed source'
        os.remove(ps)
    os.remove(chk)
    print('  %s update: reused %s reproduces the folder CIA from the real source and two perturbed sources' % (g, os.path.basename(uxd)))
    # DLC: reused, decoded from the real source, must equal the folder's EN-DLC
    dxd = reused['DLC']
    dres = os.path.join(work, 'dlc_decoded.cia')
    run(XD, '-d', '-f', '-B', B.BIG, '-s', dsrc, dxd, dres)
    ddig = digest(dres); os.remove(dres)
    edig = digest(cfg['en_dlc'])
    assert ddig == edig, (g, 'DLC patch output != folder EN-DLC', ddig, edig)
    print('%s DLC patch decoded from the real source == %s (sha256 %s)' % (g, os.path.basename(cfg['en_dlc']), ddig[0]))
    # base: the combined target
    c = COMBINED[g]
    tdig = digest(c['cci'])
    assert tdig[0] == c['cci_sha'], (g, 'combined target hash', tdig)
    xdig = digest(c['xd'])
    assert xdig[0] == c['xd_sha'], (g, 'combined xdelta hash', xdig)
    man = ciamod.Cia(found[g]['update']).contents[1]
    assert len(man) == c['man_len'] and sha_bytes(man) == c['manual_sha'], (g, 'release manual', len(man), sha_bytes(man))
    print('%s release manual = content 1 of %s: %d B sha256 %s' % (g, os.path.basename(found[g]['update']), len(man), sha_bytes(man)))
    base_check(g, src, c['cci'], man, os.path.join(work, g + '_basecheck'))
    # everything but the header fields and partition 1 equals the v1.9r banner image
    old_bxd = os.path.join(work, 'old_base.xdelta'); open(old_bxd, 'wb').write(old_base)
    oldres = os.path.join(work, '%s-old-banner.cci' % g)
    run(XD, '-d', '-f', '-B', B.BIG, '-s', src, old_bxd, oldres)
    p1o = ncsd_parts(c['cci'])[1][0] * 0x200
    with open(oldres, 'rb') as fo, open(c['cci'], 'rb') as fn_:
        fo.seek(0x4000); fn_.seek(0x4000)
        left = p1o - 0x4000
        while left:
            n = min(left, 1 << 24)
            assert fo.read(n) == fn_.read(n), g + ': target differs from the v1.9r banner image between 0x4000 and partition 1'
            left -= n
    hd = header_diff(oldres, c['cci'])
    print('  %s: target equals the v1.9r banner image from 0x4000 to partition 1 (0x%x); header diff offsets vs v1.9r image: %s' % (
        g, p1o, ['0x%x' % i for i in hd]))
    os.remove(oldres); os.remove(old_bxd)
    # re-encode with the pipeline's own function and compare with the proven bytes
    bxd = os.path.join(out, '%s-%s-base.xdelta' % (g, TAG))
    B.encode_and_prove(src, c['cci'], os.path.join(work, 'reenc.xdelta'), work, [(0, 0x4000)], [(SEED_OFF, SEED_LEN)], g + ' base (pipeline re-encode)')
    re = open(os.path.join(work, 'reenc.xdelta'), 'rb').read()
    print('  %s pipeline re-encode %d B sha256 %s vs proven %d B %s -> %s' % (
        g, len(re), sha_bytes(re)[:8], xdig[2], xdig[0][:8], 'IDENTICAL' if re == open(c['xd'], 'rb').read() else 'DIFFERENT (shipping the proven bytes)'))
    os.remove(os.path.join(work, 'reenc.xdelta'))
    shutil.copyfile(c['xd'], bxd)
    assert digest(bxd)[0] == c['xd_sha']
    bres_name = '%s-EN-base-%s.cci' % (g, TAG)
    items = [('base', 'source', src, digest(src)),
             ('base', 'result', bres_name, tdig),
             ('base', 'patch', bxd, digest(bxd)),
             ('update', 'source', src, digest(src)),
             ('update', 'result', utgt, digest(utgt)),
             ('update', 'patch', uxd, digest(uxd)),
             ('DLC', 'source', dsrc, digest(dsrc)),
             ('DLC', 'result', cfg['en_dlc'], edig),
             ('DLC', 'patch', dxd, digest(dxd))]
    for kind, label, p, (s, cc, n) in items:
        rows.append((g, kind, label, os.path.basename(p), n, cc, s))
        print('%s %-6s %-6s %-40s %12d crc32=%s sha256=%s' % (g, kind, label, os.path.basename(p), n, cc, s))

with open(os.path.join(out, 'HASHES_%s.txt' % TAG), 'w') as f:
    for r_ in rows:
        f.write('%s\t%s\t%s\t%s\t%d\t%s\t%s\n' % r_)
release_set.write_manifest(os.path.join(out, 'RELEASE_SET_%s.json' % TAG), TAG, folder, found)
for g in B.GAMES:
    p = os.path.join(out, os.path.basename(found[g]['update']))
    if os.path.exists(p):
        os.remove(p)
print('done; hashes in', os.path.join(out, 'HASHES_%s.txt' % TAG))
