# -*- coding: utf-8 -*-
"""469: TGAA2 HOME-menu banner logo (CBMD model 0, 256x256 ETC1A4). The shipped English logo was fitted to the
full 254 px width of the Japanese logo box, so the source logo's thin cream outline on the red '2' and on the
'A' fell on the last texture columns and was lost. Re-fit the same official logo (dlc_story_audit/logo_src,
605x190) with the console-approved 2.0x vertical pre-stretch, at a width that leaves a margin on both sides,
centred in the JP logo box like compose_logo.py does. Encode only changed blocks over the JAPANESE banner's
texture with the brute-force search encoder. Writes 469_new.png, 469_new.etc1a4 (raw TXOB payload) and
469_banner_new.bin (full CBMD, ready for exefs_splice), and checks the banner size against the ExeFS limit."""
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
sys.path.insert(0, os.path.join(ROOT, 'banner_tools'))
import importlib.util
spec = importlib.util.spec_from_file_location('bb2', os.path.join(ROOT, 'banner_tools', 'banner_build2.py'))
bb2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(bb2)
import comp
import etc1_enc, etc1a4

HB = os.path.join(ROOT, r'dlc_story_audit\_validation\home_banner')
JPBIN = os.path.join(HB, 'DGS2_-_Base-_base_banner.bin')
SHBIN = os.path.join(HB, 'tgaa2_banner_new.bin')
LOGO = os.path.join(ROOT, r'dlc_story_audit\logo_src\The_Great_Ace_Attorney_2_logo_English.webp')
MARGIN = int(os.environ.get('MARGIN', 5))
STRETCH = 2.0


def logo_tex(binpath):
    b = open(binpath, 'rb').read()
    offs = struct.unpack_from('<14I', b, 8); cw = struct.unpack_from('<I', b, 0x84)[0]
    ends = [o for o in offs if o] + [cw]
    d = bb2.unlz(b[offs[0]:ends[1]])
    o, fmt, n, data = bb2.txob(bytearray(d), (256, 256), 13)
    return b, d, data, n


jb, jd, jdata, jn = logo_tex(JPBIN)
sb, sd, sdata, sn = logo_tex(SHBIN)
jpay = bytes(jd[jdata:jdata + jn]); spay = bytes(sd[sdata:sdata + sn])

def dec_pica(p):
    rgb, a = etc1a4.decode(p, 256, 256, alpha=True)
    return np.dstack([rgb, a])
jp = dec_pica(jpay); sh = dec_pica(spay)
ys, xs = np.nonzero(jp[..., 3] > 16)
bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
print('JP logo box x %d..%d y %d..%d' % (bx0, bx1 - 1, by0, by1 - 1))

