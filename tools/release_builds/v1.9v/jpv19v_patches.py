# -*- coding: utf-8 -*-
r"""v1.9v Japanese-voice packaging, both games (parametrized from jpv19u_patches.py; original untouched).
Both UPDATE xdeltas are re-encoded (B.build_update: same encoder, -a -A, scrubbed source, real-source apply + two perturbed applies).
Reused byte for byte, hash-checked, then DECODED again from the real sources:
  TGAA1: banner (jpjingle) base patch + DLC patch from the v1.9u JPvoice zip (HASHES_v1.9u-jpvoice.txt), renamed v1.9v-jpvoice.
  TGAA2: base patch (the v1.9r banner-only one, name kept: TGAA2-v1.9r-base.xdelta) and DLC patch from the v1.9r JPvoice zip (HASHES_v1.9r-jpvoice.txt
         and v1.9r HASHES_v1.9r.txt), DLC renamed v1.9v-jpvoice.
The zips come from make_zips_jpvoice.py's own README template (module imported, constants retargeted; template edited for v1.9v, backup .bak_v19v).

    python -B -X utf8 jpv19v_patches.py <out dir for zips + HASHES>
"""
import hashlib
import os
import shutil
import sys
import zipfile

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stdout._utf8_wrapped = True                       # make_zips_jpvoice would otherwise wrap stdout a second time
R = os.environ['TGAA_ROOT']
RH = os.path.join(R, '_rhdn_work')
sys.path.insert(0, RH)
import build_rhdn_patches_v15 as B           # noqa: E402
import release_set                           # noqa: E402
from build_rhdn_patches import XD, run, digest   # noqa: E402

OUT = sys.argv[1]
SCR = (os.environ['TGAA_WORK'] + r'\v19v\jpp')
NEWD = os.path.join(R, 'Final', '_new', 'v1.9v')
U = os.path.join(R, 'Final', '_new', 'v1.9u'); UW = os.path.join(R, 'Final', '_new', 'v1.9u_work')
RW = os.path.join(R, 'Final', '_new', 'v1.9r_work'); RR = os.path.join(R, 'Final', '_new', 'v1.9r')
CUR = os.path.join(R, 'Final', '_CURRENT')
OLDZIP = {'TGAA1': os.path.join(U, 'jpvoice', 'TGAA1', 'TGAA1-3DS-English-JPvoice-v1.9u-xdelta.zip'),
          'TGAA2': os.path.join(CUR, 'jpvoice', 'TGAA2', 'TGAA2-3DS-English-JPvoice-v1.9r-xdelta.zip')}
OLDZIP_SHA = {'TGAA1': '05e26e448d45ff6f069464016b499769fbc73aab84c7154a560bee2f17233fce', 'TGAA2': '9e164337965297b0c2fd8bd416de0fa225c51b074ef296274f8aa0f60d86892d'}
OLDHASH = {'TGAA1': os.path.join(UW, 'HASHES_v1.9u-jpvoice.txt'), 'TGAA2': os.path.join(RW, 'HASHES_v1.9r-jpvoice.txt')}
OLD_ENHASH_T2 = os.path.join(RR, 'HASHES_v1.9r.txt')      # TGAA2 base (banner) patch rows of the v1.9r main set
OLDJTAG = {'TGAA1': 'v1.9u-jpvoice', 'TGAA2': 'v1.9r-jpvoice'}
JTAG = 'v1.9v-jpvoice'
NEWCIA = {'TGAA1': os.path.join(NEWD, 'jpvoice', 'TGAA1', 'TGAA1-base-3.4.5-jpvoice.cia'),
          'TGAA2': os.path.join(NEWD, 'jpvoice', 'TGAA2', 'TGAA2-base-1.0.33-jpvoice.cia')}
DLCCIA = {'TGAA1': os.path.join(NEWD, 'jpvoice', 'TGAA1', 'TGAA1-DLC-1.0.23-jpvoice.cia'),
          'TGAA2': os.path.join(NEWD, 'jpvoice', 'TGAA2', 'TGAA2-DLC-1.0.19-jpvoice.cia')}
EN_PACK_OUT = (os.environ['TGAA_WORK'] + r'\v19v\pack\_out')
PJ = os.path.join(SCR, 'pj'); P15 = os.path.join(SCR, 'p15'); WORK = os.path.join(SCR, 'pwork')
for d in (PJ, P15, WORK, OUT):
    os.makedirs(d, exist_ok=True)


