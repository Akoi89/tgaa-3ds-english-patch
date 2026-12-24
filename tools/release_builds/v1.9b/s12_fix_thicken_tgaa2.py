"""TGAA2 twin of s11_fix_thicken.py's option C. The TGAA2 base font00 atlas is a
DIFFERENT texture from TGAA1's (sha 9fe671f5 vs 75c7b86d) -- same 94 Latin
bitmaps byte for byte (verified separately), but at different cell y (t/e sit
at y=1 here, not y=0; x is unchanged). Reuses s11's thicken_cell/encode_a4
logic unmodified, just re-pointed at the TGAA2 arc and its own GFD-reported
cell coordinates (never TGAA1's). Edits ONLY font00_jpn_00_AM_NOMIP.tex; the
GFD is untouched. Also runs the identical edit on the DLC's loose copy of the
same texture (content2/font/font00_jpn_00_AM_NOMIP.tex, same hash as the
base's, confirmed before use).
"""
import os
import sys
import hashlib
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
from fontlib import *
from a4 import decode_a4, dims
from dgs2tool.arc import parse_arc, build_arc_bytes
from s11_fix_thicken import encode_a4, thicken_cell

OUT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\fix_tgaa2')
os.makedirs(OUT, exist_ok=True)
TEX = 'UI/0_system/00_font/font00_jpn_00_AM_NOMIP.tex'
GFD = 'UI/0_system/00_font/font00_jpn.gfd'


def build_from_arc(src_arc_path, option, glyph_filter, out_subdir):
    arc = parse_arc(open(src_arc_path, 'rb').read())
    ent = {e.name: e for e in arc['entries']}
    tex = ent[TEX].data
    w, h = dims(tex)
    atlas = np.asarray(decode_a4(tex, w, h)).copy()
    gfd = gfd_parse(ent[GFD].data)
    changed = []
    for cp, g in sorted(gfd['glyphs'].items()):
        if not (0x21 <= cp < 0x7F) or g['page'] != 0 or not glyph_filter(cp):
            continue
        y0, x0 = g['y'], g['x']
        c = atlas[y0:y0 + g['h'], x0:x0 + g['w']]
        n, runs = thicken_cell(c)
        if runs:
            atlas[y0:y0 + g['h'], x0:x0 + g['w']] = n
            changed.append((chr(cp), runs, g))
    new_tex = encode_a4(Image.fromarray(atlas, 'L'), w, h, tex[:20])
    back = np.asarray(decode_a4(new_tex, w, h))
    assert np.array_equal(back, atlas), 'A4 round trip failed'
    assert len(new_tex) == len(tex)
    orig = np.asarray(decode_a4(tex, w, h))
    diff = (back != orig)
    mask = np.zeros_like(diff)
    for ch, _, g in changed:
        mask[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']] = True
    assert not (diff & ~mask).any(), 'pixels changed outside edited cells'
    new_arc = build_arc_bytes(arc, {TEX: new_tex})
    chk = parse_arc(new_arc)
    ce = {e.name: e for e in chk['entries']}
    assert len(ce) == len(ent)
    others_same = sum(1 for n in ent if n != TEX and ce[n].data == ent[n].data)
    assert ce[TEX].data == new_tex
    gfd_hash = hashlib.sha256(ce[GFD].data).hexdigest()[:16]
    d = os.path.join(OUT, out_subdir)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'font00_jpn_00_AM_NOMIP.tex'), 'wb').write(new_tex)
    open(os.path.join(d, 'UI_cmn_jpn.arc'), 'wb').write(new_arc)
    print('%s: %d glyphs edited (%d runs), %d px changed; arc %d bytes, %d/%d other members identical, GFD %s; %s'
          % (option, len(changed), sum(r for _, r, _ in changed), int(diff.sum()), len(new_arc), others_same,
             len(ent) - 1, gfd_hash, ''.join(ch for ch, _, _ in changed)))
    for ch, _, g in changed:
        print('   %s cell x=%d y=%d w=%d h=%d' % (ch, g['x'], g['y'], g['w'], g['h']))
    return new_tex, new_arc


def build_tex_only(src_tex_path, gfd_lookup, glyph_filter, out_path):
    """For the DLC's loose .tex (no arc, no GFD alongside it) -- reuses the
    base game's GFD (gfd_lookup, already parsed) since the DLC copy shares the
    same hash and therefore the same layout as the base texture."""
    tex = open(src_tex_path, 'rb').read()
    w, h = dims(tex)
    atlas = np.asarray(decode_a4(tex, w, h)).copy()
    changed = []
    for cp, g in sorted(gfd_lookup['glyphs'].items()):
        if not (0x21 <= cp < 0x7F) or g['page'] != 0 or not glyph_filter(cp):
            continue
        y0, x0 = g['y'], g['x']
        c = atlas[y0:y0 + g['h'], x0:x0 + g['w']]
        n, runs = thicken_cell(c)
        if runs:
            atlas[y0:y0 + g['h'], x0:x0 + g['w']] = n
            changed.append((chr(cp), runs, g))
    new_tex = encode_a4(Image.fromarray(atlas, 'L'), w, h, tex[:20])
    back = np.asarray(decode_a4(new_tex, w, h))
    assert np.array_equal(back, atlas)
    assert len(new_tex) == len(tex)
    orig = np.asarray(decode_a4(tex, w, h))
    diff = (back != orig)
    mask = np.zeros_like(diff)
    for ch, _, g in changed:
        mask[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']] = True
    assert not (diff & ~mask).any()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    open(out_path, 'wb').write(new_tex)
    print('DLC tex: %d glyphs edited, %d px changed -> %s' % (len(changed), int(diff.sum()), out_path))
    return new_tex


if __name__ == '__main__':
    SRC_ARC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.17-chant\content0\archive\UI_cmn_jpn.arc')
    build_from_arc(SRC_ARC, 'C_t_e_only_tgaa2', lambda cp: chr(cp) in 'te', 'C_t_e_only')
