# -*- coding: utf-8 -*-
"""v1.9p STAGING, TGAA2 DLC, both forms: the shipped v1.9n pair + font03 H/E/F second bar row in content 2 + costume banner
restamped "DLC 1.0.17" -> "DLC 1.0.18" in content 1 (follows the v1.9n precedent: stamp == file name).
  shipped  Final/_CURRENT/TGAA2-EN-DLC-v1.9n.cia  (NoCrypto form,  sha256 15d72698...)  -> TGAA2-EN-DLC-v1.9p.cia
  shipped  Final/_CURRENT/TGAA2-DLC-1.0.17.cia    (NCCH crypto,    sha256 6dd5030a...)  -> TGAA2-DLC-1.0.18.cia

Content 2 carries loose font files under font/. ONLY font/font03_jpn_00_AM_NOMIP.tex (512x512 A4, 131,092 B, sha bd38e893...,
byte-identical to the TGAA2 base game's font03 atlas) changes. No gfd, no other font file. Content 1 changes in exactly one
file, content1/dlc_costumepack_BM_NOMIP_HQ.tex, made by testimony_pipeline/stamp_dlc_banners.py (same tool and recipe as
v1.9n_work/build_t2dlc.py); the tool must first reproduce the SHIPPED "DLC 1.0.17" banner byte for byte. Content 0 untouched.

RULE (same as TGAA1 3.4.1 and TGAA2 base 1.0.31, build_v19p2.py / build_v19p_t2.py): for H, E, F, for every x in the glyph's
GFD cell where atlas row (cell y + 8) is 0 and row (cell y + 7, the bar) is non-zero: bar level 15 -> level 9 (153);
fainter edge level v -> max(1, round(v*0.6)). Non-zero pixels are never changed.

Recipe = v1.9n_work/build_t2dlc.py: build.py <shell> <out> 1.1.2 1=<tree> 2=<tree>.
  NoCrypto form: plaintext splice + superblock hash repair.  Encrypted form: 3dstool -ctf cfa after a null round-trip test.
TMD version (1,1,1) -> (1,1,2) = 0x0412 (the micro field is 4 bits, max 15; 2 fits).

Candidates go to SCR (scratch). Copy them to Final/_new/v1.9p_work only after verify_v19p_t2dlc.py passes.
    python -X utf8 -B build_v19p_t2dlc.py
"""
import hashlib, os, shutil, subprocess, sys
import numpy as np

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402
from a4 import decode_a4, dims as a4dims, morton       # noqa: E402
from fontlib import gfd_parse                          # noqa: E402
from tex_rgba8 import decode_rgba8                     # noqa: E402
from PIL import Image                                  # noqa: E402

SCR = (os.environ['TGAA_WORK'] + r'\hfix2dlc')
CUR = os.path.join(R, 'Final', '_CURRENT')
FLAVOURS = [
    dict(name='TGAA2-EN-DLC-v1.9p', shell=os.path.join(CUR, 'TGAA2-EN-DLC-v1.9n.cia'),
         shell_sha='15d7269862745fb9825958f4662583a340225b71843b509c2379dba9a2e6209b'),
    dict(name='TGAA2-DLC-1.0.18', shell=os.path.join(CUR, 'TGAA2-DLC-1.0.17.cia'),
         shell_sha='6dd5030a159936fb836eeca03f9f22d01d996ab7a86f7223077f7721e15d17a5'),
]
OLD_V, NEW_V = (1, 1, 1), (1, 1, 2)
FRESH = os.path.join(SCR, 'fresh_en')
TREE2 = os.path.join(SCR, 'tree_c2')
TREE1 = os.path.join(SCR, 'tree_c1')
STAMP_SCRATCH = os.path.join(SCR, 'stamp')
BANNER_SRC = os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc')
BAN_REL = 'dlc_costumepack_BM_NOMIP_HQ.tex'
STAMP_OLD, STAMP_NEW = 'DLC 1.0.17', 'DLC 1.0.18'
STAMP_BOX = (350, 233, 418, 244)
DRAW = (24, 8, 423, 247)
# content 2 of the first (font-only) round, already verified; the 1.0.18 build must reproduce it byte for byte
C2_PREV = {'TGAA2-EN-DLC-v1.9p': 'e42c1a7e6ecfd7586fbb28b934858826c781e2f3973253b37074d25e075d6be0',
           'TGAA2-DLC-1.0.18': '1cf3a411eb9c57e876bd4a9d6141243adf460bad8b3ec708e217f6fbb9f167ac'}
