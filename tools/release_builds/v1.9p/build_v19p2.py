# -*- coding: utf-8 -*-
"""v1.9p rev2 STAGING (build_v19p2.py = build_v19p.py + the font03 H/E/F second bar row, 2026-10-28).
Same as build_v19p.py below, plus a sixth changed file: archive/UI_cmn_jpn.arc, member font03 atlas, 10 pixels.
The candidate is written to CAND (scratch); it is copied over the staged CIA only after verify_v19p2.py passes.

v1.9p STAGING: TGAA1-base-3.4.1 = shipped TGAA1-base-3.4.0.cia (2 contents: 0 = game update NoCrypto CXI,
1 = English eManual CFA) with 5 redrawn pictures swapped into content 0 (+ font03 atlas H/E/F bar row in rev2) and the .code stamp 'ENG 3.4.0' -> 'ENG 3.4.1'.

Lineage: v1.9o_work/build_v19o.py (stamp_ncch, FIELD_OLD/FIELD_NEW, 3.3.15 -> 3.4.0) and
         v1.9n_work/build_t1upd.py (copy a mirrored romfs tree over existing files, testimony_pipeline/build.py NoCrypto
         splice, built-vs-shell tree diff). Nothing else is touched. Output: Final/_new/v1.9p_work/TGAA1-base-3.4.1.cia

    python -X utf8 -B build_v19p.py            (runs everything; any failed assertion stops it)
"""
import hashlib, os, shutil, struct, subprocess, sys
import numpy as np
from PIL import Image

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T1\_work'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
from patch_code_string import exefs_files, MU         # noqa: E402
import rebuild_common as RC                            # noqa: E402
import fixlib                                          # noqa: E402
from dgs2tool.arc import parse_arc, build_arc_bytes, _extension   # noqa: E402
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
from a4 import decode_a4, dims as a4dims, morton   # noqa: E402
from fontlib import gfd_parse   # noqa: E402

W = os.path.join(R, 'Final', '_new', 'v1.9p_work')
SCR = (os.environ['TGAA_WORK'] + r'\hfix\v19p2')
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA1-base-3.4.0.cia')
SHELL_SHA = 'd9c4575dd7d5f2beb967a5305e7df7826b34aa76433fd1df097df8fde23d364c'
OUT = (os.environ['TGAA_WORK'] + r'\hfix\TGAA1-base-3.4.1_rev2_candidate.cia')   # CAND; staged file replaced only after verify passes
FRESH = os.path.join(SCR, 'fresh')
WORK = os.path.join(SCR, 'tree')
STAMPED = os.path.join(SCR, 'shell-stamped.cia')
VERIFY = os.path.join(SCR, 'verify')
OLD_V, NEW_V = (3, 4, 0), (3, 4, 1)
CODE_OFF = 0xD6B88
FIELD_OLD = b'ENG 3.4.0\x00\x00\x00\x01\x00\x00\x01'
FIELD_NEW = b'ENG 3.4.1\x00\x00\x00\x01\x00\x00\x01'
assert len(FIELD_OLD) == len(FIELD_NEW) == 16

GF = (os.environ['TGAA_WORK'] + r'\pics\redraw\gemini_fit')
CARD_PNG = GF + r'\card\cardG1c_512.png'
CARD_RT = GF + r'\card\RT_G1c.png'
CARD_ICON = GF + r'\card\icon128_G1c.png'
MED_TEX = GF + r'\medical\G2d_item0_03_10_1.tex'
MED_RT = GF + r'\medical\RT_G2d.png'
MED_ICON = GF + r'\medical\icon128_G2d.png'
JPRAW = (os.environ['TGAA_WORK'] + r'\pics\raw\jp')
ARC_FONT = 'archive/UI_cmn_jpn.arc'
M_FONT = 'UI/0_system/00_font/font03_jpn_00_AM_NOMIP.tex'
FONT_SHA_OLD = 'e4f6e708'
# RULE (2026-10-28, replaces the first fixed x ranges: E and F bars are narrower than assumed):
# for H (cell 208,21), E (170,21), F (182,21), for every x in the GFD cell where atlas y=29 (cell row 8) is 0 and y=28 (cell row 7,
# the bar) is non-zero: level 15 -> level 9 (153); fainter edge level v -> max(1, round(v*0.6)). y=29 pixels already non-zero are untouched.
BAR_CELLS = {'H': (208, 21, 11), 'E': (170, 21, 8), 'F': (182, 21, 8)}   # x, y, width (from font03_jpn.gfd; asserted below)
# the exact list the rule must produce (printed by hfix/final_sim.py): (glyph, x, y, old, new)
EXPECTED = [('H', 211, 29, 0, 153), ('H', 212, 29, 0, 153), ('H', 213, 29, 0, 153), ('H', 214, 29, 0, 153),
            ('E', 174, 29, 0, 153), ('E', 175, 29, 0, 153), ('E', 176, 29, 0, 34),
            ('F', 185, 29, 0, 153), ('F', 186, 29, 0, 153), ('F', 187, 29, 0, 153)]

