# -*- coding: utf-8 -*-
r"""v1.9t Japanese-voice TGAA1 packaging. Only the update xdelta is re-encoded (B.build_update: same encoder, -a -A, scrubbed
source, real-source apply + two perturbed applies). The banner (jpjingle) base patch and the DLC patch are the v1.9r bytes from
the v1.9r jpvoice zip (hash-checked against HASHES_v1.9r-jpvoice.txt), renamed to the v1.9t-jpvoice tag, and decoded again here
(base -> recorded result sha, DLC -> the jpvoice DLC CIA). The zip is then made by make_zips_jpvoice.py's own README template
(module imported, constants retargeted to the v1.9t scratch folders; the script itself is not edited).

    python -B -X utf8 jpv19t_patches.py <new jpvoice base cia> <out dir for zip and HASHES>
"""
import hashlib
import io
import os
import sys
import zipfile

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = os.environ['TGAA_ROOT']
RH = os.path.join(R, '_rhdn_work')
sys.path.insert(0, RH)
import build_rhdn_patches_v15 as B           # noqa: E402
import release_set                           # noqa: E402
from build_rhdn_patches import XD, run, digest   # noqa: E402

NEWCIA, OUT = sys.argv[1], sys.argv[2]
SCR = (os.environ['TGAA_WORK'] + r'\jpv19t')
OLDZIP = os.path.join(R, 'Final', '_new', 'v1.9s', 'jpvoice', 'TGAA1', 'TGAA1-3DS-English-JPvoice-v1.9r-xdelta.zip')
OLDHASH = os.path.join(R, 'jpvoice', '_patches', 'HASHES_v1.9r-jpvoice.txt')
DLCCIA = os.path.join(R, 'Final', '_new', 'v1.9s', 'jpvoice', 'TGAA1', 'TGAA1-DLC-1.0.23-jpvoice.cia')
EN_HASHES = os.path.join(R, 'Final', '_new', 'v1.9t', 'HASHES_v1.9t.txt')
OLDTAG, JTAG = 'v1.9r-jpvoice', 'v1.9t-jpvoice'
PJ = os.path.join(SCR, 'pj'); P15 = os.path.join(SCR, 'p15'); WORK = os.path.join(SCR, 'pwork')
for d in (PJ, P15, WORK, OUT):
    os.makedirs(d, exist_ok=True)

old = {(g, k, lab): (fn, int(n), c, s) for g, k, lab, fn, n, c, s in (l.rstrip('\r\n').split('\t') for l in open(OLDHASH))}
cfg = dict(B.GAMES['TGAA1'], update=NEWCIA)
src = os.path.join(R, cfg['cci']); dsrc = os.path.join(R, cfg['dlc_jp'])
sdig, ddig_src = digest(src), digest(dsrc)
assert sdig[0] == old[('TGAA1', 'update', 'source')][3] and ddig_src[0] == old[('TGAA1', 'DLC', 'source')][3], 'JP sources differ from HASHES_v1.9r-jpvoice'

reused = {}
with zipfile.ZipFile(OLDZIP) as z:
    for k in ('base', 'DLC'):
        fn, n, c, s = old[('TGAA1', k, 'patch')]
        d = z.read(fn)
        assert len(d) == n and hashlib.sha256(d).hexdigest() == s, (k, 'v1.9r jpvoice zip member differs from HASHES')
        nn = fn.replace(OLDTAG, JTAG); assert nn != fn
        open(os.path.join(PJ, nn), 'wb').write(d); reused[k] = os.path.join(PJ, nn)
        print('reused %s -> %s %d B sha256 %s' % (fn, nn, n, s[:8]))

usrc, utgt, uxd = B.build_update('TGAA1', cfg, WORK, PJ, JTAG)      # copies NEWCIA into PJ, encodes, proves
udig = digest(utgt)
bres = os.path.join(WORK, 'base_decoded.cci')
run(XD, '-d', '-f', '-B', B.BIG, '-s', src, reused['base'], bres)
bdig = digest(bres); os.remove(bres)
assert bdig[0] == old[('TGAA1', 'base', 'result')][3], ('base result differs', bdig)
print('base patch decoded from real source == recorded jpjingle result', bdig[0])
dres = os.path.join(WORK, 'dlc_decoded.cia')
run(XD, '-d', '-f', '-B', B.BIG, '-s', dsrc, reused['DLC'], dres)
ddig = digest(dres); os.remove(dres)
assert ddig == digest(DLCCIA) and ddig[0] == old[('TGAA1', 'DLC', 'result')][3], ('DLC differs', ddig)
print('DLC patch decoded from real DLC source == TGAA1-DLC-1.0.23-jpvoice.cia', ddig[0])

items = [('update', 'source', src, sdig), ('update', 'result', utgt, udig), ('update', 'patch', uxd, digest(uxd)),
         ('DLC', 'source', dsrc, ddig_src), ('DLC', 'result', DLCCIA, ddig), ('DLC', 'patch', reused['DLC'], digest(reused['DLC'])),
         ('base', 'source', src, sdig), ('base', 'result', 'TGAA1-EN-base-%s.cci' % JTAG, bdig), ('base', 'patch', reused['base'], digest(reused['base']))]
rows = []
for kind, label, p, (s, cc, n) in items:
    rows.append(('TGAA1', kind, label, os.path.basename(p), n, cc, s))
    print('TGAA1 %-6s %-6s %-44s %12d crc32=%s sha256=%s' % (kind, label, os.path.basename(p), n, cc, s))
hp = os.path.join(PJ, 'HASHES_%s.txt' % JTAG)
with open(hp, 'w', newline='') as f:
    for r_ in rows:
        f.write('%s\t%s\t%s\t%s\t%d\t%s\t%s\n' % r_)
os.remove(utgt)                                                   # the CIA itself is staged separately

# inputs for make_zips_jpvoice: English HASHES (LF copy) + RELEASE_SET for v1.9t
with open(os.path.join(P15, 'HASHES_v1.9t.txt'), 'w', newline='') as f:
    f.write(open(EN_HASHES, newline='').read().replace('\r\n', '\n'))
folder, found = release_set.resolve(R, 'v1.9t', None)
release_set.write_manifest(os.path.join(P15, 'RELEASE_SET_v1.9t.json'), 'v1.9t', folder, found)

sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.join(R, 'jpvoice'))
import make_zips_jpvoice as M                # noqa: E402
M.META = {'TGAA1': M.META['TGAA1']}
M.TAG, M.JTAG = 'v1.9t', JTAG
M.UPD_OUT = {'TGAA1': os.path.basename(NEWCIA)}
M.P15, M.PJ, M.OUT = P15, PJ, OUT
M.main()
