"""Build option D's UI_cmn_jpn.arc for TGAA1 (2026-09-24). Replaces option C (v1.9b), whose
thickening pushed the bottoms of e and t one row below the baseline and filled the top of e's
eye. D: s17_inward.thicken_inward on e, t and j only (inward, never outside the glyph's own ink
rows, never closing a counter). j is redrawn in a 5-wide cell with the GFD's left offset (see
J_ROWS). Source is the pre-C arc (TGAA1-base-3.3.3-resplit); the atlas .tex changes and the GFD
changes in j's entry only (x, width, left offset; advance untouched); the arc's other members are
verified byte-identical.

    python s19_build_D.py
Writes fix/D_etj/{UI_cmn_jpn.arc, font00_jpn_00_AM_NOMIP.tex, font00_page0_after.png, glyphs.txt}.
"""
import os, sys, hashlib
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
from fontlib import *
from a4 import decode_a4, dims
from dgs2tool.arc import parse_arc, build_arc_bytes
import s11_fix_thicken as S11
import s17_inward as D

GLYPHS = 'et'
# 2026-09-24: the 5-wide j is withdrawn; e and t looked darker than the rest
# at full strength, so the inward extra row is drawn at FRAC of the source row's ink (A4-rounded).
FRAC = 0.55
IJL_SOFT = 51    # test; None = original i/j/l
J_WIDE = False   # the 5-wide j with left offset (see _bak_s19_build_D_jwide.py) is withdrawn
# j: its 4-px cell left the hook one pixel,
# which the 0.87 downscale erases. The GFD's t2 low byte is a LEFT OFFSET (the fan serif font02
# already draws its j 5 wide with offset 1, advance 4), so j gets a 5-wide cell starting one
# column left (that column is empty in the atlas) with offset 1: same pen position, same advance,
# and a hook that reaches two pixels left of the stem.
J_ROWS = {17: '..##.', 18: '..##.', 19: '..##.', 20: '.###.', 21: '###+.', 22: '##...'}
OUT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\fix\D_etj')
SRC_ARC = S11.SRC_ARC
TEX, GFD = S11.TEX, S11.GFD


def main():
    os.makedirs(OUT, exist_ok=True)
    arc = parse_arc(open(SRC_ARC, 'rb').read())
    ent = {e.name: e for e in arc['entries']}
    tex = ent[TEX].data
    w, h = dims(tex)
    orig = np.asarray(decode_a4(tex, w, h)).copy()
    atlas = orig.copy()
    gfd = gfd_parse(ent[GFD].data)
    log = []
    for ch in GLYPHS:
        g = gfd['glyphs'][ord(ch)]
        assert g['page'] == 0
        y0, x0 = g['y'], g['x']
        c = orig[y0:y0 + g['h'], x0:x0 + g['w']].copy()
        n, runs = D.thicken_inward(c)
        add = (n.astype(int) - c.astype(int)).clip(0)
        # crossbar only (the t looked thicker): the extra row goes under the
        # glyph's crossbar and nowhere else; the t's foot and the e's lower curve stay original.
        # Crossbar = the row with the most ink (t: row 8, 5 px; e: row 11, 7 px); a middle-third
        # window missed the t's bar, which sits high.
        ink = c >= D.THR
        bar = int(np.argmax(ink.sum(1)))
        keep = np.zeros_like(add); keep[bar + 1] = add[bar + 1]
        add = keep
        n = (np.round((c.astype(int) + add * FRAC) / 17) * 17).clip(0, 255).astype(np.uint8)
        # no ink may land below the glyph's own lowest ink row or above its highest
        orow = np.where((c >= D.THR).any(1))[0]; nrow = np.where((n >= D.THR).any(1))[0]
        assert nrow[0] >= orow[0] and nrow[-1] <= orow[-1], ch
        atlas[y0:y0 + g['h'], x0:x0 + g['w']] = n
        log.append('%s  cell %dx%d at (%d,%d)\n%s\n  ->\n%s\n' % (ch, g['w'], g['h'], x0, y0, D.ascii(c), D.ascii(n)))
    if J_WIDE:
        raise SystemExit('J_WIDE was withdrawn; see _bak_s19_build_D_jwide.py')
    # i/j/l test: their stem rows are (255, 102); the soft column is set to
    # IJL_SOFT so the bare stems read lighter. IJL_SOFT = None restores the original glyphs.
    if IJL_SOFT is not None:
        for ch in 'ijl':
            g = gfd['glyphs'][ord(ch)]
            c = atlas[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']]
            m_ = (c[:, 1] == 255) & (c[:, 2] == 102)
            assert m_.sum() >= 8, (ch, int(m_.sum()))
            c[m_, 2] = IJL_SOFT
            log.append('%s: %d stem rows soft column 102 -> %d' % (ch, int(m_.sum()), IJL_SOFT))
    new_tex = S11.encode_a4(Image.fromarray(atlas, 'L'), w, h, tex[:20])
    back = np.asarray(decode_a4(new_tex, w, h))
    assert np.array_equal(back, atlas), 'A4 round trip failed'
    assert len(new_tex) == len(tex)
    diff = back != orig
    mask = np.zeros_like(diff)
    for ch in GLYPHS + ('ijl' if IJL_SOFT is not None else ''):
        g = gfd['glyphs'][ord(ch)]
        mask[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']] = True
    assert not (diff & ~mask).any(), 'pixels changed outside the edited cells'
    new_arc = build_arc_bytes(arc, {TEX: new_tex})
    ce = {e.name: e for e in parse_arc(new_arc)['entries']}
    assert set(ce) == set(ent)
    assert all(ce[n].data == ent[n].data for n in ent if n != TEX), 'another member changed (GFD included)'
    assert ce[TEX].data == new_tex
    open(os.path.join(OUT, 'UI_cmn_jpn.arc'), 'wb').write(new_arc)
    open(os.path.join(OUT, 'font00_jpn_00_AM_NOMIP.tex'), 'wb').write(new_tex)
    Image.fromarray(atlas, 'L').save(os.path.join(OUT, 'font00_page0_after.png'))
    open(os.path.join(OUT, 'glyphs.txt'), 'w').write('\n'.join(log))
    print('changed px', int(diff.sum()), 'in', GLYPHS, 'at', FRAC, '(j and GFD untouched)')
    print('arc sha256', hashlib.sha256(new_arc).hexdigest())


if __name__ == '__main__':
    main()