L = Image.open(LOGO).convert('RGBA'); a = np.asarray(L)
yy, xx = np.nonzero(a[..., 3] > 8)
L = L.crop((xx.min(), yy.min(), xx.max() + 1, yy.max() + 1))
# pad the source by a few px so the Lanczos kernel sees transparent beyond the outline (no clipped edge)
P = 8
Lp = Image.new('RGBA', (L.width + 2 * P, L.height + 2 * P), (0, 0, 0, 0)); Lp.paste(L, (P, P))
tw = 256 - 2 * MARGIN
sc = tw / L.width
th = int(round(L.height * sc * STRETCH))
big = Lp.resize((int(round(Lp.width * sc)), int(round(Lp.height * sc * STRETCH))), Image.LANCZOS)
# premultiplied-correct resample: Pillow resizes RGBA premultiplied internally since 9.x
ox = (256 - big.width) // 2
oy = by0 + ((by1 - by0) - th) // 2 - int(round(P * sc * STRETCH))
canvas = Image.new('RGBA', (256, 256), (255, 255, 255, 0))
canvas.alpha_composite(big, (ox, oy))
new = np.asarray(canvas).copy()
# transparent texels: white RGB like the JP / shipped plane (keeps edge blocks from pulling dark colours)
new[new[..., 3] == 0, :3] = 255
ys2, xs2 = np.nonzero(new[..., 3] > 16)
print('new logo alpha>16 x %d..%d y %d..%d (logo %dx%d, margin L %d R %d)' % (xs2.min(), xs2.max(), ys2.min(), ys2.max(), tw, th, xs2.min(), 255 - xs2.max()))
ys3, xs3 = np.nonzero(sh[..., 3] > 16)
print('shipped logo alpha>16 x %d..%d y %d..%d' % (xs3.min(), xs3.max(), ys3.min(), ys3.max()))
# quantise alpha to 4 bits the way ETC1A4 stores it, so new.png == what ships
new[..., 3] = (new[..., 3].astype(int) >> 4) * 17
diff = (np.abs(new.astype(int) - jp.astype(int)).max(-1) > 0)
touch = block_touch(diff)
enc = etc1_enc.encode_rgba_search(new, jpay, 256, 256, touch_mask=touch)
assert len(enc) == jn
open(os.path.join(OUT, '469_new.etc1a4'), 'wb').write(enc)
save_png(new, os.path.join(OUT, '469_new.png'))
back = dec_pica(enc)
vis = back[..., 3] > 0
p1 = psnr(back, new, vis)
# second decoder: the audit's vectorised dec.etc1 (independent code path)
back2 = dec.etc1(enc, 256, 256, True)
print('blocks re-encoded %d/4096; PSNR enc vs png %.1f dB max %d; dec.etc1 vs etc1a4.decode max diff %d'
      % (int(touch.sum() // 16), p1[0], p1[1], int(np.abs(back2.astype(int) - back.astype(int)).max())))
save_png(back, os.path.join(OUT, '469_new_decoded.png'))
# full banner.bin over the JP CBMD (same recipe as banner_build2.main, search encoder)
d = bytearray(jd); d[jdata:jdata + jn] = enc
offs = list(struct.unpack_from('<14I', jb, 8)); cw = struct.unpack_from('<I', jb, 0x84)[0]
ends = [o for o in offs if o] + [cw]
chunks = [comp.lz11_encode(bytes(d)) if i == 0 else (jb[o:ends[[x for x in offs if x].index(o) + 1]] if o else None)
          for i, o in enumerate(offs)]
hdr = bytearray(jb[:0x88]); pos = 0x88; body = b''
for i, c in enumerate(chunks):
    if c is None:
        offs[i] = 0; continue
    offs[i] = pos; body += c; pos += len(c)
pad = (-pos) % 0x20; body += bytes(pad); pos += pad
struct.pack_into('<14I', hdr, 8, *offs); struct.pack_into('<I', hdr, 0x84, pos)
newb = bytes(hdr) + body + jb[cw:]
open(os.path.join(OUT, '469_banner_new.bin'), 'wb').write(newb)
lim = (len(jb) + 0x1FF) // 0x200 * 0x200
print('banner.bin %d B (JP %d, shipped %d, ExeFS limit %d) -> %s' % (len(newb), len(jb), len(sb), lim, 'fits' if len(newb) <= lim else 'TOO BIG'))
# round trip of the bin
_, d2, data2, n2 = logo_tex(os.path.join(OUT, '469_banner_new.bin'))
print('banner.bin texture round trip identical:', bytes(d2[data2:data2 + n2]) == enc)
print('sha etc1a4', sha(enc), 'sha banner.bin', sha(newb))
sheets(469, jp, sh, back, alpha=True, scale=2)
sheets_edge = os.path.join(OUT, '469_cmp_edges.png')
sheet(sheets_edge, [jp, sh, back], ['JP right edge', 'shipped', 'new'], bg=(0, 0, 0), crop=(196, 30, 256, 200), scale=4)
sheet(os.path.join(OUT, '469_cmp_leftedge.png'), [jp, sh, back], ['JP left edge', 'shipped', 'new'], bg=(0, 0, 0), crop=(0, 30, 60, 200), scale=4)
