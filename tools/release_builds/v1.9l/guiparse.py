# -*- coding: utf-8 -*-
"""Minimal reader for the 3DS MT Framework GUI files (magic 'GUI\\0', version 0x21F13)
that TGAA ships inside archive/UI_cmn_jpn.arc.  Enough to list every text object
(objects whose init params include Font/FontSize/Size) with its Font index,
FontSize, Size, LetterSpace, LineSpace, AutoScale, AutoWrap, Layout, LetterHAlign.

Structure worked out on dtc_move_main.gui (2026-09-26):
  header: u32 magic, version, filesize, 512, hash, 0, then counts at 0x18,
          then table offsets at 0xA4 (objects, init params, ..., strings)
  object record  36 B: ... name string offset at +16, first init-param index, count
  param record   16 B: u8 type, pad, u32 name string offset at +8, u32 value at +12
      value is inline for small types (17 bool, 18 u8/enum, 8 font index, 3, 7, 14)
      or an offset into the float blob (type 2) / vec4 blob (type 4).
Every field here was checked against the strings it resolves to; nothing else in
the file format is claimed.
"""
import os
import struct
import sys

sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
from dgs2tool.arc import parse_arc  # noqa: E402

TEXT_KEYS = ('Font', 'FontSize', 'Size', 'LetterSpace', 'LineSpace', 'AutoScale',
             'AutoWrap', 'Layout', 'LetterHAlign', 'Monospace', 'PosX', 'PosY', 'Color')


def parse(b):
    counts = struct.unpack_from('<%dI' % ((0x8C - 0x18) // 4), b, 0x18)
    offs = struct.unpack_from('<%dI' % ((0x120 - 0xA4) // 4), b, 0xA4)
    n_obj, n_par = counts[6], counts[8]
    o_obj, o_par = offs[2], offs[4]
    o_str = offs[24]
    o_f32, o_vec4 = offs[27], offs[28]

    def s(off):
        e = b.index(b'\0', o_str + off)
        return b[o_str + off:e].decode('ascii', 'replace')

    params = []
    rec = (offs[5] - o_par) // n_par          # 16 B in TGAA1's files, 20 B in TGAA2's
    for i in range(n_par):
        o = o_par + i * rec
        typ = b[o]
        name = struct.unpack_from('<I', b, o + rec - 8)[0]
        c = struct.unpack_from('<I', b, o + rec - 4)[0]
        nm = s(name)
        # TGAA2's 20-byte records keep the type elsewhere; decide by property name,
        # which is what the TGAA1 type bytes map to (2 = float, 4 = vec4).
        if typ == 2 or nm in ('PosX', 'PosY', 'PosZ', 'Rotation', 'SclX', 'SclY'):
            val = struct.unpack_from('<f', b, o_f32 + c)[0]
        elif typ == 4 or nm in ('Size', 'FontSize', 'Color', 'VertexColor', 'mTextureRect'):
            val = struct.unpack_from('<4f', b, o_vec4 + c)
        else:
            val = c
        params.append((typ, s(name), val))
    objs = []
    for i in range(n_obj):
        o = o_obj + i * 36
        u = struct.unpack_from('<9I', b, o)
        name = s(u[4])
        objs.append(dict(idx=i, raw=u, name=name))
    return dict(counts=counts, offs=offs, params=params, objs=objs, s=s)


def text_objects(b):
    """Objects whose init params carry a Font: object record = (id, n_params, next,
    child, name_off, type_hash, first_param, ?, ?)."""
    g = parse(b)
    P = g['params']
    res = []
    for o in g['objs']:
        u = o['raw']
        first, n = u[6], u[1]
        d = {P[k][1]: P[k][2] for k in range(first, min(first + n, len(P)))}
        if 'Font' in d and 'FontSize' in d:
            res.append((o['name'], d))
    return res


def fmt(d):
    sz = d.get('Size')
    fs = d.get('FontSize')
    return ('Font=%s FontSize=%s Size=%s LetterSpace=%s LineSpace=%s AutoScale=%s AutoWrap=%s Layout=%s HAlign=%s Mono=%s PosX=%s PosY=%s'
            % (d.get('Font'), tuple(round(x, 2) for x in fs) if fs else None,
               tuple(round(x, 2) for x in sz) if sz else None, d.get('LetterSpace'), d.get('LineSpace'),
               d.get('AutoScale'), d.get('AutoWrap'), d.get('Layout'), d.get('LetterHAlign'), d.get('Monospace'),
               round(d.get('PosX', 0), 1), round(d.get('PosY', 0), 1)))


if __name__ == '__main__':
    arc = sys.argv[1]
    want = sys.argv[2:]
    for e in parse_arc(open(arc, 'rb').read())['entries']:
        if not e.name.endswith('.gui'):
            continue
        if want and not any(w in e.name for w in want):
            continue
        try:
            tos = text_objects(e.data)
        except Exception as ex:
            print('==', e.name, 'FAILED', ex)
            continue
        if not tos:
            continue
        print('==', e.name)
        for nm, d in tos:
            print('   %-22s %s' % (nm, fmt(d)))
