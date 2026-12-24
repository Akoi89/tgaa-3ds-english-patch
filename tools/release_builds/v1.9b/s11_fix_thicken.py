"""Option B / C: thicken 1-px-tall horizontal strokes in font00's Latin glyphs so they
survive the console's ~0.71 bilinear downsample. Edits ONLY font00_jpn_00_AM_NOMIP.tex;
the GFD is untouched. Writes candidate atlases + rebuilt UI_cmn_jpn.arc per option and
verifies the round trip."""
import os, sys, hashlib
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
from fontlib import *
from a4 import decode_a4, dims, morton
from dgs2tool.arc import parse_arc, build_arc_bytes
OUT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\fix')
os.makedirs(OUT, exist_ok=True)
SRC_ARC = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.3-resplit\content0\archive\UI_cmn_jpn.arc')
TEX = 'UI/0_system/00_font/font00_jpn_00_AM_NOMIP.tex'
GFD = 'UI/0_system/00_font/font00_jpn.gfd'
THR = 0x60          # ink threshold (alpha 0..255)
MINRUN = 3          # only runs >= 3 px wide (crossbars, arms, bowls), not dots or diagonals

def encode_a4(img, w, h, hdr):
    a = np.asarray(img, np.uint8)
    ys, xs = np.mgrid[0:h, 0:w]
    idx = ((ys // 8) * (w // 8) + (xs // 8)) * 64 + morton(xs & 7, ys & 7)
    nib = np.zeros(w * h, np.uint8)
    nib[idx.ravel()] = np.minimum((a.ravel().astype(np.int32) + 8) // 17, 15)
    return hdr + (nib[0::2] | (nib[1::2] << 4)).astype(np.uint8).tobytes()

def thicken_cell(g):
    """g: uint8 HxW. For every ink pixel whose row-neighbours above and below are both
    empty and that belongs to a horizontal run >= MINRUN, copy the row into the empty
    neighbour row below (above if at the bottom). Returns new array and count of runs."""
    out = g.copy()
    h, w = g.shape
    ink = g >= THR
    runs = 0
    for r in range(h):
        # horizontal ink runs of >= MINRUN px in this row (a crossbar, arm or bowl top)
        run = []
        for c in list(range(w)) + [None]:
            if c is not None and ink[r, c] and (not run or c == run[-1] + 1):
                run.append(c); continue
            if len(run) >= MINRUN:
                # the run's "thin" pixels: no ink directly above or below (a stem crossing
                # the bar is not thin, its arms are)
                thin = [cc for cc in run if (r == 0 or not ink[r - 1, cc]) and (r == h - 1 or not ink[r + 1, cc])]
                if len(thin) >= 2:
                    tgt = r + 1 if r + 1 < h else r - 1
                    for cc in thin:
                        out[tgt, cc] = max(out[tgt, cc], g[r, cc])
                    runs += 1
            run = [c] if (c is not None and ink[r, c]) else []
    return out, runs

def build(option, glyph_filter):
    arc = parse_arc(open(SRC_ARC, 'rb').read())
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
            changed.append((chr(cp), runs))
    new_tex = encode_a4(Image.fromarray(atlas, 'L'), w, h, tex[:20])
    # round trip
    back = np.asarray(decode_a4(new_tex, w, h))
    assert np.array_equal(back, atlas), 'A4 round trip failed'
    assert len(new_tex) == len(tex)
    orig = np.asarray(decode_a4(tex, w, h))
    diff = (back != orig)
    # every differing pixel must lie inside a changed glyph cell
    mask = np.zeros_like(diff)
    for ch, _ in changed:
        g = gfd['glyphs'][ord(ch)]
        mask[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']] = True
    assert not (diff & ~mask).any(), 'pixels changed outside edited cells'
    new_arc = build_arc_bytes(arc, {TEX: new_tex})
    chk = parse_arc(new_arc)
    ce = {e.name: e for e in chk['entries']}
    assert len(ce) == len(ent)
    others_same = sum(1 for n in ent if n != TEX and ce[n].data == ent[n].data)
    assert ce[TEX].data == new_tex
    gfd_hash = hashlib.sha256(ce[GFD].data).hexdigest()[:16]
    d = os.path.join(OUT, option); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'font00_jpn_00_AM_NOMIP.tex'), 'wb').write(new_tex)
    open(os.path.join(d, 'UI_cmn_jpn.arc'), 'wb').write(new_arc)
    Image.fromarray(atlas, 'L').save(os.path.join(d, 'font00_page0_after.png'))
    print('%s: %d glyphs edited (%d runs), %d px changed; arc %d bytes, %d/%d other members identical, GFD %s; %s'
          % (option, len(changed), sum(r for _, r in changed), int(diff.sum()), len(new_arc), others_same, len(ent) - 1, gfd_hash,
             ''.join(ch for ch, _ in changed)))
    return atlas

if __name__ == '__main__':
    build('B_all_latin', lambda cp: True)
    build('C_t_e_only', lambda cp: chr(cp) in 'te')
    Image.fromarray(np.asarray(decode_a4(parse_arc(open(SRC_ARC, 'rb').read())['entries'][0].data if False else open(os.path.join((os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph\fonts'), 'T1base_resplit__font00_jpn_00_AM_NOMIP.tex'), 'rb').read(), 1024, 1024)), 'L').save(os.path.join(OUT, 'font00_page0_before.png'))
