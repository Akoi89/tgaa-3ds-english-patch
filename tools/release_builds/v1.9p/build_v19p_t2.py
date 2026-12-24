# -*- coding: utf-8 -*-
"""v1.9p STAGING, TGAA2: TGAA2-base-1.0.31 = shipped TGAA2-base-1.0.30.cia + font03 H/E/F second bar row + title restamp.

Same fix as build_v19p2.py (TGAA1 3.4.1), applied to TGAA2's own font03 (512x512 A4, declared size 13, 921 glyphs):
the caption widget shrinks long text and point sampling drops one-pixel-row strokes, so capital H lost its crossbar.

Shell: Final/_CURRENT/TGAA2-base-1.0.30.cia (2 contents: 0 = game update NoCrypto CXI, 1 = English eManual CFA, kept untouched).
Content 0 changes, exactly two files:
  archive/UI_cmn_jpn.arc      member UI/0_system/00_font/font03_jpn_00_AM_NOMIP.tex  (10 pixels; GFD untouched)
  UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex   restamped 'ENG 1.0.30' -> 'ENG 1.0.31' (stamp_title_versions.stamp_tex,
                                                        the method of build_v19o.py for TGAA2)
TMD version (3,1,14) -> (3,1,15) = displayed 1.0.31. The TMD title-version micro field is 4 bits, so 15 is the MAXIMUM.

RULE (same as TGAA1): for H, E, F, for every x in the glyph's GFD cell where atlas row (cell y + 8) is 0 and row (cell y + 7, the bar)
is non-zero: bar level 15 -> level 9 (153); fainter edge level v -> max(1, round(v*0.6)). Non-zero pixels are never changed.

The candidate is written to CAND (scratch); copy it over the staged CIA only after verify_v19p_t2.py passes.
    python -X utf8 -B build_v19p_t2.py
"""
import hashlib, os, shutil, struct, subprocess, sys
import numpy as np

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402
from dgs2tool.arc import parse_arc, build_arc_bytes, _extension   # noqa: E402
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
from a4 import decode_a4, dims as a4dims, morton   # noqa: E402
from fontlib import gfd_parse   # noqa: E402
import stamp_title_versions as stv   # noqa: E402

W = os.path.join(R, 'Final', '_new', 'v1.9p_work')
SCR = (os.environ['TGAA_WORK'] + r'\hfix2\b')
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.30.cia')
SHELL_SHA = 'c0168d00b333c443e61443d823a9371a13f516eb24d4811779f90e582cb3bde6'
HASHES_O = os.path.join(R, 'Final', '_new', 'v1.9o', 'HASHES_v1.9o.txt')
OUT = (os.environ['TGAA_WORK'] + r'\hfix2\TGAA2-base-1.0.31_candidate.cia')   # CAND
FRESH = os.path.join(SCR, 'fresh')
WORK = os.path.join(SCR, 'tree')
VERIFY = os.path.join(SCR, 'verify')
OLD_V, NEW_V = (3, 1, 14), (3, 1, 15)
MANUAL_SHA = 'bba3f77d5ab5c30d93a6e9c34827f03f0dbe4d014e57fd235ce0257f3919551d'
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'
ARC_FONT = 'archive/UI_cmn_jpn.arc'
M_FONT = 'UI/0_system/00_font/font03_jpn_00_AM_NOMIP.tex'
M_GFD = 'UI/0_system/00_font/font03_jpn.gfd'
FONT_SHA_OLD = 'bd38e89309ea27cec9811fc443ae35d8c9ee18ab65668f7d0215613fd55d38dc'
ATLAS = 512
# GFD cells of TGAA2 font03 (x, y, w, h): asserted against the GFD below
BAR_CELLS = {'H': (372, 1, 11), 'E': (340, 1, 8), 'F': (350, 1, 8)}
# the exact list the rule must produce (glyph, x, y, old, new). Cell row 7 = atlas y 8 (bar), cell row 8 = atlas y 9 (new second row).
EXPECTED = [('H', 375, 9, 0, 153), ('H', 376, 9, 0, 153), ('H', 377, 9, 0, 153), ('H', 378, 9, 0, 153),
            ('E', 344, 9, 0, 153), ('E', 345, 9, 0, 153), ('E', 346, 9, 0, 34),
            ('F', 353, 9, 0, 153), ('F', 354, 9, 0, 153), ('F', 355, 9, 0, 153)]