def rows_of(path):
    return {(g, k, lab): (fn, int(n), c, s) for g, k, lab, fn, n, c, s in (l.rstrip('\r\n').split('\t') for l in open(path))}


def sha_b(d):
    return hashlib.sha256(d).hexdigest()


rows_out = []          # for HASHES_v1.9v-jpvoice.txt (work folder; all rows)
rows_pj = []           # rows given to make_zips_jpvoice (no TGAA2 base rows: that game takes the else branch)
for g in ('TGAA1', 'TGAA2'):
    old = rows_of(OLDHASH[g])
    zs = hashlib.sha256()
    with open(OLDZIP[g], 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            zs.update(b)
    assert zs.hexdigest() == OLDZIP_SHA[g], (g, 'old jpvoice zip is not the expected file')
    cfg = dict(B.GAMES[g], update=NEWCIA[g])
    src = os.path.join(R, cfg['cci']); dsrc = os.path.join(R, cfg['dlc_jp'])
    sdig, ddig_src = digest(src), digest(dsrc)
    assert sdig[0] == old[(g, 'update', 'source')][3] and ddig_src[0] == old[(g, 'DLC', 'source')][3], 'JP sources differ from the old HASHES'
    # --- reused members
    reused = {}
    with zipfile.ZipFile(OLDZIP[g]) as z:
        for k in ('base', 'DLC'):
            if g == 'TGAA2' and k == 'base':
                en = rows_of(OLD_ENHASH_T2)
                fn, n, c, s = en[(g, 'base', 'patch')]
                zname = fn                                             # TGAA2-v1.9r-base.xdelta, name kept
                nn = fn
            else:
                fn, n, c, s = old[(g, k, 'patch')]
                zname = fn
                nn = fn.replace(OLDJTAG[g], JTAG); assert nn != fn
            d = z.read(zname)
            assert len(d) == n and sha_b(d) == s, (g, k, 'old jpvoice zip member differs from the old HASHES', zname)
            dst = os.path.join(PJ if not (g == 'TGAA2' and k == 'base') else P15, nn)
            open(dst, 'wb').write(d); reused[k] = dst
            print('reused %s %s -> %s %d B sha256 %s (equals the old HASHES row)' % (g, zname, nn, n, s[:8]))
    # --- re-encoded update
    usrc, utgt, uxd = B.build_update(g, cfg, WORK, PJ, JTAG)      # copies NEWCIA into PJ, encodes, proves (real + 2 perturbed)
    udig = digest(utgt)
    assert udig == digest(NEWCIA[g])
    # --- re-decode of the reused patches against the real sources
    bres = os.path.join(WORK, 'base_decoded.cci')
    run(XD, '-d', '-f', '-B', B.BIG, '-s', src, reused['base'], bres)
    bdig = digest(bres); os.remove(bres)
    if g == 'TGAA2':
        en = rows_of(OLD_ENHASH_T2)
        want_b = en[(g, 'base', 'result')]
        assert bdig[0] == want_b[3], ('TGAA2 base result differs', bdig)
        print('TGAA2 base patch (v1.9r banner-only) decoded from the real source == recorded v1.9r result %s (sha256 %s)' % (want_b[0], bdig[0]))
    else:
        assert bdig[0] == old[(g, 'base', 'result')][3], ('base result differs', bdig)
        print('TGAA1 base patch decoded from real source == recorded jpjingle result', bdig[0])
    dres = os.path.join(WORK, 'dlc_decoded.cia')
    run(XD, '-d', '-f', '-B', B.BIG, '-s', dsrc, reused['DLC'], dres)
    ddig = digest(dres); os.remove(dres)
    assert ddig == digest(DLCCIA[g]) and ddig[0] == old[(g, 'DLC', 'result')][3], ('DLC differs', g, ddig)
    print('%s DLC patch decoded from real DLC source == %s' % (g, os.path.basename(DLCCIA[g])), ddig[0])
    items = [('update', 'source', src, sdig), ('update', 'result', utgt, udig), ('update', 'patch', uxd, digest(uxd)),
             ('DLC', 'source', dsrc, ddig_src), ('DLC', 'result', DLCCIA[g], ddig), ('DLC', 'patch', reused['DLC'], digest(reused['DLC']))]
    for kind, label, p, (s, cc, n) in items:
        rows_pj.append((g, kind, label, os.path.basename(p), n, cc, s)); rows_out.append(rows_pj[-1])
        print('%s %-6s %-6s %-44s %12d crc32=%s sha256=%s' % (g, kind, label, os.path.basename(p), n, cc, s))
    if g == 'TGAA1':
        for kind, label, p, (s, cc, n) in [('base', 'source', src, sdig), ('base', 'result', 'TGAA1-EN-base-%s.cci' % JTAG, bdig), ('base', 'patch', reused['base'], digest(reused['base']))]:
            rows_pj.append((g, kind, label, os.path.basename(p), n, cc, s)); rows_out.append(rows_pj[-1])
            print('%s %-6s %-6s %-44s %12d crc32=%s sha256=%s' % (g, kind, label, os.path.basename(p), n, cc, s))
    else:
        # TGAA2: the carried banner patch, listed in the work-folder HASHES only (make_zips takes it from the English-side table)
        for kind, label, p, (s, cc, n) in [('base', 'source', src, sdig), ('base', 'result', 'TGAA2-EN-base-v1.9r.cci', bdig), ('base', 'patch', reused['base'], digest(reused['base']))]:
            rows_out.append((g, kind, label, os.path.basename(p), n, cc, s))
            print('%s %-6s %-6s %-44s %12d crc32=%s sha256=%s (v1.9r banner-only patch, carried)' % (g, kind, label, os.path.basename(p), n, cc, s))
    os.remove(utgt)                                               # the CIA itself is staged separately

hp = os.path.join(PJ, 'HASHES_%s.txt' % JTAG)
with open(hp, 'w', newline='') as f:
    for r_ in rows_pj:
        f.write('%s\t%s\t%s\t%s\t%d\t%s\t%s\n' % r_)
with open(os.path.join(OUT, 'HASHES_%s.txt' % JTAG), 'w', newline='') as f:
    for r_ in rows_out:
        f.write(('%s\t%s\t%s\t%s\t%d\t%s\t%s\r\n' % r_))

# inputs for make_zips_jpvoice: the English v1.9v HASHES (LF copy) with the TGAA2 base rows replaced by the carried v1.9r ones; RELEASE_SET for v1.9v
en_rows = [l.rstrip('\r\n').split('\t') for l in open(os.path.join(NEWD, 'HASHES_v1.9v.txt'), newline='')]
t2 = rows_of(OLD_ENHASH_T2)
with open(os.path.join(P15, 'HASHES_v1.9v.txt'), 'w', newline='') as f:
    for r_ in en_rows:
        if r_[0] == 'TGAA2' and r_[1] == 'base' and r_[2] in ('result', 'patch'):
            fn, n, c, s = t2[('TGAA2', 'base', r_[2])]
            r_ = ['TGAA2', 'base', r_[2], fn, str(n), c, s]
        f.write('\t'.join(r_) + '\n')
folder, found = release_set.resolve(R, 'v1.9v', None)
release_set.write_manifest(os.path.join(P15, 'RELEASE_SET_v1.9v.json'), 'v1.9v', folder, found)

sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.join(R, 'jpvoice'))
import make_zips_jpvoice as M                # noqa: E402
M.TAG, M.JTAG = 'v1.9v', JTAG
M.UPD_OUT = {'TGAA1': os.path.basename(NEWCIA['TGAA1']), 'TGAA2': os.path.basename(NEWCIA['TGAA2'])}
M.BASE_TAG = {'TGAA2': 'v1.9r'}
M.TAG_NOTE = {
    'TGAA1': (
        "\nIn v1.9v the only change from v1.9u is the line layout of a few Court Record pages:\n"
        "the words are the same. One of them (Jezaille's Report) was checked on screen in an\n"
        "emulator on the main English build; the others, and this Japanese-voice build of it,\n"
        "have not been seen on screen. The DLC and banner patches are the v1.9r ones."),
    'TGAA2': (
        "\nIn v1.9v the only change from v1.9u is the line layout of one Court Record page (an\n"
        "autopsy report): the words are the same. That page was not seen on screen in any build.\n"
        "The only page of this release checked on screen was in the first game, on its main\n"
        "English build in an emulator. The DLC and banner patches are the v1.9r ones.")}
M.P15, M.PJ, M.OUT = P15, PJ, OUT
M.main()
