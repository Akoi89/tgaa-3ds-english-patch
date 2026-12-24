# -*- coding: utf-8 -*-
"""TGAA2-EN-DLC-v1.9f.cia + TGAA2-DLC-1.0.14.cia (v1.9f capital spacing B2, 2026-09-27)
= shipped v1.9c TGAA2-EN-DLC-v1.9c.cia (sha256 a4ec4fd6..., NoCrypto) /
TGAA2-DLC-1.0.13.cia (sha256 08b01f2b..., Capcom's NCCH encryption on contents 1-2)
with exactly TWO romfs files changed:

  content2/font/font00_jpn.gfd  the DLC's OWN font00 GFD (0x10F06), advance of T, V, W
      reduced by 1 (T 9->8, V 10->9, W 15->14; Y NOT touched), the same B2 fix v1.9f
      applies to both base games' font00. The advance is the low 12 bits of t3 = record+12;
      the three bytes are 0x47B (T), 0x4A3 (V), 0x4B7 (W), the same offsets as the base
      TGAA2 GFD. Glyph images (atlas pages) unchanged.

  content1/dlc_costumepack_BM_NOMIP_HQ.tex  restamped "DLC 1.0.14" by stamp_dlc_banners.py
      (ANCHORS['cost'] = (350, 233)), after proving "DLC 1.0.13" reproduces the shipped
      1.0.13 banner byte for byte.

Candidate build, not a release. No push, no emulator. Copy of
build_tgaa2_dlc_1013_fontD.py retargeted (shells = the SHIPPED pair in Final/_CURRENT,
sha256-checked; tree = extract of the shipped EN form, content0-2) plus the
plain-vs-encrypted romfs check from build_tgaa1_dlc_1018.py.

VERSION: shipped pair declares TMD (1, 0, 13); this build declares (1, 0, 14), filename
1.0.14. Micro is 4 bits (max 15), so 14 is valid with no carry; only 1.0.15 remains after it.

    python -B dlc_story_audit/build_tgaa2_dlc_1014.py
"""
import hashlib
import os
import shutil
import struct
import subprocess
import sys

import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402
from fontlib import gfd_parse                          # noqa: E402

