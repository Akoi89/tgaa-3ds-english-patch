# -*- coding: utf-8 -*-
r"""v1.9v English packaging, parametrised copy of build_v19u_en.py (original untouched).
BOTH UPDATE xdeltas are re-encoded (TGAA1 3.4.5 and TGAA2 1.0.33) with build_rhdn_patches_v15.build_update: same encoder,
-a -A, header scrub, real-source apply + two perturbed-source applies. Everything else is taken byte-identically from the
v1.9u-staged zips (hash-checked against HASHES_v1.9u.txt) and renamed to v1.9v:
  base (banner+manual) patch, both games: reused; decoded from the real source, result sha256 must equal the recorded result.
  DLC patch, both games: reused; decoded from the real DLC source, must equal the folder's EN-DLC.
Writes HASHES_v1.9v.txt (LF) and RELEASE_SET_v1.9v.json into <pack>\_out for make_zips_v15.py.
Usage: python build_v19v_en.py <pack_dir>"""
import os
import sys
import zipfile
import hashlib

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
RH = (os.environ['TGAA_ROOT'] + r'\_rhdn_work')
sys.path.insert(0, RH)
import build_rhdn_patches_v15 as B  # noqa: E402
import release_set  # noqa: E402
from build_rhdn_patches import R, XD, run, digest  # noqa: E402

TAG = 'v1.9v'
OLDTAG = 'v1.9u'
T = os.path.join(R, 'Final', '_new', 'v1.9u')
OLDZIP = {g: os.path.join(T, '%s-3DS-English-v1.9u-xdelta.zip' % g) for g in ('TGAA1', 'TGAA2')}
OLDHASHES = os.path.join(T, 'HASHES_v1.9u.txt')
pack = sys.argv[1]
out = os.path.join(pack, '_out'); work = os.path.join(pack, '_build')
os.makedirs(out, exist_ok=True); os.makedirs(work, exist_ok=True)

folder, found = release_set.resolve(R, TAG, None)
release_set.describe(folder, found)
for g, cfg in B.GAMES.items():
    cfg.update(update=found[g]['update'], dlc=found[g]['dlc'], en_dlc=found[g]['en_dlc'])

old = [l.rstrip('\r\n').split('\t') for l in open(OLDHASHES)]
oldrows = {(g, k, lab): (fn, int(n), c, s) for g, k, lab, fn, n, c, s in old}


def sha_b(d):
    return hashlib.sha256(d).hexdigest()


rows = []
for g, cfg in B.GAMES.items():
    reused = {}
    with zipfile.ZipFile(OLDZIP[g]) as z:
        for k in ('base', 'update', 'DLC'):
            fn, n, c, s = oldrows[(g, k, 'patch')]
            if k == 'update':
                continue                                  # re-encoded below
            d = z.read(fn)
            assert len(d) == n and sha_b(d) == s, (g, k, 'old zip member differs from HASHES_v1.9u')
            nn = fn.replace(OLDTAG, TAG)
            assert nn != fn
            open(os.path.join(out, nn), 'wb').write(d)
            reused[k] = os.path.join(out, nn)
            print('reused %s %s -> %s %d B sha256 %s (equals HASHES_v1.9u)' % (g, fn, nn, n, s[:8]))
    src = os.path.join(R, cfg['cci'])
    dsrc = os.path.join(R, cfg['dlc_jp'])
    sdig, ddig_src = digest(src), digest(dsrc)
    assert sdig[0] == oldrows[(g, 'base', 'source')][3] and ddig_src[0] == oldrows[(g, 'DLC', 'source')][3], 'JP sources differ from HASHES_v1.9u'
    usrc, utgt, uxd = B.build_update(g, cfg, work, out, TAG)
    udig = digest(utgt)
    bres = os.path.join(work, '%s-EN-base-%s.cci' % (g, TAG))
    run(XD, '-d', '-f', '-B', B.BIG, '-s', src, reused['base'], bres)
    bdig = digest(bres); os.remove(bres)
    assert bdig[0] == oldrows[(g, 'base', 'result')][3], ('base result differs', g, bdig)
    print('%s base patch decoded from the real source == recorded result (sha256 %s)' % (g, bdig[0]))
    dres = os.path.join(work, 'dlc_decoded.cia')
    run(XD, '-d', '-f', '-B', B.BIG, '-s', dsrc, reused['DLC'], dres)
    ddig = digest(dres); os.remove(dres)
    edig = digest(cfg['en_dlc'])
    assert ddig == edig, (g, 'DLC patch output != folder EN-DLC', ddig, edig)
    assert edig[0] == oldrows[(g, 'DLC', 'result')][3], (g, 'EN-DLC differs from the recorded result')
    print('%s DLC patch decoded from the real DLC source == %s (sha256 %s)' % (g, os.path.basename(cfg['en_dlc']), ddig[0]))
    items = [('base', 'source', src, sdig),
             ('base', 'result', '%s-EN-base-%s.cci' % (g, TAG), bdig),
             ('base', 'patch', reused['base'], digest(reused['base'])),
             ('update', 'source', src, sdig),
             ('update', 'result', utgt, udig),
             ('update', 'patch', uxd, digest(uxd)),
             ('DLC', 'source', dsrc, ddig_src),
             ('DLC', 'result', cfg['en_dlc'], edig),
             ('DLC', 'patch', reused['DLC'], digest(reused['DLC']))]
    for kind, label, p, (s, cc, n) in items:
        rows.append((g, kind, label, os.path.basename(p), n, cc, s))
        print('%s %-6s %-6s %-40s %12d crc32=%s sha256=%s' % (g, kind, label, os.path.basename(p), n, cc, s))

with open(os.path.join(out, 'HASHES_%s.txt' % TAG), 'w', newline='') as f:
    for r_ in rows:
        f.write('%s\t%s\t%s\t%s\t%d\t%s\t%s\n' % r_)
release_set.write_manifest(os.path.join(out, 'RELEASE_SET_%s.json' % TAG), TAG, folder, found)
for g in B.GAMES:
    p = os.path.join(out, os.path.basename(found[g]['update']))
    if os.path.exists(p):
        os.remove(p)
print('done; hashes in', os.path.join(out, 'HASHES_%s.txt' % TAG))
