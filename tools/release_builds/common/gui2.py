# -*- coding: utf-8 -*-
"""Independent GUI reader (method 2), written from dlc_story_audit/_titlecard/FORMAT_NOTES.txt and
_dancefont/FONTS.md, not from guiparse.py.

Object record 36 B: id, paramCount(low byte)|flags, nextSibling, firstChild, nameRel, typeHash, firstProp, firstIp, blobOff.
Prop record 16 B (v0x21F13): type(u8) pad, 0, nameRel, value.  20 B (v0x22715): extra word first.
Values: type 2 float pool; 1/8/0xe byte offset into the float pool (int there); 4 vec4 pool; 3/0x11/0x12 literal.
Every prop is returned with the ABSOLUTE file offset of its value word and, for pooled types, of the pooled value.
"""
import struct

TYPES = {0x1C403258: 'root', 0x2F7F374C: 'null', 0x1B6313A3: 'tex', 0x56B165A1: 'TEXT', 0x4F7228FC: 'multi'}


class Gui:
    def __init__(self, b):
        self.b = b
        self.magic, self.version, self.size = struct.unpack_from('<4sII', b, 0)
        self.counts = struct.unpack_from('<%dI' % ((0xA4 - 0x18) // 4), b, 0x18)
        self.offs = struct.unpack_from('<%dI' % ((0x124 - 0xA4) // 4), b, 0xA4)
        o = self.offs
        self.o_obj, self.o_prop, self.o_str = o[2], o[4], o[24]
        self.o_byte, self.o_f32, self.o_vec4 = o[26], o[27], o[28]
        self.n_obj = (o[3] - o[2]) // 36
        self.prec = 20 if self.version != 0x21F13 else 16
        self.n_prop = (o[5] - o[4]) // self.prec
        self.objs = []
        for i in range(self.n_obj):
            u = struct.unpack_from('<9I', b, self.o_obj + i * 36)
            self.objs.append(dict(i=i, raw=u, id=u[0], npar=u[1] & 0xFF, flags=u[1] >> 8, nxt=u[2], child=u[3],
                                  name=self.s(u[4]), type=TYPES.get(u[5], '%08X' % u[5]), first=u[6], ip=u[7],
                                  blob=u[8], rec_off=self.o_obj + i * 36))

    def s(self, off):
        e = self.b.index(b'\0', self.o_str + off)
        return self.b[self.o_str + off:e].decode('ascii', 'replace')

    def prop(self, k):
        b = self.b
        base = self.o_prop + k * self.prec
        if self.prec == 20:
            base += 4
        typ = b[base]
        name = self.s(struct.unpack_from('<I', b, base + 8)[0])
        voff = base + 12
        c = struct.unpack_from('<I', b, voff)[0]
        pooled = None
        if typ == 2:
            pooled = self.o_f32 + c
            val = struct.unpack_from('<f', b, pooled)[0]
        elif typ in (1, 8, 0xE):
            pooled = self.o_f32 + c
            val = struct.unpack_from('<I', b, pooled)[0]
        elif typ == 4:
            pooled = self.o_vec4 + c
            val = struct.unpack_from('<4f', b, pooled)
        else:
            val = c
        return dict(k=k, type=typ, name=name, val=val, voff=voff, pooled=pooled, raw=c)

    def props_of(self, ob):
        return [self.prop(k) for k in range(ob['first'], ob['first'] + ob['npar'])]
