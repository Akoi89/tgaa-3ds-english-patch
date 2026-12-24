# -*- coding: utf-8 -*-
"""Independent 3DS GFD reader (method 2), written from _dancefont/FONTS.md section 3, not from pxwidth.
Returns {codepoint: dict(adv, page, x, y, w, h, lo, top)} plus header info."""
import struct


def read(b):
    ver = struct.unpack_from('<I', b, 4)[0]
    count = struct.unpack_from('<i', b, 28)[0]
    base = struct.unpack_from('<i', b, 20)[0]   # u32[5]
    if ver == 0x00010C06:
        name_len_at = 48
        rec = 16
    elif ver == 0x00010F06:
        name_len_at = 60
        rec = 20
    else:
        raise ValueError('unknown gfd version %08X' % ver)
    nl = struct.unpack_from('<i', b, name_len_at)[0]
    pos = name_len_at + 4 + nl + 1
    glyphs = {}
    for i in range(count):
        w = struct.unpack_from('<%dI' % (rec // 4), b, pos + i * rec)
        cp = w[0]
        page, x, y = w[1] & 0xFF, (w[1] >> 8) & 0xFFF, (w[1] >> 20) & 0xFFF
        if rec == 16:
            lo, gw, gh = w[2] & 0xFF, (w[2] >> 8) & 0xFFF, (w[2] >> 20) & 0xFFF
            adv = w[3] & 0xFFF   # upper bits carry flags on some glyphs (seen: bit 12)
            top = 0
        else:
            gw, gh = w[2] & 0xFFF, (w[2] >> 12) & 0xFFF
            adv = w[3] & 0xFFF
            lo, top = w[4] & 0xFF, (w[4] >> 8) & 0xFF
        glyphs[cp] = dict(adv=adv, page=page, x=x, y=y, w=gw, h=gh, lo=lo, top=top)
    return dict(ver=ver, base=base, count=count, glyphs=glyphs,
                ascent=struct.unpack_from('<f', b, 36 if rec == 16 else 48)[0])


def width(s, g):
    return sum(g['glyphs'].get(ord(c), {'adv': 0})['adv'] for c in s)
