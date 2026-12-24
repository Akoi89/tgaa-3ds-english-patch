"""Option D for TGAA2 (2026-09-24): the same e/t/j fix as s19_build_D.py (TGAA1), for the base
game's UI_cmn_jpn.arc AND the DLC's loose content2/font copy (same atlas, its own GFD with wider
advances).

Replaces option C (v1.9b: TGAA2 base 1.0.18, DLC 1.0.12), which pushed e/t one row below the
baseline. The atlas is rebuilt from the PRE-C atlas (TGAA2-base-1.0.17-chant), after proving the
1.0.18 atlas differs from it only inside the t and e cells.

GFD 0x00010F06 records are 20 bytes: cp, t1 (page | x<<8 | y<<20), t2 (w | h<<12), t3 (adv |
h<<12 | 0x14<<24), t4. The LOW BYTE OF t4 IS A SIGNED LEFT OFFSET: the fan fonts font02/font03
draw their j with t4 low byte 0xFF (-1), and font01 uses -1..-7. j here gets x-1, w 5, offset -1:
same pen position, same advance (3 in the base GFD, 4 in the DLC GFD), hook two pixels wide.

    python s21_build_D_tgaa2.py
Writes fix_tgaa2/D_etj/{UI_cmn_jpn.arc, dlc_font00_jpn.gfd, font00_jpn_00_AM_NOMIP.tex, glyphs.txt}.
"""
import os, sys, struct, hashlib
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
from fontlib import *
from a4 import decode_a4, dims
from dgs2tool.arc import parse_arc, build_arc_bytes
import s11_fix_thicken as S11
import s17_inward as D

PRE_C_ARC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.17-chant\content0\archive\UI_cmn_jpn.arc')
V19B_ARC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.18-tglyph\content0\archive\UI_cmn_jpn.arc')
DLC_FONT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-DLC-1.0.12-tglyph\content2\font')
OUT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\fix_tgaa2\D_etj')
TEX = 'UI/0_system/00_font/font00_jpn_00_AM_NOMIP.tex'
GFD = 'UI/0_system/00_font/font00_jpn.gfd'
IJL_SOFT = 51    # test; None = original i/j/l
FRAC = 0.55      # 2026-09-24: e/t extra row at 55% (full strength read darker); j withdrawn
J_ROWS = {17: '..##.', 18: '..##.', 19: '..##.', 20: '.###.', 21: '###+.', 22: '##...'}   # rows of the TGAA1 cell


def patch_j(gb, g, jx):
    """x -> jx, w -> 5, t4 low byte -> 0xFF (left offset -1); advance untouched."""
    e = g['off']
    cp, t1, t2, t3, t4 = struct.unpack_from('<5I', gb, e)
    assert cp == ord('j') and (t2 & 0xFFF) == 4 and (t4 & 0xFF) == 0, (hex(t2), hex(t4))
    t1n = (t1 & ~(0xFFF << 8)) | (jx << 8)
    t2n = (t2 & ~0xFFF) | 5
    t4n = (t4 & ~0xFF) | 0xFF
    struct.pack_into('<5I', gb, e, cp, t1n, t2n, t3, t4n)


def main():
    os.makedirs(OUT, exist_ok=True)
    pre = {e.name: e.data for e in parse_arc(open(PRE_C_ARC, 'rb').read())['entries']}
    v19b_arc = parse_arc(open(V19B_ARC, 'rb').read())
    v19b = {e.name: e.data for e in v19b_arc['entries']}
    w, h = dims(pre[TEX])
    orig = np.asarray(decode_a4(pre[TEX], w, h)).copy()
    c_atlas = np.asarray(decode_a4(v19b[TEX], w, h))
    gfd = gfd_parse(v19b[GFD])
    assert v19b[GFD] == pre[GFD], 'base GFD changed between 1.0.17-chant and 1.0.18'
    # the shipped 1.0.18 atlas must differ from the pre-C atlas only inside t and e
    m = np.zeros(orig.shape, bool)
    for ch in 'te':
        g = gfd['glyphs'][ord(ch)]
        m[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']] = True
    assert not ((c_atlas != orig) & ~m).any(), '1.0.18 atlas differs from pre-C outside t/e'
    # the DLC copy of the atlas must equal the shipped base one
    dlc_tex = open(os.path.join(DLC_FONT, 'font00_jpn_00_AM_NOMIP.tex'), 'rb').read()
    assert dlc_tex == v19b[TEX], 'DLC atlas is not the base atlas'
    atlas = orig.copy(); log = []
    for ch in 'et':
        g = gfd['glyphs'][ord(ch)]
        c = orig[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']].copy()
        n, _ = D.thicken_inward(c)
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
        orow = np.where((c >= D.THR).any(1))[0]; nrow = np.where((n >= D.THR).any(1))[0]
        assert nrow[0] >= orow[0] and nrow[-1] <= orow[-1], ch
        atlas[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']] = n
        log.append('%s\n%s\n  ->\n%s\n' % (ch, D.ascii(c), D.ascii(n)))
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
    if IJL_SOFT is not None:
        for ch in 'ijl':
            g = gfd['glyphs'][ord(ch)]
            m[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']] = True
    new_tex = S11.encode_a4(Image.fromarray(atlas, 'L'), w, h, pre[TEX][:20])
    back = np.asarray(decode_a4(new_tex, w, h))
    assert np.array_equal(back, atlas) and len(new_tex) == len(pre[TEX])
    assert not ((back != orig) & ~m).any(), 'pixels changed outside t/e (and i/j/l when IJL_SOFT)'
    new_arc = build_arc_bytes(v19b_arc, {TEX: new_tex})
    ce = {e.name: e.data for e in parse_arc(new_arc)['entries']}
    assert set(ce) == set(v19b) and all(ce[n] == v19b[n] for n in v19b if n != TEX)
    dgb = open(os.path.join(DLC_FONT, 'font00_jpn.gfd'), 'rb').read()      # DLC GFD unchanged now
    open(os.path.join(OUT, 'UI_cmn_jpn.arc'), 'wb').write(new_arc)
    open(os.path.join(OUT, 'font00_jpn_00_AM_NOMIP.tex'), 'wb').write(new_tex)
    open(os.path.join(OUT, 'dlc_font00_jpn.gfd'), 'wb').write(bytes(dgb))
    Image.fromarray(atlas, 'L').save(os.path.join(OUT, 'font00_page0_after.png'))
    open(os.path.join(OUT, 'glyphs.txt'), 'w').write('\n'.join(log))
    sh = lambda b: hashlib.sha256(b).hexdigest()
    print('changed px vs pre-C', int((back != orig).sum()), '; vs shipped 1.0.18', int((back != c_atlas).sum()))
    print('arc', sh(new_arc)); print('tex', sh(new_tex)); print('dlc gfd', sh(bytes(dgb)))


if __name__ == '__main__':
    main()
