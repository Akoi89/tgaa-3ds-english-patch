# -*- coding: utf-8 -*-
"""Edit pooled float / vec4 properties of an MT GUI (TGAA1 v0x21F13) without disturbing anything else.
A value slot used only by the edited prop (no other prop, no animation track) is overwritten in place; a shared slot
gets a new entry appended at the end of its pool (float pool: one 16-byte block of up to 4 floats; vec4 pool: 16 bytes
each) and the prop's value word is re-pointed. Header section offsets at/after the insertion point and the file size
move by the inserted length (same rule as build_gui/s20_build_fix.py, offs[30] excluded). Reader: gui2 (method 1)."""
import os, sys, struct
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\issue1_20261007\build_gui'))
import gui2


def props_of(G, ob):
    return {G.prop(ob['first'] + j)['name']: G.prop(ob['first'] + j) for j in range(ob['npar'])}


def tracks(G, b):
    o = G.offs
    n_tr = (o[6] - o[5]) // 24
    tr = [struct.unpack_from('<6I', b, o[5] + i * 24) for i in range(n_tr)]
    nk_total = G.counts[10]
    out = []
    for i, t in enumerate(tr):
        nk = (tr[i + 1][4] if i + 1 < n_tr else nk_total) - t[4]
        out.append((t[0] & 0xFF, t[5], nk))
    return out


def slot_shared(G, b, p):
    """True if the pooled slot of prop p is read by any other prop or by any keyframe track."""
    for k in range(G.n_prop):
        if k != p['k']:
            q = G.prop(k)
            if q['pooled'] is not None and q['pooled'] == p['pooled']:
                return True
    rel = p['raw']
    for el, off, nk in tracks(G, b):
        if p['type'] == 2 and el in (2, 0x10) and off <= rel < off + 4 * nk:
            return True
        if p['type'] == 4 and el == 4 and off <= rel < off + 16 * nk:
            return True
    return False


def refs_ok(G, b):
    o = G.offs
    fsize, vsize = o[28] - o[27], o[29] - o[28]
    for k in range(G.n_prop):
        q = G.prop(k)
        if q['type'] in (1, 2, 8, 0xE) and not (0 <= q['raw'] <= fsize - 4):
            return False
        if q['type'] == 4 and not (0 <= q['raw'] <= vsize - 16):
            return False
    for el, off, nk in tracks(G, b):
        if el in (2, 0x10) and off + 4 * nk > fsize:
            return False
        if el == 4 and off + 16 * nk > vsize:
            return False
    return True


def _insert(b, at, block):
    G = gui2.Gui(b)
    o = G.offs
    out = bytearray(b)
    rows = []
    n = len(block)
    for i in range(len(o)):
        if o[i] >= at and o[i] != 0 and i != 30:
            pos = 0xA4 + 4 * i
            old = bytes(out[pos:pos + 4]); struct.pack_into('<I', out, pos, o[i] + n)
            rows.append([pos, old, bytes(out[pos:pos + 4]), 'header offs[%d] %d -> %d' % (i, o[i], o[i] + n)])
    fs = struct.unpack_from('<I', out, 8)[0]
    assert fs == len(b)
    old = bytes(out[8:12]); struct.pack_into('<I', out, 8, fs + n)
    rows.append([8, old, bytes(out[8:12]), 'header file size %d -> %d' % (fs, fs + n)])
    out[at:at] = block
    return bytes(out), rows


def edit(b, edits):
    """edits: list of (object index, prop name, value). value float for type 2, 4-tuple for type 4.
    Returns new bytes, change rows [offset_in_new, old_hex, new_hex, meaning], insert list [(at, len)]."""
    G = gui2.Gui(b)
    assert refs_ok(G, b), 'references outside pools: insertion would be unsafe'
    out = bytearray(b)
    rows = []
    pend = {2: [], 4: []}
    for oi, pname, val in edits:
        ob = G.objs[oi]
        p = props_of(G, ob)[pname]
        assert p['type'] in (2, 4), (pname, p['type'])
        fmt = '<f' if p['type'] == 2 else '<4f'
        newb = struct.pack(fmt, *(val if p['type'] == 4 else (val,)))
        if not slot_shared(G, b, p):
            n = len(newb)
            old = bytes(out[p['pooled']:p['pooled'] + n]); out[p['pooled']:p['pooled'] + n] = newb
            rows.append([p['pooled'], old, newb, '#%d %s %s: %s -> %s (own pool slot, in place)' % (oi, ob['name'], pname, p['val'], val)])
        else:
            pend[p['type']].append((oi, ob['name'], pname, p, newb, val))
    inserts = []
    b2 = bytes(out)
    # float pool first (ends where the vec4 pool starts), then vec4 pool end
    for typ in (2, 4):
        if not pend[typ]:
            continue
        G2 = gui2.Gui(b2)
        o = G2.offs
        if typ == 2:
            at = o[28]; base_rel = o[28] - o[27]
            vals = [x[4] for x in pend[2]]
            assert len(vals) <= 4
            block = b''.join(vals) + b'\0' * (16 - 4 * len(vals))
            rels = [base_rel + 4 * i for i in range(len(vals))]
        else:
            at = o[29]; base_rel = o[29] - o[28]
            block = b''.join(x[4] for x in pend[4])
            rels = [base_rel + 16 * i for i in range(len(pend[4]))]
        assert at % 16 == 0
        out2 = bytearray(b2)
        for (oi, on, pn, p, nb, val), rel in zip(pend[typ], rels):
            p2 = props_of(G2, G2.objs[oi])[pn]
            assert p2['voff'] < at
            old = bytes(out2[p2['voff']:p2['voff'] + 4]); struct.pack_into('<I', out2, p2['voff'], rel)
            rows.append([p2['voff'], old, bytes(out2[p2['voff']:p2['voff'] + 4]),
                         '#%d %s %s value word: pool offset %d (shared slot %s) -> %d (new entry %s)' % (oi, on, pn, p2['raw'], p2['val'], rel, val)])
        b3, hdr = _insert(bytes(out2), at, block)
        for r in rows:
            if r[0] >= at:
                r[0] += len(block)
        rows = hdr + rows
        inserts.append((at, len(block), block.hex()))
        b2 = b3
    return b2, rows, inserts