ARC_CARD = 'archive/evi3d_0_04_00_jpn.arc'
M_CARD = 'item/item0_04_00/model/item0_04_00_0_BM_NOMIP.tex'
ARC_M10 = 'archive/evi3d_0_03_10_jpn.arc'
M_M10 = 'item/item0_03_10/model/item0_03_10_1_BM_NOMIP.tex'
ARC_M00 = 'archive/evi3d_0_03_00_jpn.arc'
M_M00 = 'item/item0_03_00/model/item0_03_00_1_BM_NOMIP.tex'
ICON_CARD = 'UI/2_doc/20_evi/tex/item0_04_10_BM_NOMIP_HQ.tex'
ICON_MED = 'UI/2_doc/20_evi/tex/item0_03_10_BM_NOMIP_HQ.tex'

LOG = []


def out(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    LOG.append(s)


def check(name, cond, detail=''):
    out('%s  %s %s' % ('PASS' if cond else 'FAIL', name, detail))
    if not cond:
        raise SystemExit('ASSERTION FAILED: ' + name)


def rgb_eq(a, b):
    return a.shape[:2] == b.shape[:2] and bool((a[..., :3] == b[..., :3]).all())


def arc_member(arc, want):
    """entry whose name + extension == want (or name == want)"""
    hits = [e for e in arc['entries'] if e.name == want or e.name + _extension(e.extension_hash) == want]
    assert len(hits) == 1, (want, [e.name for e in arc['entries']])
    return hits[0]


def stamp_ncch(ncch):
    d = bytearray(ncch)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytes(d[start:start + size])
        assert code.count(b'ENG 3.') == 1 and code.find(b'ENG 3.4.0\x00') == CODE_OFF, 'stamp not where it was'
        assert code[CODE_OFF:CODE_OFF + 16] == FIELD_OLD, code[CODE_OFF:CODE_OFF + 16]
        code = code[:CODE_OFF] + FIELD_NEW + code[CODE_OFF + 16:]
        assert code[CODE_OFF:CODE_OFF + 16] == FIELD_NEW and len(code) == size
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(code).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def encode_a4_raw(a, w, h, hdr):
    """same layout as s11_fix_thicken.encode_a4 (8x8 tiles, Morton inside, low nibble = even pixel), on an array of levels 0..15"""
    ys, xs = np.mgrid[0:h, 0:w]
    idx = ((ys // 8) * (w // 8) + (xs // 8)) * 64 + morton(xs & 7, ys & 7)
    nib = np.zeros(w * h, np.uint8)
    nib[idx.ravel()] = a.ravel().astype(np.uint8)
    return hdr + (nib[0::2] | (nib[1::2] << 4)).astype(np.uint8).tobytes()


def main():
    os.makedirs(W, exist_ok=True)
    os.makedirs(SCR, exist_ok=True)
    check('shell is shipped 3.4.0 (sha256)', RC.sha256_file(SHELL) == SHELL_SHA, SHELL_SHA)
    shell_c = Cia(SHELL)
    check('shell version 3.4.0, 2 contents', shell_c.version() == OLD_V and shell_c.count == 2,
          '%s %d' % (shell_c.version(), shell_c.count))
    manual_sha = hashlib.sha256(shell_c.contents[1]).hexdigest()
    out('shell content 1 (manual CFA) %d B sha256 %s' % (len(shell_c.contents[1]), manual_sha))

    # ---- extract the shipped tree
    c0, rep = RC.extract_cia(SHELL, FRESH)
    out('extract shell:', [(i, n) for i, n, _ in rep])
    fresh0 = os.path.join(FRESH, 'content0')
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)
    check('shipped tree has no /.done', not os.path.exists(os.path.join(WORK, '.done')))

    def shipped(rel):
        return open(os.path.join(fresh0, rel.replace('/', os.sep)), 'rb').read()

    # ---- swap 1: card (ETC1)
    arc_c_raw = shipped(ARC_CARD)
    arc_c = parse_arc(arc_c_raw)
    check('card arc null round trip', build_arc_bytes(arc_c) == arc_c_raw, '%d members' % len(arc_c['entries']))
    e = arc_member(arc_c, M_CARD)
    orig = e.data
    ours = open((os.environ['TGAA_WORK'] + r'\pics\raw\ours\item0_04_00_0_BM_NOMIP.tex'), 'rb').read()
    check('3.4.0 card member == the member the candidates were fitted against (pics\\raw\\ours)', orig == ours)
    check('card member is ETC1 512x512 131092 B', len(orig) == 131092 and orig[13] == 11 and fixlib.dec.dims(orig) == (512, 512))
    comp = np.asarray(Image.open(CARD_PNG).convert('RGB'))
    rgba = np.concatenate([comp, np.full((512, 512, 1), 255, np.uint8)], 2)
    touch = np.zeros((512, 512), bool)
    touch[:, 256:] = True
    card_blob = fixlib.encode(orig, rgba, touch)
    d1 = fixlib.decode1(card_blob)
    d2 = fixlib.decode2(card_blob)
    rt = np.asarray(Image.open(CARD_RT).convert('RGB'))
    O = fixlib.decode1(orig)
    check('card blob length/header equal to shipped', len(card_blob) == len(orig) and card_blob[:20] == orig[:20])
    check('card decode1 == RT_G1c.png (exact)', rgb_eq(d1, rt), 'max diff %d' % np.abs(d1[..., :3].astype(int) - rt.astype(int)).max())
    check('card decoder 1 vs 2 identical', rgb_eq(d1, d2))
    check('card left half decodes identical to 3.4.0 left half', bool((d1[:, :256] == O[:, :256]).all()))
    check('card left-half payload blocks byte-identical to 3.4.0 (touch only right half)',
          all(card_blob[20 + 8 * ((ty * 64 + tx) * 4 + k):20 + 8 * ((ty * 64 + tx) * 4 + k) + 8] ==
              orig[20 + 8 * ((ty * 64 + tx) * 4 + k):20 + 8 * ((ty * 64 + tx) * 4 + k) + 8]
              for ty in range(64) for tx in range(32) for k in range(4)))
    check('card: right half differs from 3.4.0', card_blob != orig)

    # ---- swap 2: medical cover _1 (two states)
    med = open(MED_TEX, 'rb').read()
    check('medical tex sha256 is the approved G2d', hashlib.sha256(med).hexdigest() == '27bb9de260bcf023d1a36c9117d53ed9970197d6d4e4101274487739a9379a9e')
    arc_10_raw, arc_00_raw = shipped(ARC_M10), shipped(ARC_M00)
    arc_10, arc_00 = parse_arc(arc_10_raw), parse_arc(arc_00_raw)
    check('medical arcs null round trip', build_arc_bytes(arc_10) == arc_10_raw and build_arc_bytes(arc_00) == arc_00_raw,
          '%d / %d members' % (len(arc_10['entries']), len(arc_00['entries'])))
    s10, s00 = arc_member(arc_10, M_M10).data, arc_member(arc_00, M_M00).data
    check('3.4.0 03_10_1 and 03_00_1 byte identical to each other', s10 == s00, 'sha %s' % hashlib.sha256(s10).hexdigest()[:16])
    j10 = open(JPRAW + r'\item0_03_10_1_BM_NOMIP.tex', 'rb').read()
    j00 = open(JPRAW + r'\item0_03_00_1_BM_NOMIP.tex', 'rb').read()
    out('JP 03_10_1 sha %s ; JP 03_00_1 sha %s ; JP 03_10_1 == 03_00_1: %s ; 3.4.0 _1 == JP _1: %s'
        % (hashlib.sha256(j10).hexdigest()[:16], hashlib.sha256(j00).hexdigest()[:16], j10 == j00, s10 == j10))
    check('JP 03_10_1 and 03_00_1 identical to each other', j10 == j00)
    check('shipped _1 members equal pics\\raw\\ours', s10 == open((os.environ['TGAA_WORK'] + r'\pics\raw\ours\item0_03_10_1_BM_NOMIP.tex'), 'rb').read())
    check('medical tex 131092 B, header equal to shipped _1 (20 B), ETC1 512',
          len(med) == 131092 and med[:20] == s10[:20] and med[13] == 11 and fixlib.dec.dims(med) == (512, 512))
    m1, m2 = fixlib.decode1(med), fixlib.decode2(med)
    mrt = np.asarray(Image.open(MED_RT).convert('RGB'))
    check('medical decode1 == RT_G2d.png (exact)', rgb_eq(m1, mrt), 'max diff %d' % np.abs(m1[..., :3].astype(int) - mrt.astype(int)).max())
    check('medical decoder 1 vs 2 identical', rgb_eq(m1, m2))
    check('medical differs from shipped _1', med != s10)

    # ---- swap 3: icons (RGB8 128x128)
    icon_blobs = {}
    for rel, png in ((ICON_CARD, CARD_ICON), (ICON_MED, MED_ICON)):
        o = shipped(rel)
        check('icon %s shipped: fmt 17, 128x128, 49172 B' % rel.rsplit('/', 1)[1],
              len(o) == 49172 and o[13] == 17 and fixlib.dec.dims(o) == (128, 128))
        pix = np.asarray(Image.open(png).convert('RGB'))
        assert pix.shape == (128, 128, 3)
        b = fixlib.encode(o, np.concatenate([pix, np.full((128, 128, 1), 255, np.uint8)], 2))
        check('icon %s header equal, length equal' % rel.rsplit('/', 1)[1], b[:20] == o[:20] and len(b) == len(o))
        check('icon %s decode1 == PNG and decode2 == PNG (exact)' % rel.rsplit('/', 1)[1],
              rgb_eq(fixlib.decode1(b), pix) and rgb_eq(fixlib.decode2(b), pix))
        check('icon differs from shipped', b != o)
        icon_blobs[rel] = b

    # ---- swap 4 (rev2): font03 atlas, second bar row for H, E, F (A4 256x256)
    arc_f_raw = shipped(ARC_FONT)
    arc_f = parse_arc(arc_f_raw)
    check('font arc null round trip', build_arc_bytes(arc_f) == arc_f_raw, '%d members' % len(arc_f['entries']))
    ef = arc_member(arc_f, M_FONT)
    ftex = ef.data
    check('font03 atlas is 32788 B, sha e4f6e708..., 256x256', len(ftex) == 32788 and hashlib.sha256(ftex).hexdigest().startswith(FONT_SHA_OLD)
          and a4dims(ftex) == (256, 256), hashlib.sha256(ftex).hexdigest())
    old_atlas = np.asarray(decode_a4(ftex, 256, 256)).copy()
    gfd_ent = arc_member(arc_f, 'UI/0_system/00_font/font03_jpn.gfd')
    fl_gfd = gfd_parse(gfd_ent.data)
    for ch, (cx, cy, cw) in BAR_CELLS.items():
        gl = [e_ for e_ in (fl_gfd['glyphs'][ord(ch)],)][0]
        check('font03 %s GFD cell origin/width == (%d,%d,%d)' % (ch, cx, cy, cw), (gl['x'], gl['y'], gl['w']) == (cx, cy, cw), str((gl['x'], gl['y'], gl['w'])))
    # byte-level A4 round trip of the untouched decode must reproduce the shipped bytes (proves the codec before editing)
    check('A4 codec round trip reproduces shipped bytes', encode_a4_raw(old_atlas // 17, 256, 256, ftex[:20]) == ftex)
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
    out('   font03 changed pixels (glyph, x, y, old, new):', changes)
    check('font03 rule yields exactly the expected 10-pixel list', changes == EXPECTED)
    font_blob = encode_a4_raw(new_atlas // 17, 256, 256, ftex[:20])
    back = np.asarray(decode_a4(font_blob, 256, 256))
    ys_, xs_ = np.nonzero(back != old_atlas)
    check('font03 decode old vs new differs in exactly the listed pixels with the listed values, everything else equal',
          sorted(zip(xs_.tolist(), ys_.tolist(), back[ys_, xs_].tolist())) == sorted((x_, y_, n_) for _, x_, y_, o_, n_ in EXPECTED) and bool((old_atlas[ys_, xs_] == 0).all()),
          str(sorted(zip(ys_.tolist(), xs_.tolist()))))
    check('font03 blob same length and 20 B header as shipped', len(font_blob) == len(ftex) == 32788 and font_blob[:20] == ftex[:20])
    out('   font03 differing bytes vs shipped: %d' % sum(1 for a_, b_ in zip(ftex, font_blob) if a_ != b_))

    # ---- rebuild the arcs, check every other member identical
    fix = {}
    for arc_raw, arc, mname, new in ((arc_c_raw, arc_c, M_CARD, card_blob), (arc_10_raw, arc_10, M_M10, med),
                                     (arc_00_raw, arc_00, M_M00, med), (arc_f_raw, arc_f, M_FONT, font_blob)):
        ent = arc_member(arc, mname)
        nb = build_arc_bytes(arc, {ent.name: new})
        chk = parse_arc(nb)
        check('arc %s: same member count/order' % mname.split('/')[-1],
              [x.name for x in chk['entries']] == [x.name for x in arc['entries']])
        same = 0
        for a, b in zip(arc['entries'], chk['entries']):
            assert a.name == b.name and a.raw_name == b.raw_name and a.extension_hash == b.extension_hash and a.compressed == b.compressed
            if a.name == ent.name:
                assert b.data == new and len(b.data) == len(a.data) == b.decompressed_size == a.decompressed_size
            else:
                assert a.data == b.data and a.stored_data == b.stored_data, a.name
                same += 1
        check('arc %s: swapped member replaced, %d other members byte-identical, decompressed size unchanged' %
              (mname.split('/')[-1], same), same == len(arc['entries']) - 1)
        out('   arc size %d -> %d' % (len(arc_raw), len(nb)))
        fix[mname] = nb
    stage = {ARC_CARD: fix[M_CARD], ARC_M10: fix[M_M10], ARC_M00: fix[M_M00], ICON_CARD: icon_blobs[ICON_CARD],
             ICON_MED: icon_blobs[ICON_MED], ARC_FONT: fix[M_FONT]}
    for rel, data in stage.items():
        t = os.path.join(WORK, rel.replace('/', os.sep))
        check('would not be a NEW file: ' + rel, os.path.isfile(t))
        open(t, 'wb').write(data)
    out('staged 6 replacement files into the working tree')

    # ---- stamp + build
    stamped0 = stamp_ncch(shell_c.contents[0])
    shell_c.write(STAMPED, replace={0: stamped0}, version=NEW_V)
    stamped_c = Cia(STAMPED)
    diff = RC.diff_ranges(shell_c.contents[0], stamped_c.contents[0])
    out('stamp step: content0 byte ranges changed', [(hex(a), hex(b)) for a, b in diff])
    exo, files = exefs_files(bytearray(stamped_c.contents[0]))
    idx, cs, cl = [(i, st, sz) for i, n, st, sz in files if n == b'.code'][0]
    allowed = [(cs + CODE_OFF, cs + CODE_OFF + 16), (0x1C0, 0x1E0), (exo + 0x200 - (idx + 1) * 0x20, exo + 0x200 - idx * 0x20)]
    bad = [r for r in diff if not any(r[0] >= lo and r[1] <= hi for lo, hi in allowed)]
    check('stamp step changes only the stamp field and its hashes', not bad, str(bad))
    check('stamp step keeps content 1 identical', stamped_c.contents[1] == shell_c.contents[1] and stamped_c.count == 2)

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        STAMPED, OUT, '3.4.1', '0=%s' % WORK], capture_output=True, text=True)
    out(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed')

    out_c = Cia(OUT)
    check('built version 3.4.1', out_c.version() == NEW_V, str(out_c.version()))
    check('built has 2 contents, indices [0,1], ids equal shell', out_c.count == 2 and out_c.indices == shell_c.indices and out_c.cids == shell_c.cids,
          '%s %s' % (out_c.indices, out_c.cids))
    check('built content 1 == 3.4.0 content 1 (bytes)', out_c.contents[1] == shell_c.contents[1])
    check('built content 1 sha256 == %s' % manual_sha[:16], hashlib.sha256(out_c.contents[1]).hexdigest() == manual_sha)
    a, b = stamped_c.contents[0], out_c.contents[0]
    romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
    outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
    hf = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    bad2 = [r for r in outside if not any(r[0] >= lo and r[1] <= hi for lo, hi in hf)]
    check('romfs splice changed nothing outside the romfs but signature/romfs-size/romfs hash', not bad2, str(outside))
    check('exheader identical shell -> built', shell_c.contents[0][0x200:0x600] == b[0x200:0x600])
    check('title id / count / indexes match shell',
          (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c)) == (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c)),
          hex(RC.title_id(out_c)))

    RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    d1_, ma, mb, na, nb_ = RC.tree_diff(WORK, tree0)
    check('built romfs == staged working tree', not d1_ and not ma and not mb, '%d vs %d files' % (na, nb_))
    d2_, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    check('built romfs vs shipped 3.4.0: exactly the 6 replaced files differ', sorted(d2_) == sorted(stage) and not ma2 and not mb2,
          '%s extra=%s missing=%s' % (sorted(d2_), ma2, mb2))
    check('/.done absent from built romfs', not os.path.exists(os.path.join(tree0, '.done')))
    out('OK', OUT, 'version', out_c.version(), 'sha256', RC.sha256_file(OUT), os.path.getsize(OUT), 'bytes')
    open(os.path.join(W, 'build_v19p2_out.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')


if __name__ == '__main__':
    main()
