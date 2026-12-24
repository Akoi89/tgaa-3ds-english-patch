# -*- coding: utf-8 -*-
r"""v1.9u English packaging, parametrised copy of build_v19t_en.py (original untouched).
Only the TGAA1 UPDATE xdelta is re-encoded (build_rhdn_patches_v15.build_update: same encoder, -a -A, scrub,
real-source apply + two perturbed-source applies). Everything else is taken byte-identically from the v1.9t-staged zips
(hash-checked against HASHES_v1.9t.txt, which is composite: TGAA1 rows carry v1.9t names, TGAA2 rows v1.9s names) and renamed to v1.9u:
  TGAA1 base (banner+manual) patch: reused; decoded from the real source, result sha256 must equal the recorded result (c89376c2).
  TGAA1 DLC patch: reused; decoded from the real DLC source, must equal the folder's EN-DLC.
  TGAA2 base/update/DLC patches: reused, hash-checked only (the TGAA2 CIAs are the same files, hardlinked), renamed to the v1.9u tag.
Writes HASHES_v1.9u.txt (LF, both games, v1.9u names) and RELEASE_SET_v1.9u.json into <pack>\_out for make_zips_v15.py.
Usage: python build_v19u_en.py <pack_dir>"""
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

TAG = 'v1.9u'
OLDTAG = {'TGAA1': 'v1.9t', 'TGAA2': 'v1.9s'}
T = os.path.join(R, 'Final', '_new', 'v1.9t')
OLDZIP = {'TGAA1': os.path.join(T, 'TGAA1-3DS-English-v1.9t-xdelta.zip'),
          'TGAA2': os.path.join(T, 'TGAA2-3DS-English-v1.9s-xdelta.zip')}
OLDHASHES = os.path.join(T, 'HASHES_v1.9t.txt')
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
    ot = OLDTAG[g]
    reused = {}
    with zipfile.ZipFile(OLDZIP[g]) as z:
        for k in ('base', 'update', 'DLC'):
            fn, n, c, s = oldrows[(g, k, 'patch')]
            if g == 'TGAA1' and k == 'update':
                continue                                  # re-encoded below
            d = z.read(fn)
            assert len(d) == n and sha_b(d) == s, (g, k, 'old zip member differs from HASHES_v1.9t')
            nn = fn.replace(ot, TAG)
            assert nn != fn
            open(os.path.join(out, nn), 'wb').write(d)
            reused[k] = os.path.join(out, nn)
            print('reused %s %s -> %s %d B sha256 %s (equals HASHES_v1.9t)' % (g, fn, nn, n, s[:8]))
    src = os.path.join(R, cfg['cci'])
    dsrc = os.path.join(R, cfg['dlc_jp'])
    sdig, ddig_src = digest(src), digest(dsrc)
    assert sdig[0] == oldrows[(g, 'base', 'source')][3] and ddig_src[0] == oldrows[(g, 'DLC', 'source')][3], 'JP sources differ from HASHES_v1.9t'
    if g == 'TGAA1':
        usrc, utgt, uxd = B.build_update(g, cfg, work, out, TAG)
        udig = digest(utgt)
        bres = os.path.join(work, '%s-EN-base-%s.cci' % (g, TAG))
        run(XD, '-d', '-f', '-B', B.BIG, '-s', src, reused['base'], bres)
        bdig = digest(bres); os.remove(bres)
        assert bdig[0] == oldrows[(g, 'base', 'result')][3], ('base result differs', bdig)
        print('%s base patch decoded from the real source == recorded result (sha256 %s)' % (g, bdig[0]))
        dres = os.path.join(work, 'dlc_decoded.cia')
        run(XD, '-d', '-f', '-B', B.BIG, '-s', dsrc, reused['DLC'], dres)
        ddig = digest(dres); os.remove(dres)
        edig = digest(cfg['en_dlc'])
        assert ddig == edig, (g, 'DLC patch output != folder EN-DLC', ddig, edig)
        print('%s DLC patch decoded from the real DLC source == %s (sha256 %s)' % (g, os.path.basename(cfg['en_dlc']), ddig[0]))
        uxd_path, utgt_path = uxd, utgt
    else:
        udig = digest(cfg['update']); edig = digest(cfg['en_dlc'])
        assert udig[0] == oldrows[(g, 'update', 'result')][3] and edig[0] == oldrows[(g, 'DLC', 'result')][3], 'TGAA2 CIA differs from v1.9t/v1.9s'
        bdig = (oldrows[(g, 'base', 'result')][3], oldrows[(g, 'base', 'result')][2], oldrows[(g, 'base', 'result')][1])
        uxd_path, utgt_path = reused['update'], cfg['update']
        print('%s CIAs equal the recorded results (carried); patches reused hash-checked and renamed to %s' % (g, TAG))
    items = [('base', 'source', src, sdig),
             ('base', 'result', '%s-EN-base-%s.cci' % (g, TAG), bdig),
             ('base', 'patch', reused['base'], digest(reused['base'])),
             ('update', 'source', src, sdig),
             ('update', 'result', utgt_path, udig),
             ('update', 'patch', uxd_path, digest(uxd_path)),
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