FONT_REL = 'font/font03_jpn_00_AM_NOMIP.tex'
GFD_REL = 'font/font03_jpn.gfd'
FONT_SHA_OLD = 'bd38e89309ea27cec9811fc443ae35d8c9ee18ab65668f7d0215613fd55d38dc'
ATLAS = 512
BAR_CELLS = {'H': (372, 1, 11), 'E': (340, 1, 8), 'F': (350, 1, 8)}
# the exact list the rule must produce (glyph, x, y, old, new); identical to the TGAA2 base list in build_v19p_t2.py
EXPECTED = [('H', 375, 9, 0, 153), ('H', 376, 9, 0, 153), ('H', 377, 9, 0, 153), ('H', 378, 9, 0, 153),
            ('E', 344, 9, 0, 153), ('E', 345, 9, 0, 153), ('E', 346, 9, 0, 34),
            ('F', 353, 9, 0, 153), ('F', 354, 9, 0, 153), ('F', 355, 9, 0, 153)]
BAR_ROW = {'H': '.6ffffffa..', 'E': '.3ffff3.', 'F': '.6ffff..'}
LOG = []


def out(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    LOG.append(s)


def check(name, cond, detail=''):
    out('%s  %s %s' % ('PASS' if cond else 'FAIL', name, detail))
    if not cond:
        raise SystemExit('ASSERTION FAILED: ' + name)


def encode_a4_raw(a, w, h, hdr):
    ys, xs = np.mgrid[0:h, 0:w]
    idx = ((ys // 8) * (w // 8) + (xs // 8)) * 64 + morton(xs & 7, ys & 7)
    nib = np.zeros(w * h, np.uint8)
    nib[idx.ravel()] = a.ravel().astype(np.uint8)
    return hdr + (nib[0::2] | (nib[1::2] << 4)).astype(np.uint8).tobytes()


def run_stamp(out_dir, text):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(R, 'testimony_pipeline', 'stamp_dlc_banners.py'),
                        BANNER_SRC, out_dir, text], capture_output=True, text=True)
    out(r.stdout.strip(), r.stderr.strip())
    if r.returncode:
        raise SystemExit('stamp_dlc_banners.py failed')
    return open(os.path.join(out_dir, 'cost', 'dlc_costumepack_BM_NOMIP_HQ.tex'), 'rb').read()


def main():
    os.makedirs(SCR, exist_ok=True)
    shells = {}
    for f in FLAVOURS:
        got = RC.sha256_file(f['shell'])
        c = Cia(f['shell'])
        check('shipped %s sha256 == %s... and size 40,249,728' % (os.path.basename(f['shell']), f['shell_sha'][:8]),
              got == f['shell_sha'] and os.path.getsize(f['shell']) == 40249728, got)
        check('  %s version %s, 3 contents, title id 0004008c001ae200' % (os.path.basename(f['shell']), OLD_V),
              c.version() == OLD_V and c.count == 3 and RC.title_id(c) == 0x0004008C001AE200, '%s %d' % (c.version(), c.count))
        shells[f['name']] = c

    # ---- the tree: a fresh extraction of the shipped NoCrypto form, content 2 only is rebuilt
    c0, rep = RC.extract_cia(FLAVOURS[0]['shell'], FRESH)
    out('extract shipped EN form:', [(i, n) for i, n, _ in rep])
    if os.path.isdir(TREE2):
        shutil.rmtree(TREE2)
    shutil.copytree(os.path.join(FRESH, 'content2'), TREE2)
    fp, gp = (os.path.join(TREE2, *r.split('/')) for r in (FONT_REL, GFD_REL))
    ftex, gfd = open(fp, 'rb').read(), open(gp, 'rb').read()
    check('font03 atlas 131092 B, sha bd38e893..., 512x512', len(ftex) == 131092 and hashlib.sha256(ftex).hexdigest() == FONT_SHA_OLD
          and a4dims(ftex) == (ATLAS, ATLAS), hashlib.sha256(ftex).hexdigest())
    gf = gfd_parse(gfd)
    check('font03 GFD: declared size 13, 921 glyphs', gf['declared'] == 13.0 and gf['n'] == 921, '%s %s' % (gf['declared'], gf['n']))
    for ch, (cx, cy, cw) in BAR_CELLS.items():
        gl = gf['glyphs'][ord(ch)]
        check('font03 %s GFD cell == (%d,%d,w%d,h15,page0)' % (ch, cx, cy, cw), (gl['x'], gl['y'], gl['w'], gl['h'], gl['page']) == (cx, cy, cw, 15, 0),
              str((gl['x'], gl['y'], gl['w'], gl['h'], gl['page'])))
    old_atlas = np.asarray(decode_a4(ftex, ATLAS, ATLAS)).copy()
    for ch, (cx, cy, cw) in BAR_CELLS.items():
        bar = ''.join('%x' % (old_atlas[cy + 7, x] // 17) if old_atlas[cy + 7, x] else '.' for x in range(cx, cx + cw))
        check('font03 %s one-row bar at cell row 7: %r' % (ch, bar), bar == BAR_ROW[ch])
    check('A4 codec round trip reproduces shipped bytes', encode_a4_raw(old_atlas // 17, ATLAS, ATLAS, ftex[:20]) == ftex)
    new_atlas = old_atlas.copy()
    changes = []
    for ch, (cx, cy, cw) in BAR_CELLS.items():
        for x in range(cx, cx + cw):
            v = int(old_atlas[cy + 7, x])
            if v and old_atlas[cy + 8, x] == 0:
                lvl = v // 17
                nl = 9 if lvl == 15 else max(1, int(round(lvl * 0.6)))
                new_atlas[cy + 8, x] = nl * 17
                changes.append((ch, x, cy + 8, 0, nl * 17))
    out('   changed pixels (glyph, x, y, old, new):', changes)
    check('rule yields exactly the expected 10-pixel list (== TGAA2 base list)', changes == EXPECTED)
    font_blob = encode_a4_raw(new_atlas // 17, ATLAS, ATLAS, ftex[:20])
    back = np.asarray(decode_a4(font_blob, ATLAS, ATLAS))
    ys, xs = np.nonzero(back != old_atlas)
    check('decode old vs new differs in exactly the listed pixels', sorted(zip(xs.tolist(), ys.tolist(), back[ys, xs].tolist())) ==
          sorted((x, y, n) for _, x, y, _, n in EXPECTED) and bool((old_atlas[ys, xs] == 0).all()))
    check('blob same length and 20 B header as shipped', len(font_blob) == len(ftex) and font_blob[:20] == ftex[:20])
    open(fp, 'wb').write(font_blob)
    out('staged 1 replacement file into content2 tree: %s (%d differing bytes)' % (FONT_REL, sum(1 for a, b in zip(ftex, font_blob) if a != b)))

    # ---- content 1: costume banner restamp (v1.9n recipe)
    if os.path.isdir(TREE1):
        shutil.rmtree(TREE1)
    shutil.copytree(os.path.join(FRESH, 'content1'), TREE1)
    bp = os.path.join(TREE1, BAN_REL)
    shipped_ban = open(bp, 'rb').read()
    repro = run_stamp(os.path.join(STAMP_SCRATCH, '_repro_1017'), STAMP_OLD)
    check('stamp tool "%s" reproduces the SHIPPED v1.9n costume banner byte for byte (%d B, sha256 %s)' % (STAMP_OLD, len(shipped_ban), hashlib.sha256(shipped_ban).hexdigest()[:16]),
          repro == shipped_ban)
    newban = run_stamp(os.path.join(STAMP_SCRATCH, '_1018'), STAMP_NEW)
    check('new banner same length, differs from shipped', len(newban) == len(shipped_ban) and newban != shipped_ban)
    open(bp, 'wb').write(newban)
    rgbS, aS = decode_rgba8(shipped_ban)
    rgbN, aN = decode_rgba8(newban)
    diff = (np.abs(rgbS.astype(int) - rgbN.astype(int)).max(axis=2) > 0) | (aS != aN)
    ys_, xs_ = np.nonzero(diff)

    def outside_of(box):
        m = np.zeros(diff.shape, bool)
        m[box[1]:box[3] + 1, box[0]:box[2] + 1] = True
        return int((diff & ~m).sum())
    check('banner pixel diff: %d changed, bbox x%d-%d y%d-%d; outside stamp box %s: %d; outside drawable: %d; alpha-0 pixels changed: %d'
          % (int(diff.sum()), xs_.min(), xs_.max(), ys_.min(), ys_.max(), STAMP_BOX, outside_of(STAMP_BOX), outside_of(DRAW), int((diff & (aS == 0)).sum())),
          outside_of(STAMP_BOX) == 0 and outside_of(DRAW) == 0 and int((diff & (aS == 0)).sum()) == 0)
    cy0, cy1, cx0, cx1 = 225, 250, 340, 425
    before = Image.fromarray(np.dstack([rgbS, aS])[cy0:cy1, cx0:cx1]).convert('RGB')
    after = Image.fromarray(np.dstack([rgbN, aN])[cy0:cy1, cx0:cx1]).convert('RGB')
    pair = Image.new('RGB', (before.width * 2 + 8, before.height), (0, 0, 0))
    pair.paste(before, (0, 0)); pair.paste(after, (before.width + 8, 0))
    pair.resize((pair.width * 4, pair.height * 4), Image.NEAREST).save(os.path.join(SCR, 'TGAA2-DLC-1.0.18_stamp_before_after_4x.png'))
    Image.fromarray(np.dstack([rgbN, aN])).convert('RGB').save(os.path.join(SCR, 'TGAA2-DLC-1.0.18_costume_banner.png'))
    out('renders: TGAA2-DLC-1.0.18_stamp_before_after_4x.png (left 1.0.17 shipped, right 1.0.18), TGAA2-DLC-1.0.18_costume_banner.png in', SCR)

    # ---- build both forms (contents 1 and 2 replaced, content 0 untouched)
    for f in FLAVOURS:
        cand = os.path.join(SCR, f['name'] + '.cia')
        if os.path.exists(cand):
            os.remove(cand)
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(R, 'testimony_pipeline', 'build.py'),
                            f['shell'], cand, '%d.%d.%d' % NEW_V, '1=%s' % TREE1, '2=%s' % TREE2], capture_output=True, text=True)
        out('== %s ==' % f['name'], r.stdout[-1200:], r.stderr[-800:])
        if r.returncode:
            raise SystemExit('build.py failed for ' + f['name'])
        oc = Cia(cand)                                   # re-parse verifies every content hash
        check('%s: built version %s, 3 contents, indices/ids equal shipped, title id unchanged' % (f['name'], NEW_V),
              oc.version() == NEW_V and oc.count == 3 and RC.content_indexes(oc) == RC.content_indexes(shells[f['name']])
              and RC.title_id(oc) == RC.title_id(shells[f['name']]))
        c2h = hashlib.sha256(bytes(oc.contents[2])).hexdigest()
        check('%s: content 2 byte-identical to the already verified font-only round' % f['name'], c2h == C2_PREV[f['name']], c2h[:16])
        out('OK %s  sha256 %s  %d bytes' % (cand, RC.sha256_file(cand), os.path.getsize(cand)))
    open(os.path.join(SCR, 'build_out.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')


if __name__ == '__main__':
    main()
