# -*- coding: utf-8 -*-
"""v1.9q English repackage 3 (new base CIAs with the Dance fly-out plates).
Rebuilds only the two UPDATE xdeltas (build_rhdn_patches_v15.build_update, so the same encoder,
scrub, -a -A and three-way proof as the full build). The two banner (base) xdeltas and the two DLC
xdeltas did not change: they are taken out of the currently staged zips, hash-checked against the
staged HASHES_v1.9q.txt, and proved again by decoding. HASHES_v1.9q.txt and RELEASE_SET_v1.9q.json
are then written in the same row format build_rhdn_patches_v15.main() uses, from measured digests.
Usage: python build_v19q3_en.py <pack_dir> <old_zip_dir> <old_hashes>"""
import os
import sys
import zipfile
import hashlib
import shutil

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
RH = (os.environ['TGAA_ROOT'] + r'\_rhdn_work')
sys.path.insert(0, RH)
import build_rhdn_patches_v15 as B  # noqa: E402
import release_set  # noqa: E402
from build_rhdn_patches import R, XD, run, digest  # noqa: E402

TAG = 'v1.9q'
pack, oldzipdir, oldhashes = sys.argv[1], sys.argv[2], sys.argv[3]
out = os.path.join(pack, '_out'); work = os.path.join(pack, '_build')
os.makedirs(out, exist_ok=True); os.makedirs(work, exist_ok=True)

folder, found = release_set.resolve(R, TAG, None)
release_set.describe(folder, found)
for g, cfg in B.GAMES.items():
    cfg.update(update=found[g]['update'], dlc=found[g]['dlc'], en_dlc=found[g]['en_dlc'])

# old HASHES rows (staged), used only to identify the reused patches
old = [l.rstrip('\n').split('\t') for l in open(oldhashes)]
oldpatch = {(g, k): (fn, int(n), s) for g, k, lab, fn, n, c, s in old if lab == 'patch'}

rows = []
for g, cfg in B.GAMES.items():
    # reused: base + DLC patches from the old zip
    zp = os.path.join(oldzipdir, '%s-3DS-English-%s-xdelta.zip' % (g, TAG))
    with zipfile.ZipFile(zp) as z:
        for k in ('base', 'DLC'):
            fn, n, s = oldpatch[(g, k)]
            d = z.read(fn)
            assert len(d) == n and hashlib.sha256(d).hexdigest() == s, (g, k, 'reused patch differs from staged HASHES')
            open(os.path.join(out, fn), 'wb').write(d)
            print('reused %s %s %d B sha256 %s (equals staged HASHES)' % (g, fn, n, s[:8]))
    # rebuilt: update
    usrc, utgt, uxd = B.build_update(g, cfg, work, out, TAG)
    src = os.path.join(R, cfg['cci'])
    dsrc = os.path.join(R, cfg['dlc_jp'])
    # base result: decode the reused base patch from the real source, digest it
    bxd = os.path.join(out, oldpatch[(g, 'base')][0])
    bres = os.path.join(work, '%s-EN-base-%s.cci' % (g, TAG))
    run(XD, '-d', '-f', '-B', B.BIG, '-s', src, bxd, bres)
    bdig = digest(bres)
    os.remove(bres)
    print('%s base patch decoded from the real source -> %d B sha256 %s' % (g, bdig[2], bdig[0]))
    # DLC result: decode the reused DLC patch from the real DLC source, must equal the folder's EN-DLC
    dxd = os.path.join(out, oldpatch[(g, 'DLC')][0])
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

# the folder rows go GAME by GAME like the full build wrote them
with open(os.path.join(out, 'HASHES_%s.txt' % TAG), 'w') as f:
    for r_ in rows:
        f.write('%s\t%s\t%s\t%s\t%d\t%s\t%s\n' % r_)
release_set.write_manifest(os.path.join(out, 'RELEASE_SET_%s.json' % TAG), TAG, folder, found)
# the update CIA copies in _out were only encode targets
for g in B.GAMES:
    p = os.path.join(out, os.path.basename(found[g]['update']))
    if os.path.exists(p):
        os.remove(p)
print('done; hashes in', os.path.join(out, 'HASHES_%s.txt' % TAG))