# the bar rows seen in the TGAA2 atlas (hex digit = level), asserted before the rule is applied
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


def arc_member(arc, want):
    hits = [e for e in arc['entries'] if e.name == want or e.name + _extension(e.extension_hash) == want]
    assert len(hits) == 1, (want, [e.name for e in arc['entries']])
    return hits[0]


def encode_a4_raw(a, w, h, hdr):
    """8x8 tiles, Morton inside, low nibble = even pixel, on an array of levels 0..15 (same as build_v19p2.py)"""
    ys, xs = np.mgrid[0:h, 0:w]
    idx = ((ys // 8) * (w // 8) + (xs // 8)) * 64 + morton(xs & 7, ys & 7)
    nib = np.zeros(w * h, np.uint8)
    nib[idx.ravel()] = a.ravel().astype(np.uint8)
    return hdr + (nib[0::2] | (nib[1::2] << 4)).astype(np.uint8).tobytes()


def main():
    os.makedirs(SCR, exist_ok=True)
    got = RC.sha256_file(SHELL)
    out('shell sha256 (full):', got)
    out('HASHES_v1.9o.txt line:', [l.strip() for l in open(HASHES_O, encoding='utf-8') if 'TGAA2-base-1.0.30' in l])
    check('shell sha256 == shipped 1.0.30 (and == HASHES_v1.9o.txt)', got == SHELL_SHA and SHELL_SHA in open(HASHES_O, encoding='utf-8').read())
    shell_c = Cia(SHELL)
    check('shell version 3.1.14, 2 contents, indices [0,1], ids [0,1]', shell_c.version() == OLD_V and shell_c.count == 2 and
          shell_c.indices == [0, 1] and shell_c.cids == [0, 1], '%s %d' % (shell_c.version(), shell_c.count))
    check('shell title id 0004000e001ae200', RC.title_id(shell_c) == 0x0004000e001ae200, hex(RC.title_id(shell_c)))
    check('shell content 1 (manual CFA) sha256 bba3f77d...', hashlib.sha256(shell_c.contents[1]).hexdigest() == MANUAL_SHA)
    tk_access = shell_c.raw[shell_c.tik + 0x2D0]
    check('shell ticket access bitmap byte 0x03', tk_access == 0x03, hex(tk_access))

    c0, rep = RC.extract_cia(SHELL, FRESH)
    out('extract shell:', [(i, n) for i, n, _ in rep])
    fresh0 = os.path.join(FRESH, 'content0')
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)
    check('shipped tree has no /.done', not os.path.exists(os.path.join(WORK, '.done')))

    def shipped(rel):
        return open(os.path.join(fresh0, rel.replace('/', os.sep)), 'rb').read()

    # ---- every font03 file name in the tree (all arcs walked)
    fonts03 = []
    for dp, dn, fn in os.walk(fresh0):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, fresh0).replace('\\', '/')
            if 'font03' in f.lower():
                fonts03.append(rel)
            if f.lower().endswith('.arc'):
                for e in parse_arc(open(p, 'rb').read())['entries']:
                    if 'font03' in e.name.lower():
                        fonts03.append(rel + ' :: ' + e.name + _extension(e.extension_hash))
    out('every font03 file/member in the TGAA2 base tree:', fonts03)
    check('exactly one font03 atlas + one font03 gfd, both in archive/UI_cmn_jpn.arc', len(fonts03) == 2 and all(x.startswith(ARC_FONT) for x in fonts03))

    # ---- title restamp proof
    shipped_title = shipped(TITLE_REL)
    again, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.30')
    check('restamp round trip: stamp_tex(SHIPPED title atlas, "ENG 1.0.30") == shipped atlas', again == shipped_title, '%d bytes' % len(shipped_title))
    new_title, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.31')
    check('new title atlas same length, differs from shipped', new_title != shipped_title and len(new_title) == len(shipped_title))
    back, _ = stv.stamp_tex(new_title, 'ENG 1.0.30')
    check('restamp reversible (new -> 1.0.30 == shipped)', back == shipped_title)

    # ---- font03 atlas
    arc_f_raw = shipped(ARC_FONT)
    arc_f = parse_arc(arc_f_raw)
    check('font arc null round trip', build_arc_bytes(arc_f) == arc_f_raw, '%d members' % len(arc_f['entries']))
    ef = arc_member(arc_f, M_FONT)
    ftex = ef.data
    check('font03 atlas is 131092 B, sha bd38e893..., 512x512', len(ftex) == 131092 and hashlib.sha256(ftex).hexdigest() == FONT_SHA_OLD
          and a4dims(ftex) == (ATLAS, ATLAS), hashlib.sha256(ftex).hexdigest())
    old_atlas = np.asarray(decode_a4(ftex, ATLAS, ATLAS)).copy()
    gfd_ent = arc_member(arc_f, M_GFD)
    gf = gfd_parse(gfd_ent.data)
    check('font03 GFD: declared size 13, 921 glyphs', gf['declared'] == 13.0 and gf['n'] == 921, '%s %s' % (gf['declared'], gf['n']))
    for ch, (cx, cy, cw) in BAR_CELLS.items():
        gl = gf['glyphs'][ord(ch)]
        check('font03 %s GFD cell == (%d,%d,w%d,h15, page 0)' % (ch, cx, cy, cw), (gl['x'], gl['y'], gl['w'], gl['h'], gl['page']) == (cx, cy, cw, 15, 0),
              str((gl['x'], gl['y'], gl['w'], gl['h'], gl['page'])))

    def cell_hex(atlas, ch):
        gl = gf['glyphs'][ord(ch)]
        return ['%2d (y=%3d) ' % (r, gl['y'] + r) + ''.join('%x' % (atlas[gl['y'] + r, x] // 17) if atlas[gl['y'] + r, x] else '.'
                                                           for x in range(gl['x'], gl['x'] + gl['w'])) for r in range(gl['h'])]

    for ch, (cx, cy, cw) in BAR_CELLS.items():
        bar = ''.join('%x' % (old_atlas[cy + 7, x] // 17) if old_atlas[cy + 7, x] else '.' for x in range(cx, cx + cw))
        check('font03 %s one-row bar at cell row 7: %r (levels), row 8 below the bar is stems only' % (ch, bar), bar == BAR_ROW[ch])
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
    out('   font03 changed pixels (glyph, x, y, old, new):', changes)
    check('font03 rule yields exactly the expected 10-pixel list', changes == EXPECTED)
    # no other glyph's GFD cell may contain a changed pixel
    owners = {}
    for cp, g in gf['glyphs'].items():
        if g['page'] != 0:
            continue
        for _, x, y, _, _ in EXPECTED:
            if g['x'] <= x < g['x'] + g['w'] and g['y'] <= y < g['y'] + g['h']:
                owners.setdefault((x, y), []).append(chr(cp) if cp < 0x10000 else hex(cp))
    out('   GFD cells containing each changed pixel:', owners)
    check('every changed pixel lies in the cell of H/E/F only (no other glyph cell contains it)',
          all(len(set(v)) == 1 for v in owners.values()) and len(owners) == 10, str({k: v for k, v in owners.items() if len(set(v)) != 1}))
    out('   BEFORE (hex digit = level, . = 0):')
    for ch in 'HEF':
        out('   ' + ch + ' old'); [out('     ' + l) for l in cell_hex(old_atlas, ch)[2:13]]
    font_blob = encode_a4_raw(new_atlas // 17, ATLAS, ATLAS, ftex[:20])
    back_a = np.asarray(decode_a4(font_blob, ATLAS, ATLAS))
    out('   AFTER:')
    for ch in 'HEF':
        out('   ' + ch + ' new'); [out('     ' + l) for l in cell_hex(back_a, ch)[2:13]]
    ys_, xs_ = np.nonzero(back_a != old_atlas)
    check('font03 decode old vs new differs in exactly the listed pixels with the listed values, everything else equal',
          sorted(zip(xs_.tolist(), ys_.tolist(), back_a[ys_, xs_].tolist())) == sorted((x_, y_, n_) for _, x_, y_, o_, n_ in EXPECTED) and bool((old_atlas[ys_, xs_] == 0).all()))
    check('font03 blob same length and 20 B header as shipped', len(font_blob) == len(ftex) == 131092 and font_blob[:20] == ftex[:20])
    out('   font03 differing bytes vs shipped: %d' % sum(1 for a_, b_ in zip(ftex, font_blob) if a_ != b_))

    nb = build_arc_bytes(arc_f, {ef.name: font_blob})
    chk = parse_arc(nb)
    check('arc: same member count/order', [x.name for x in chk['entries']] == [x.name for x in arc_f['entries']])
    same = 0
    for a, b in zip(arc_f['entries'], chk['entries']):
        assert a.name == b.name and a.raw_name == b.raw_name and a.extension_hash == b.extension_hash and a.compressed == b.compressed
        if a.name == ef.name:
            assert b.data == font_blob and len(b.data) == len(a.data) == b.decompressed_size == a.decompressed_size
        else:
            assert a.data == b.data and a.stored_data == b.stored_data, a.name
            same += 1
    check('arc: font03 atlas replaced, %d other members byte-identical, decompressed size unchanged' % same, same == len(arc_f['entries']) - 1)
    out('   arc size %d -> %d' % (len(arc_f_raw), len(nb)))

    stage = {ARC_FONT: nb, TITLE_REL: new_title}
    for rel, data in stage.items():
        t = os.path.join(WORK, rel.replace('/', os.sep))
        check('would not be a NEW file: ' + rel, os.path.isfile(t))
        open(t, 'wb').write(data)
    out('staged 2 replacement files into the working tree')

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.15', '0=%s' % WORK], capture_output=True, text=True)
    out(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed')

    out_c = Cia(OUT)                                     # re-parse verifies every content hash
    check('built version 3.1.15', out_c.version() == NEW_V, str(out_c.version()))
    check('built has 2 contents, indices [0,1], ids equal shell', out_c.count == 2 and out_c.indices == shell_c.indices and out_c.cids == shell_c.cids,
          '%s %s' % (out_c.indices, out_c.cids))
    check('built content 1 == shell content 1 (bytes)', out_c.contents[1] == shell_c.contents[1])
    check('built content 1 sha256 == bba3f77d...', hashlib.sha256(out_c.contents[1]).hexdigest() == MANUAL_SHA)
    check('built ticket access bitmap byte 0x03', out_c.raw[out_c.tik + 0x2D0] == 0x03)
    check('title id unchanged 0004000e001ae200', RC.title_id(out_c) == 0x0004000e001ae200 == RC.title_id(shell_c))
    a, b = shell_c.contents[0], out_c.contents[0]
    romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * 0x200
    outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
    hf = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    bad2 = [r_ for r_ in outside if not any(r_[0] >= lo and r_[1] <= hi for lo, hi in hf)]
    check('romfs splice changed nothing outside the romfs but size fields/romfs hash', not bad2, str([(hex(x), hex(y)) for x, y in outside]))

    RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    d1_, ma, mb, na, nb_ = RC.tree_diff(WORK, tree0)
    check('built romfs == staged working tree', not d1_ and not ma and not mb, '%d vs %d files' % (na, nb_))
    d2_, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    check('built romfs vs shipped 1.0.30: exactly the 2 replaced files differ', sorted(d2_) == sorted(stage) and not ma2 and not mb2,
          '%s extra=%s missing=%s' % (sorted(d2_), ma2, mb2))
    check('/.done absent from built romfs', not os.path.exists(os.path.join(tree0, '.done')))
    out('OK', OUT, 'version', out_c.version(), 'sha256', RC.sha256_file(OUT), os.path.getsize(OUT), 'bytes')
    open(os.path.join(SCR, 'build_v19p_t2_out.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')


if __name__ == '__main__':
    main()
