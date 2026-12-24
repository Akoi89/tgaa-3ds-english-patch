# -*- coding: utf-8 -*-
"""Build English Dance of Deduction card fonts (font_tag_topic01 / font_tag_conc01) for TGAA1 and TGAA2 (3DS)
from Capcom's Chronicles PC fonts, and patch UI_cmn_jpn.arc per game per variant.

Re-runs from scratch. Every step asserts. Outputs under <TGAA_WORK>/model_tests/_dancefont/out/<GAME>/<VARIANT>/.
"""
import sys, os, struct, math, json, hashlib, zlib
import numpy as np
from PIL import Image
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\font_investigation'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
from dgs2tool.arc import parse_arc, build_arc_bytes
from dgs2tool.gmd import parse_gmd_bytes
import pctex_rgba
from a4 import decode_a4, dims, morton
import fontlib

ROOT = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_dancefont')
OUT = os.path.join(ROOT, 'out')
PC = (os.environ['TGAA_ROOT'] + r'\TGAAC Steam\nativeDX11x64')
GAMES = {
    'TGAA1': dict(tree=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.5-fontD\content0'), pc_msg='GO',
                  arc_sha_prefix='d8de3d68'),
    'TGAA2': dict(tree=(os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.19-fontD\content0'), pc_msg='BB',
                  arc_sha_prefix='f491c071'),
}
FONT_DIR = 'UI/0_system/00_font/together/'
# GUI facts (decoded from together_topic.gui, see FONTS.md): title box 200 px centred at screen x=114, FontSize 28,
# LetterSpace -1; message box from x=38, FontSize 18, LetterSpace 0; dotted line ends at x=386 -> 348 px usable.
TITLE_BUDGET = 200
MSG_BUDGET = 346
TITLE_FONTSIZE = 28
MSG_FONTSIZE = 18
# The gui says LetterSpace -1 (title) / 0 (message), but the rig (gc_42, s18_measure_rig.py) shows the engine
# advancing by exactly adv with no letter spacing, so widths use 0 for both.
TITLE_LETTERSPACE = 0
MSG_LETTERSPACE = 0
B_TITLE_K = 0.83          # variant B keeps the title size chosen before the spacing fix; C shrinks until it fits
ASCII = ''.join(chr(c) for c in range(0x20, 0x7F))
EXTRA_TOPIC = '\u2018\u2019'          # curly quotes present in the PC font
EXTRA_CONC = '\u2018\u2019\u201c\u201d\uff38'

# ----------------------------------------------------------------------------- PC side
def pc_gfd_parse(b):
    magic, ver = struct.unpack_from('<4sI', b, 0)
    assert magic == b'GFD\0' and ver == 0x00011107, hex(ver)
    hdr = struct.unpack_from('<4sI8I5f', b, 0)
    name_len = struct.unpack_from('<I', b, 60)[0]
    off = 64 + name_len + 1
    n = hdr[7]
    assert (len(b) - off) == n * 36
    g = {}
    for i in range(n):
        e = off + i * 36
        cp, = struct.unpack_from('<I', b, e)
        w, h, left, top, adv, lh = struct.unpack_from('<6f', b, e + 4)
        pos, flags = struct.unpack_from('<2I', b, e + 28)
        g[cp] = dict(w=w, h=h, left=left, top=top, adv=adv, lh=lh, page=pos & 0xFF,
                     x=(pos >> 8) & 0xFFF, y=(pos >> 20) & 0xFFF)
    return dict(lh=hdr[5], asc=hdr[12], desc=hdr[13], n=n, glyphs=g)

def load_pc_fonts():
    arc = parse_arc(open(os.path.join(PC, 'archive', 'font_eng.arc'), 'rb').read())
    m = {e.name: e.data for e in arc['entries']}
    fonts = {}
    for nm in ('font_tag_topic01', 'font_tag_conc01'):
        gfd = pc_gfd_parse(m[FONT_DIR + nm + '.gfd'])
        tex = m[FONT_DIR + nm + '_00_ID_HQ.tex']
        assert tex[13] == 0x2A
        a = np.asarray(pctex_rgba.decode(tex)).astype(np.float32)
        mask = a[..., 1] * a[..., 3] / 255.0          # luminance-in-alpha mask
        assert mask.max() > 250
        fonts[nm] = dict(gfd=gfd, mask=mask)
    return fonts

# ----------------------------------------------------------------------------- 3DS side
def a4_encode(img, hdr20):
    """L image (values multiples of 17) -> MT Framework TEX fmt 14 (A4, 8x8 Morton tiles), header from hdr20."""
    a = np.asarray(img, np.uint8)
    h, w = a.shape
    assert w % 8 == 0 and h % 8 == 0
    nib = (a.astype(np.uint16) + 8) // 17
    assert nib.max() <= 15
    ys, xs = np.mgrid[0:h, 0:w]
    tile = (ys // 8) * (w // 8) + (xs // 8)
    idx = (tile * 64 + morton(xs & 7, ys & 7)).ravel()
    flat = np.zeros(w * h, np.uint8)
    flat[idx] = nib.ravel()
    pay = (flat[0::2] | (flat[1::2] << 4)).astype(np.uint8).tobytes()
    hdr = bytearray(hdr20)
    v = struct.unpack_from('<I', hdr, 8)[0]
    v &= ~(0x1FFC0 | 0x1FF80000)
    v |= (1 << (6 + int(math.log2(w)))) | (1 << (19 + int(math.log2(h))))
    struct.pack_into('<I', hdr, 8, v)
    blob = bytes(hdr) + pay
    # round trip
    assert dims(blob) == (w, h)
    back = np.asarray(decode_a4(blob, w, h))
    assert np.array_equal(back, (nib * 17).astype(np.uint8)), 'A4 round trip failed'
    return blob

def render_glyph(pcf, cp, s, LH3, ASC3, full_height):
    """Render one PC glyph at scale s into a 3DS cell. Returns (L image, adv, left, top) with top = cell top
    relative to the line top (0 for full-height cells)."""
    e = pcf['gfd']['glyphs'][cp]
    ASCpc = pcf['gfd']['asc']
    mask = pcf['mask']
    PAD = 48   # must exceed the largest PC left bearing (U+2018: 18 px in topic01)
    PADY = int(math.ceil(pcf['gfd']['lh'] * 2)) + 8
    x0, y0 = e['x'], e['y']
    bw, bh = int(math.ceil(e['w'])), int(math.ceil(e['h']))
    crop = mask[y0:y0 + bh, x0:x0 + bw]
    canvas = np.zeros((bh + 2 * PADY, bw + 2 * PAD), np.float32)
    canvas[PADY:PADY + bh, PAD:PAD + bw] = crop
    im = Image.fromarray(np.clip(canvas + 0.5, 0, 255).astype(np.uint8), 'L')
    # Engine rule (rig gc_42, FONTS.md s2b): the cell is drawn at the pen and pen += adv; the GFD left-offset byte
    # is ignored. So Chronicles' left bearing is baked into the cell as blank columns: cell = [bearing][box], lo = 0.
    lb = max(e['left'], 0.0)
    cw = max(1, int(math.ceil((lb + e['w']) * s)))
    # line top in canvas coordinates such that the PC baseline lands on ASC3 after scaling
    line_top_c = PADY - e['top'] + ASCpc - ASC3 / s
    bx0 = PAD - lb
    assert 0 <= line_top_c and line_top_c + LH3 / s <= im.height and bx0 >= 0 and bx0 + cw / s <= im.width, (chr(cp), line_top_c, im.size)
    if full_height:
        box = (bx0, line_top_c, bx0 + cw / s, line_top_c + LH3 / s)
        out = im.resize((cw, LH3), Image.LANCZOS, box=box)
        top = 0
    else:
        # tight cell: rows from the glyph box top to its bottom, expressed in 3DS px from the line top
        gt = (PADY - line_top_c) * s
        t0 = max(0, int(math.floor(gt)))
        t1 = int(math.ceil(gt + e['h'] * s))
        ch = max(1, t1 - t0)
        box = (bx0, line_top_c + t0 / s, bx0 + cw / s, line_top_c + t1 / s)
        out = im.resize((cw, ch), Image.LANCZOS, box=box)
        top = t0
    a = np.asarray(out).astype(np.int32)
    a = ((a + 8) // 17) * 17
    a = np.clip(a, 0, 255).astype(np.uint8)
    adv = int(round(e['adv'] * s))
    left = 0
    # adv may exceed the cell width only by Chronicles' own right bearing (rounded), otherwise by at most 2
    rb_pc = e['adv'] - lb - e['w']
    assert adv - cw <= max(2, int(round(rb_pc * s)) + 1), ('adv > w + 2 beyond Chronicles metrics', chr(cp), adv, cw, rb_pc * s)
    return Image.fromarray(a, 'L'), adv, left, top

def shelf_pack(cells, tex_w, tex_h, row_h, max_pages):
    """cells: list of (key, w, h). Returns dict key->(page,x,y) or None if it does not fit."""
    pos = {}
    page, x, y = 0, 0, 0
    for key, w, h in cells:
        if x + w > tex_w:
            x = 0; y += row_h
            if y + row_h > tex_h:
                page += 1; y = 0
                if page >= max_pages:
                    return None
        pos[key] = (page, x, y)
        x += w
    return pos

def build_font(game, fontname, pcf, orig_gfd, orig_texs, charset, k, blanks):
    """Returns dict(gfd=bytes, texs=[bytes...], glyphs={cp: rec}, pages=[L images], dims, dropped=[...])."""
    g3 = fontlib.gfd_parse(orig_gfd)
    ver = g3['ver']
    LH3 = g3['hdr'][5]
    hdrf = g3['hdr'][9:] if ver == 0x00010C06 else g3['hdr'][10:]
    ASC3 = hdrf[0] if ver == 0x00010C06 else hdrf[2]
    LHpc = pcf['gfd']['lh']
    s = (LH3 / LHpc) * k
    full = True   # both games: full-line cells (T2 0x10F06 stores top offset; we set 0)
    tex_w, tex_h = dims(orig_texs[0])
    rows_per_page = tex_h // LH3
    max_pages = len(orig_texs)
    pcg = pcf['gfd']['glyphs']
    want = [c for c in charset if ord(c) in pcg]
    missing_pc = [c for c in charset if ord(c) not in pcg and c not in blanks]
    rendered = {}
    for c in want:
        im, adv, left, top = render_glyph(pcf, ord(c), s, LH3, ASC3, full)
        rendered[ord(c)] = dict(im=im, adv=adv, left=left, top=top, w=im.width, h=im.height)
    # blanks: 1-px empty cells with the original advance
    for c, adv in blanks.items():
        rendered[ord(c)] = dict(im=Image.new('L', (1, LH3), 0), adv=adv, left=0, top=0, w=1, h=LH3)
    # priority for dropping if the atlas is too small: chars used by strings > letters > punctuation > digits
    def prio(cp):
        c = chr(cp)
        if c in blanks or c in charset[:0]:
            return 0
        return 0
    dropped = []
    order = sorted(rendered)          # codepoint order (game may binary search)
    must = set(ord(c) for c in charset if c not in ASCII) | set(ord(c) for c in charset[0:0])
    while True:
        cells = [(cp, rendered[cp]['w'], rendered[cp]['h']) for cp in order]
        pos = shelf_pack(cells, tex_w, tex_h, LH3, max_pages)
        if pos is not None:
            break
        # drop the lowest-priority glyph (T1 topic01 is a 256x128 atlas): digits, then wide/unused punctuation,
        # then curly quotes, then '?'; never letters, space, apostrophe or anything a title/message uses
        cand = [ord(c) for c in DROP_ORDER if ord(c) in order and ord(c) not in REQUIRED[fontname] and c not in blanks]
        assert cand, 'atlas too small even after dropping optional glyphs'
        cp = cand[0]
        order.remove(cp); dropped.append(chr(cp))
    pages = [Image.new('L', (tex_w, tex_h), 0) for _ in range(max_pages)]
    for cp in order:
        p, x, y = pos[cp]
        pages[p].paste(rendered[cp]['im'], (x, y))
    # GFD
    off = g3['off']
    hdr = bytearray(orig_gfd[:off])
    # offset 24 is NOT a page count: every shipped GFD holds 1 there (font00 has 3 pages). Writing 2 into
    # conc01 crashed TGAA1 at boot on the rig (2026-09-25, PC=0 undefined instruction). Keep the original.
    assert struct.unpack_from('<i', hdr, 24)[0] == 1
    struct.pack_into('<i', hdr, 28, len(order))
    recs = bytearray()
    glyphs = {}
    for cp in order:
        r = rendered[cp]; p, x, y = pos[cp]
        t1 = p | (x << 8) | (y << 20)
        if ver == 0x00010C06:
            assert 0 <= r['left'] <= 255
            t2 = (r['left'] & 0xFF) | (r['w'] << 8) | (r['h'] << 20)
            t3 = r['adv']
            recs += struct.pack('<4I', cp, t1, t2, t3)
        else:
            t2 = r['w'] | (r['h'] << 12)
            t3 = r['adv'] | (LH3 << 12) | (0x14 << 24)
            t4 = 0xFFFF0000 | ((r['top'] & 0xFF) << 8) | (r['left'] & 0xFF)
            recs += struct.pack('<4I', cp, t1, t2, t3) + struct.pack('<I', t4)
        glyphs[cp] = dict(page=p, x=x, y=y, w=r['w'], h=r['h'], adv=r['adv'], left=r['left'], top=r['top'])
    gfd = bytes(hdr) + bytes(recs)
    # verify with the shared parser
    chk = fontlib.gfd_parse(gfd)
    assert chk['n'] == len(order) and set(chk['glyphs']) == set(order)
    for cp in order:
        e = chk['glyphs'][cp]
        assert (e['x'], e['y'], e['w'], e['h'], e['adv'], e['page']) == (glyphs[cp]['x'], glyphs[cp]['y'], glyphs[cp]['w'], glyphs[cp]['h'], glyphs[cp]['adv'], glyphs[cp]['page'])
    texs = [a4_encode(pages[i], orig_texs[i][:20]) for i in range(max_pages)]
    assert all(len(t) == len(o) for t, o in zip(texs, orig_texs)), 'texture size changed'
    return dict(gfd=gfd, texs=texs, glyphs=glyphs, pages=pages, LH=LH3, ASC=ASC3, scale=s, k=k,
                dropped=dropped, missing_pc=missing_pc, dims=(tex_w, tex_h), n=len(order))

REQUIRED = {}
DROP_ORDER = list('9876543210#&();:,-!.') + ['‘', '’', '?']

def text_width(glyphs, text, letterspace, screen_scale):
    w = 0.0
    for c in text:
        w += glyphs[ord(c)]['adv'] * screen_scale + letterspace
    return w

def strings(game, kind):
    d = parse_gmd_bytes(open(os.path.join(GAMES[game]['tree'], 'msg', 'pair_reasoning_topic_%s_jpn.gmd' % kind), 'rb').read())
    return [(e['label'], e['text']) for e in d['entries'] if e['text'] != 'Invalid Message']

def patch_gui(gui, monospace0=True, autoscale1=False):
    """Flip Monospace (m_base/m_answer) and optionally AutoScale (all text objects) in together_topic.gui."""
    b = bytearray(gui)
    H = struct.unpack_from('<%dI' % (0x120 // 4), b, 0)
    STR = H[0x104 // 4]; counts = H[6:20]; OBJ, PAR = H[43], H[45]
    PSZ = (H[46] - PAR) // counts[8]
    assert PSZ in (16, 20)
    def s(rel):
        e = b.find(b'\0', STR + rel); return bytes(b[STR + rel:e]).decode('latin1')
    changed = []
    for i in range(counts[6]):
        w = struct.unpack_from('<9I', b, OBJ + i * 36)
        name, typ, pnum, pidx = s(w[4]), w[5], w[1] & 0xFF, w[6]
        if typ != 0x56b165a1:
            continue
        for k in range(pidx, pidx + pnum):
            r = PAR + k * PSZ
            t, z, nm, v = struct.unpack_from('<4I', b, r + PSZ - 16)
            pn = s(nm)
            if pn == 'Monospace' and monospace0 and name in ('m_base', 'm_answer') and v == 1:
                struct.pack_into('<I', b, r + PSZ - 4, 0); changed.append((name, pn, 1, 0))
            if pn == 'AutoScale' and autoscale1 and v == 0:
                struct.pack_into('<I', b, r + PSZ - 4, 1); changed.append((name, pn, 0, 1))
    return bytes(b), changed

def main():
    os.makedirs(OUT, exist_ok=True)
    pcf = load_pc_fonts()
    report = {}
    for game, G in GAMES.items():
        tree = G['tree']
        arc_path = os.path.join(tree, 'archive', 'UI_cmn_jpn.arc')
        arc_blob = open(arc_path, 'rb').read()
        sha = hashlib.sha256(arc_blob).hexdigest()
        assert sha.startswith(G['arc_sha_prefix']), (game, sha)
        arc = parse_arc(arc_blob)
        members = {e.name: e.data for e in arc['entries']}
        titles = strings(game, 'title'); msgs = strings(game, 'message')
        title_chars = set(''.join(t for _, t in titles)); msg_chars = set(''.join(t for _, t in msgs))
        REQUIRED['font_tag_topic01'] = set(ord(c) for c in title_chars)
        REQUIRED['font_tag_conc01'] = set(ord(c) for c in msg_chars)
        charset_topic = sorted(set(ASCII) | set(EXTRA_TOPIC) | title_chars)
        charset_conc = sorted(set(ASCII) | set(EXTRA_CONC) | msg_chars)
        orig = {}
        for nm in ('font_tag_topic01', 'font_tag_conc01'):
            gfd = members[FONT_DIR + nm + '_jpn.gfd']
            texs = []
            for pg in range(3):
                key = FONT_DIR + '%s_jpn_%02d_AM_NOMIP.tex' % (nm, pg)
                if key in members:
                    texs.append(members[key])
            orig[nm] = (gfd, texs)
        g3t = fontlib.gfd_parse(orig['font_tag_topic01'][0])
        blanks_topic = {chr(cp): e['adv'] for cp, e in g3t['glyphs'].items() if cp == 0x5F or cp > 0x3000}
        # ---- variants
        # natural: k=1. fit: shrink until the widest string fits its budget (iterate on integer-rounded advances)
        def widest(font, kind, fs, ls):
            LH = font['LH']; sc = fs / LH
            rows = [(text_width(font['glyphs'], t, ls, sc), lab, t) for lab, t in (titles if kind == 'title' else msgs)]
            return sorted(rows, reverse=True)
        variants = {}
        kt, km = 1.0, 1.0
        nat_t = build_font(game, 'font_tag_topic01', pcf['font_tag_topic01'], orig['font_tag_topic01'][0], orig['font_tag_topic01'][1], charset_topic, 1.0, blanks_topic)
        nat_c = build_font(game, 'font_tag_conc01', pcf['font_tag_conc01'], orig['font_tag_conc01'][0], orig['font_tag_conc01'][1], charset_conc, 1.0, {})
        variants['A_natural'] = (nat_t, nat_c)
        fit_c = nat_c; k2 = 1.0
        while widest(fit_c, 'message', MSG_FONTSIZE, MSG_LETTERSPACE)[0][0] > MSG_BUDGET:
            k2 = round(k2 - 0.01, 2)
            fit_c = build_font(game, 'font_tag_conc01', pcf['font_tag_conc01'], orig['font_tag_conc01'][0], orig['font_tag_conc01'][1], charset_conc, k2, {})
        b_t = build_font(game, 'font_tag_topic01', pcf['font_tag_topic01'], orig['font_tag_topic01'][0], orig['font_tag_topic01'][1], charset_topic, B_TITLE_K, blanks_topic)
        variants['B_fit'] = (b_t, fit_c)
        fit_t = b_t; k = B_TITLE_K
        while widest(fit_t, 'title', TITLE_FONTSIZE, TITLE_LETTERSPACE)[0][0] > TITLE_BUDGET:
            k = round(k - 0.01, 2)
            fit_t = build_font(game, 'font_tag_topic01', pcf['font_tag_topic01'], orig['font_tag_topic01'][0], orig['font_tag_topic01'][1], charset_topic, k, blanks_topic)
        variants['C_fit_engine'] = (fit_t, fit_c)
        report[game] = {}
        for vname, (ft, fc) in variants.items():
            vdir = os.path.join(OUT, game, vname)
            os.makedirs(vdir, exist_ok=True)
            repl = {FONT_DIR + 'font_tag_topic01_jpn.gfd': ft['gfd'], FONT_DIR + 'font_tag_conc01_jpn.gfd': fc['gfd']}
            for i, t in enumerate(ft['texs']):
                repl[FONT_DIR + 'font_tag_topic01_jpn_%02d_AM_NOMIP.tex' % i] = t
            for i, t in enumerate(fc['texs']):
                repl[FONT_DIR + 'font_tag_conc01_jpn_%02d_AM_NOMIP.tex' % i] = t
            new_arc = build_arc_bytes(arc, repl)
            chk = parse_arc(new_arc)
            assert len(chk['entries']) == len(arc['entries'])
            for a_, b_ in zip(arc['entries'], chk['entries']):
                assert a_.name == b_.name
                if a_.name in repl:
                    assert b_.data == repl[a_.name], a_.name
                else:
                    assert b_.data == a_.data and b_.stored_data == a_.stored_data, a_.name
            # every character of every English string is in the new GFDs
            gt = fontlib.gfd_parse(ft['gfd'])['glyphs']; gc = fontlib.gfd_parse(fc['gfd'])['glyphs']
            for lab, t in titles:
                assert all(ord(c) in gt for c in t), (lab, t)
            for lab, t in msgs:
                assert all(ord(c) in gc for c in t), (lab, t)
            assert 0xFF38 in gc, 'fullwidth X missing'
            open(os.path.join(vdir, 'UI_cmn_jpn.arc'), 'wb').write(new_arc)
            for name, data in repl.items():
                open(os.path.join(vdir, os.path.basename(name)), 'wb').write(data)
            for i, p in enumerate(ft['pages']):
                p.save(os.path.join(vdir, 'atlas_topic01_%02d.png' % i))
            for i, p in enumerate(fc['pages']):
                p.save(os.path.join(vdir, 'atlas_conc01_%02d.png' % i))
            # width table
            wt = widest(ft, 'title', TITLE_FONTSIZE, TITLE_LETTERSPACE)
            wm = widest(fc, 'message', MSG_FONTSIZE, MSG_LETTERSPACE)
            with open(os.path.join(vdir, 'widths.txt'), 'w', encoding='utf-8') as f:
                f.write('%s %s  title k=%.2f (atlas scale %.4f, screen %.3f)  message k=%.2f (atlas scale %.4f, screen %.3f)\n' % (
                    game, vname, ft['k'], ft['scale'], TITLE_FONTSIZE / ft['LH'], fc['k'], fc['scale'], MSG_FONTSIZE / fc['LH']))
                f.write('TITLES (budget %d px, centred at x=114)\n' % TITLE_BUDGET)
                for w, lab, t in wt:
                    f.write('  %6.1f %s %-22s %r\n' % (w, 'OK  ' if w <= TITLE_BUDGET else 'OVER', lab, t))
                f.write('MESSAGES (budget %d px, left x=38)\n' % MSG_BUDGET)
                for w, lab, t in wm:
                    f.write('  %6.1f %s %-24s %r\n' % (w, 'OK  ' if w <= MSG_BUDGET else 'OVER', lab, t))
            json.dump(dict(topic=dict(glyphs={str(k): v for k, v in ft['glyphs'].items()}, LH=ft['LH'], ASC=ft['ASC'], k=ft['k'], scale=ft['scale'], n=ft['n'], dropped=ft['dropped'], dims=ft['dims']),
                           conc=dict(glyphs={str(k): v for k, v in fc['glyphs'].items()}, LH=fc['LH'], ASC=fc['ASC'], k=fc['k'], scale=fc['scale'], n=fc['n'], dropped=fc['dropped'], dims=fc['dims'])),
                      open(os.path.join(vdir, 'fontmeta.json'), 'w'), indent=1)
            report[game][vname] = dict(title_k=ft['k'], msg_k=fc['k'], title_widest=wt[0][0], msg_widest=wm[0][0],
                                       topic_n=ft['n'], conc_n=fc['n'], topic_dropped=ft['dropped'], conc_dropped=fc['dropped'],
                                       arc_sha256=hashlib.sha256(new_arc).hexdigest(), arc_size=len(new_arc), orig_arc_size=len(arc_blob),
                                       topic_dims=ft['dims'], conc_dims=fc['dims'])
            print('%s %s: title k=%.2f widest %.1f/%d ; message k=%.2f widest %.1f/%d ; glyphs %d/%d ; dropped %r/%r' % (
                game, vname, ft['k'], wt[0][0], TITLE_BUDGET, fc['k'], wm[0][0], MSG_BUDGET, ft['n'], fc['n'], ft['dropped'], fc['dropped']))
        # gui flag patches dropped 2026-09-25 evening: the rig showed the conclusion line already drawing
        # proportionally with Monospace=1, so no gui change is needed (patch_gui stays for reference only).
        import shutil
        gdir = os.path.join(OUT, game, 'gui')
        if os.path.isdir(gdir):
            shutil.rmtree(gdir)
    json.dump(report, open(os.path.join(OUT, 'build_report.json'), 'w'), indent=1)
    print('ALL ASSERTS PASSED')

if __name__ == '__main__':
    main()
