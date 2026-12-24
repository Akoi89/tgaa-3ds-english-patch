# -*- coding: utf-8 -*-
"""v1.9r English packaging. Adapted from build_v19q3_en.py.
Only the TGAA2 UPDATE xdelta is re-encoded (new TGAA2-base-1.0.32.cia, 84c6b790). Everything else is taken
byte-identically from the staged v1.9q zips (hash-checked against the staged v1.9q HASHES), renamed to the v1.9r
tag: the TGAA1 update xdelta (target d61d9b52 unchanged), both banner xdeltas, both DLC xdeltas. Every reused
patch is decoded again against its real source here (the TGAA1 update also against two perturbed sources).
HASHES_v1.9r.txt and RELEASE_SET_v1.9r.json are written in the row format build_rhdn_patches_v15.main() uses.
Usage: python build_v19r_en.py <pack_dir> <old_zip_dir> <old_hashes>"""
import os
import sys
import zipfile
import hashlib

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
RH = (os.environ['TGAA_ROOT'] + r'\_rhdn_work')
sys.path.insert(0, RH)
import build_rhdn_patches_v15 as B  # noqa: E402
import release_set  # noqa: E402
from build_rhdn_patches import R, XD, run, digest, same  # noqa: E402

TAG = 'v1.9r'
OLDTAG = 'v1.9q'
pack, oldzipdir, oldhashes = sys.argv[1], sys.argv[2], sys.argv[3]
out = os.path.join(pack, '_out'); work = os.path.join(pack, '_build')
os.makedirs(out, exist_ok=True); os.makedirs(work, exist_ok=True)

folder, found = release_set.resolve(R, TAG, None)
release_set.describe(folder, found)
for g, cfg in B.GAMES.items():
    cfg.update(update=found[g]['update'], dlc=found[g]['dlc'], en_dlc=found[g]['en_dlc'])

old = [l.rstrip('\n').split('\t') for l in open(oldhashes)]
oldpatch = {(g, k): (fn, int(n), s) for g, k, lab, fn, n, c, s in old if lab == 'patch'}


def newname(fn):
    assert OLDTAG in fn, fn
    return fn.replace(OLDTAG, TAG)


rows = []
for g, cfg in B.GAMES.items():
    src = os.path.join(R, cfg['cci'])
    dsrc = os.path.join(R, cfg['dlc_jp'])
    zp = os.path.join(oldzipdir, '%s-3DS-English-%s-xdelta.zip' % (g, OLDTAG))
    reused = {}
    with zipfile.ZipFile(zp) as z:
        kinds = ('base', 'DLC') + (('update',) if g == 'TGAA1' else ())
        for k in kinds:
            fn, n, s = oldpatch[(g, k)]
            d = z.read(fn)
            assert len(d) == n and hashlib.sha256(d).hexdigest() == s, (g, k, 'reused patch differs from staged v1.9q HASHES')
            nn = newname(fn)
            open(os.path.join(out, nn), 'wb').write(d)
            reused[k] = os.path.join(out, nn)
            print('reused %s %s -> %s %d B sha256 %s (equals staged v1.9q HASHES)' % (g, fn, nn, n, s[:8]))
    # update
    if g == 'TGAA1':
        upd = os.path.join(R, cfg['update'])
        utgt = os.path.join(out, os.path.basename(upd))
        import shutil
        shutil.copyfile(upd, utgt)
        uxd = reused['update']
        regs = B.cci_tolerant_regions(src)
        chk = os.path.join(work, 'applied.bin')
        run(XD, '-d', '-f', '-B', B.BIG, '-s', src, uxd, chk)
        assert same(chk, utgt), 'reused TGAA1 update patch does not reproduce the folder CIA from the real source'
        for _ in range(2):
            ps = B.scrubbed_copy(src, os.path.join(work, 'pert_src.bin'), regs)
            run(XD, '-d', '-f', '-B', B.BIG, '-s', ps, uxd, chk)
            assert same(chk, utgt), 'reused TGAA1 update patch FAILS against a perturbed source'
            os.remove(ps)
        os.remove(chk)
        print('  TGAA1 update: reused %s reproduces the folder CIA from the real source and two perturbed sources' % os.path.basename(uxd))
    else:
        usrc, utgt, uxd = B.build_update(g, cfg, work, out, TAG)
    # base result
    bxd = reused['base']
    bres = os.path.join(work, '%s-EN-base-%s.cci' % (g, TAG))
    run(XD, '-d', '-f', '-B', B.BIG, '-s', src, bxd, bres)
    bdig = digest(bres)
    os.remove(bres)
    print('%s base patch decoded from the real source -> %d B sha256 %s' % (g, bdig[2], bdig[0]))
    # DLC result must equal the folder's EN-DLC
    dxd = reused['DLC']
    dres = os.path.join(work, 'dlc_decoded.cia')
    run(XD, '-d', '-f', '-B', B.BIG, '-s', dsrc, dxd, dres)
    ddig = digest(dres)
    os.remove(dres)
    edig = digest(cfg['en_dlc'])
    assert ddig == edig, (g, 'DLC patch output != folder EN-DLC', ddig, edig)
    print('%s DLC patch decoded from the real source == %s (sha256 %s)' % (g, os.path.basename(cfg['en_dlc']), ddig[0]))
    items = [('base', 'source', src, digest(src)),
             ('base', 'result', '%s-EN-base-%s.cci' % (g, TAG), bdig),
             ('base', 'patch', bxd, digest(bxd)),
             ('update', 'source', src, digest(src)),
             ('update', 'result', utgt, digest(utgt)),
             ('update', 'patch', uxd, digest(uxd)),
             ('DLC', 'source', dsrc, digest(dsrc)),
             ('DLC', 'result', cfg['en_dlc'], edig),
             ('DLC', 'patch', dxd, digest(dxd))]
    for kind, label, p, (s, c, n) in items:
        rows.append((g, kind, label, os.path.basename(p), n, c, s))
        print('%s %-6s %-6s %-40s %12d crc32=%s sha256=%s' % (g, kind, label, os.path.basename(p), n, c, s))

with open(os.path.join(out, 'HASHES_%s.txt' % TAG), 'w') as f:
    for r_ in rows:
        f.write('%s\t%s\t%s\t%s\t%d\t%s\t%s\n' % r_)
release_set.write_manifest(os.path.join(out, 'RELEASE_SET_%s.json' % TAG), TAG, folder, found)
for g in B.GAMES:
    p = os.path.join(out, os.path.basename(found[g]['update']))
    if os.path.exists(p):
        os.remove(p)
print('done; hashes in', os.path.join(out, 'HASHES_%s.txt' % TAG))