MU = 0x200
CHANGED = [1, 2]
OLD_V, NEW_V = (1, 0, 13), (1, 0, 14)
STAMP_OLD, STAMP_NEW = 'DLC 1.0.13', 'DLC 1.0.14'
REF = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\_ref_TGAA2-EN-DLC-v1.9c')
SRC_ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-DLC-1.0.14-tree')
FONTD_TREE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-DLC-1.0.13-fontD')
WORKROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\TGAA2-DLC-1.0.14-merged')
OUT_ROOT = os.environ.get('MERGE_OUT_ROOT', (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9f'))
WORKLOG = (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9f_work')
BANNER_SRC = os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc')
STAMP_SCRATCH = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\_dlc_banner_check')
GFD_REL = 'content2/font/font00_jpn.gfd'
BAN_REL = 'content1/dlc_costumepack_BM_NOMIP_HQ.tex'
GFD_SHIPPED = '9662b9a7c70d04727a7289c13960e69b3e344181818b577939af85e251b0ffca'
# B2: (glyph, byte offset, old advance, new advance)
B2 = [('T', 0x47B, 9, 8), ('V', 0x4A3, 10, 9), ('W', 0x4B7, 15, 14)]
STAMP_BOX = (350, 233, 417, 244)

FLAVOURS = [
    dict(name='TGAA2-EN-DLC-v1.9f',
         shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA2-EN-DLC-v1.9c.cia'),
         shell_sha='a4ec4fd6060a6596aed2ea6e1e1e036a09c4639e0b67bbccf804a9900ecd027b'),
    dict(name='TGAA2-DLC-1.0.14',
         shell=os.path.join(R, 'Final', '_CURRENT', 'TGAA2-DLC-1.0.13.cia'),
         shell_sha='08b01f2b109c4b72a36f9f6b241456a95eb7f9aa4043c22829c4c20bc794e224'),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run_stamp(out_dir, text):
    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'stamp_dlc_banners.py'),
                        BANNER_SRC, out_dir, text], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    if r.returncode:
        raise SystemExit('stamp_dlc_banners.py failed')
    return open(os.path.join(out_dir, 'cost', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()


def prepare_tree():
    for f in FLAVOURS:
        got = RC.sha256_file(f['shell'])
        print('shell %-28s sha256 %s  expected %s' % (os.path.basename(f['shell']), got[:16], got == f['shell_sha']))
        assert got == f['shell_sha'], '%s is not the shipped 1.0.13' % f['shell']
    # reference extract of the shipped EN form (plaintext), all 3 contents
    c, rep = RC.extract_cia(FLAVOURS[0]['shell'], REF)
    print('shipped EN extract:', [(i, n) for i, n, _ in rep])
    for i in CHANGED:
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(FONTD_TREE, 'content%d' % i), os.path.join(REF, 'content%d' % i))
        print('1.0.13 pack input (_merge/TGAA2-DLC-1.0.13-fontD) content%d vs shipped: %d differ, %d missing, %d extra'
              % (i, len(d), len(ma), len(mb)))
        assert not d and not ma and not mb
    if os.path.isdir(SRC_ROOT):
        shutil.rmtree(SRC_ROOT)
    shutil.copytree(REF, SRC_ROOT)

    # --- font00 GFD: B2 (T, V, W advance -1) ---
    gp = os.path.join(SRC_ROOT, *GFD_REL.split('/'))
    old = open(gp, 'rb').read()
    assert sha(old) == GFD_SHIPPED, 'shipped DLC GFD is not 9662b9a7'
    G = gfd_parse(old)
    assert G['ver'] == 0x00010F06, hex(G['ver'])
    new = bytearray(old)
    for ch, off, a0, a1 in B2:
        g = G['glyphs'][ord(ch)]
        assert g['off'] + 12 == off, (ch, hex(g['off']))
        assert g['adv'] == a0 and old[off] == a0 and (g['t3'] & 0xFFF) == a0, (ch, g['adv'], old[off])
        new[off] = a1
        print('GFD %s record 0x%X, t3 0x%08X -> advance byte 0x%X: %d -> %d'
              % (ch, g['off'], g['t3'], off, a0, a1))
    new = bytes(new)
    diffs = [i for i in range(len(old)) if old[i] != new[i]]
    assert len(new) == len(old) and diffs == [off for _, off, _, _ in B2], diffs
    G2 = gfd_parse(new)
    chg = [chr(cp) for cp in G['glyphs'] if G['glyphs'][cp] != G2['glyphs'][cp]]
    assert sorted(chg) == ['T', 'V', 'W'], chg
    for ch, off, a0, a1 in B2:
        g, g2 = G['glyphs'][ord(ch)], G2['glyphs'][ord(ch)]
        assert g2['adv'] == a1 and all(g[k] == g2[k] for k in ('page', 'x', 'y', 'w', 'h', 't2', 'off'))
        assert (g['t3'] >> 12) == (g2['t3'] >> 12)
    assert G2['glyphs'][ord('Y')] == G['glyphs'][ord('Y')]
    open(gp, 'wb').write(new)
    print('GFD patched: %d bytes, %d bytes differ at %s; glyphs changed %s; Y unchanged; sha256 %s'
          % (len(new), len(diffs), [hex(x) for x in diffs], chg, sha(new)))

    # --- DLC version stamp ---
    repro = run_stamp(os.path.join(STAMP_SCRATCH, '_repro_check_1014'), STAMP_OLD)
    shipped_ban = open(os.path.join(REF, *BAN_REL.split('/')), 'rb').read()
    print('reproduction proof: "%s" at ANCHORS["cost"] vs SHIPPED 1.0.13 banner: %d bytes, sha256 %s vs %s, equal %s'
          % (STAMP_OLD, len(repro), sha(repro)[:16], sha(shipped_ban)[:16], repro == shipped_ban))
    assert repro == shipped_ban, 'stamp mechanism no longer reproduces the shipped banner -- do not proceed'
    newban = run_stamp(os.path.join(STAMP_SCRATCH, '_1014_banner'), STAMP_NEW)
    open(os.path.join(SRC_ROOT, *BAN_REL.split('/')), 'wb').write(newban)
    print('banner restamped "%s": sha256 %s' % (STAMP_NEW, sha(newban)))

    d_all = []
    for i in range(3):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(REF, 'content%d' % i), os.path.join(SRC_ROOT, 'content%d' % i))
        assert not ma and not mb
        d_all += ['content%d/%s' % (i, x) for x in d]
    print('1.0.14 tree vs shipped 1.0.13: differ %s' % d_all)
    assert sorted(d_all) == sorted([GFD_REL, BAN_REL]), d_all
    open(os.path.join(SRC_ROOT, '_TREE_OK'), 'w').write('ok\n')


def build_one(flavour):
    name, shell = flavour['name'], flavour['shell']
    out = os.path.join(OUT_ROOT, '%s.cia' % name)
    work = os.path.join(WORKROOT, name, 'tree')
    verify = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild\verify\%s') % name
    os.makedirs(OUT_ROOT, exist_ok=True)
    if os.path.isdir(os.path.join(WORKROOT, name)):
        shutil.rmtree(os.path.join(WORKROOT, name))
    shell_c = Cia(shell)
    assert shell_c.version() == OLD_V, shell_c.version()
    assert shell_c.count == 3, shell_c.count
    print('== %s ==' % name)
    print('shell', os.path.basename(shell), 'version', shell_c.version(), 'contents', shell_c.count)
    os.makedirs(work, exist_ok=True)
    for i in CHANGED:
        shutil.copytree(os.path.join(SRC_ROOT, 'content%d' % i), os.path.join(work, 'content%d' % i))
    args = [sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'), shell, out, '%d.%d.%d' % NEW_V]
    args += ['%d=%s' % (i, os.path.join(work, 'content%d' % i)) for i in CHANGED]
    r = subprocess.run(args, capture_output=True, text=True)
    print(r.stdout[-2500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed for %s' % name)

    out_c = Cia(out)
    assert out_c.version() == NEW_V, out_c.version()
    print('built', os.path.basename(out), 'version', out_c.version(), 'contents', out_c.count)
    shell_ids = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    out_ids = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id  shell 0x%016X  built 0x%016X  match %s' % (shell_ids[0], out_ids[0], shell_ids[0] == out_ids[0]))
    print('content count/indexes match %s' % (shell_ids[1:] == out_ids[1:]))
    assert shell_ids == out_ids
    print('size shell %d built %d' % (os.path.getsize(shell), os.path.getsize(out)))

    for i in range(shell_c.count):
        a, b = bytes(shell_c.contents[i]), bytes(out_c.contents[i])
        print('  content %d NCCH flags[7] shell 0x%02X built 0x%02X' % (i, a[0x18F], b[0x18F]))
        assert a[0x18B:0x190] == b[0x18B:0x190], 'crypto flags changed on content %d' % i
        if i in CHANGED:
            continue
        print('  content %d (untouched) byte-identical to shell: %s' % (i, a == b))
        assert a == b
    for i in CHANGED:
        a, b = shell_c.contents[i], out_c.contents[i]
        romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
        outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
        header_fields = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
        unexpected = [x for x in outside if not any(x[0] >= lo and x[1] <= hi for lo, hi in header_fields)]
        print('  content %d  size %d -> %d  header diffs outside romfs: %s  unexpected: %s'
              % (i, len(a), len(b), outside, unexpected))
        assert not unexpected

    RC.extract_cia(out, verify)
    tot = [0, 0, 0]
    for i in range(3):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(SRC_ROOT, 'content%d' % i), os.path.join(verify, 'content%d' % i))
        tot[0] += len(d); tot[1] += len(ma); tot[2] += len(mb)
    print('romfs vs 1.0.14 tree, all 3 contents: %d differ, %d missing-in-built, %d extra-in-built' % tuple(tot))
    assert tot == [0, 0, 0]
    h = RC.sha256_file(out)
    print('OK %s  sha256 %s  %d bytes\n' % (out, h, os.path.getsize(out)))
    return out, h, verify


def render_stamp():
    from PIL import Image
    from tex_rgba8 import decode_rgba8
    rgbS, aS = decode_rgba8(open(os.path.join(REF, *BAN_REL.split('/')), 'rb').read())
    rgbN, aN = decode_rgba8(open(os.path.join(SRC_ROOT, *BAN_REL.split('/')), 'rb').read())
    diff = (np.abs(rgbS.astype(int) - rgbN.astype(int)).max(axis=2) > 0) | (aS != aN)
    ys, xs = np.nonzero(diff)

    def outside_of(box):
        x0, y0, x1, y1 = box
        m = np.zeros(diff.shape, bool)
        m[y0:y1 + 1, x0:x1 + 1] = True
        return int((diff & ~m).sum())
    # STAMP_BOX is the 1.0.13 script's box (sized for "DLC 1.0.12"); "DLC 1.0.14" is 1 px wider,
    # so the real limit checked is the banner's drawable area (x 24..423, y 8..247, stamp_dlc_banners.py).
    DRAW = (24, 8, 423, 247)
    ext = [(int(x), int(y), int(np.abs(rgbS[y, x].astype(int) - rgbN[y, x].astype(int)).max()))
           for y, x in zip(ys, xs) if x > STAMP_BOX[2]]
    print('banner pixel diff: %d changed, bbox x%d-%d y%d-%d; outside the 1.0.13 stamp box %s: %d %s; '
          'outside the drawable area %s: %d; alpha-0 pixels changed %d'
          % (int(diff.sum()), xs.min(), xs.max(), ys.min(), ys.max(), STAMP_BOX, outside_of(STAMP_BOX), ext,
             DRAW, outside_of(DRAW), int((diff & (aS == 0)).sum())))
    # tightened 2026-09-27: the stamp box widened by 1 px for the wider final digit, not the whole banner
    STAMP_BOX_1014 = (STAMP_BOX[0], STAMP_BOX[1], STAMP_BOX[2] + 1, STAMP_BOX[3])
    assert outside_of(STAMP_BOX_1014) == 0 and outside_of(DRAW) == 0 and int((diff & (aS == 0)).sum()) == 0
    cy0, cy1, cx0, cx1 = 225, 250, 340, 425
    before = Image.fromarray(np.dstack([rgbS, aS])[cy0:cy1, cx0:cx1]).convert('RGB')
    after = Image.fromarray(np.dstack([rgbN, aN])[cy0:cy1, cx0:cx1]).convert('RGB')
    pair = Image.new('RGB', (before.width * 2 + 8, before.height), (0, 0, 0))
    pair.paste(before, (0, 0)); pair.paste(after, (before.width + 8, 0))
    pair = pair.resize((pair.width * 4, pair.height * 4), Image.NEAREST)
    p1 = os.path.join(WORKLOG, 'TGAA2-DLC-1.0.14_stamp_before_after_4x.png')
    pair.save(p1)
    full = Image.fromarray(np.dstack([rgbN, aN])).convert('RGB')
    p2 = os.path.join(WORKLOG, 'TGAA2-DLC-1.0.14_costume_banner.png')
    full.save(p2)
    print('renders: %s ; %s' % (p1, p2))


def main():
    if '--render-only' in sys.argv:
        render_stamp()
        return
    os.makedirs(WORKROOT, exist_ok=True)
    prepare_tree()
    results = {}
    for f in FLAVOURS:
        results[f['name']] = build_one(f)
    pv, ev = results['TGAA2-EN-DLC-v1.9f'][2], results['TGAA2-DLC-1.0.14'][2]
    tot = [0, 0, 0]
    for i in range(3):
        d, ma, mb, na, nb = RC.tree_diff(os.path.join(pv, 'content%d' % i), os.path.join(ev, 'content%d' % i))
        tot[0] += len(d); tot[1] += len(ma); tot[2] += len(mb)
    print('plain vs encrypted flavour, romfs identical: %d differ, %d missing, %d extra (3 contents)' % tuple(tot))
    assert tot == [0, 0, 0]
    render_stamp()
    print('\nALL CHECKS PASSED')
    for name, (out, h, _) in results.items():
        print('%s  sha256 %s  %d bytes' % (out, h, os.path.getsize(out)))


if __name__ == '__main__':
    main()
