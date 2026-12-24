# -*- coding: utf-8 -*-
"""Build the Move-row name widget fix (issue #1 item 6) as LayeredFS arcs. Test build only; s61_build_left.py imports its helpers.

Variant A = FIX (spec layout): name box x 88..274 on screen, centre 181, width 186, AutoScale on.
   screen x = 160 (Null_pos) + 0 (Null_panel01) + 0 (i_panelNN) + 0 (Null) - 120 (panel) + m_name_jpn.PosX
   -> PosX = 181 - 40 = 141, Size.x = 186.
Variant B = ALT_centred: keep each game's own centre, narrower box, AutoScale on.
   T1 centre 162 (PosX 122): Size.x 152 -> 86..238.  T2 centre 170 (PosX 130, Capcom JP): Size.x 168 -> 86..254.

Edits (object 25 m_name_jpn of UI/1_ig/13_dtc/dtc_move_sub.gui):
  AutoScale  inline value word of its prop record, 0 -> 1 (same field class as the v1.9f card-title edit)
  Size       vec4 pool slot used ONLY by this prop (checked below): x 200 -> new width
  PosX       T2: float pool slot used only by this prop -> overwritten in place 130 -> 141.
             T1: the slot (122.0) is shared with instance i_scale PosY (prop 1526), so it cannot be overwritten.
                 A new 16-byte block [141.0, 0, 0, 0] is inserted at the end of the float pool and the PosX value
                 word is re-pointed to it; header section offsets that lie after the insertion point and the
                 file size field move by +16. All references are section-relative (checked: every prop and track
                 reference stays inside its own pool).
Inputs: fresh extraction _trees/T?base/c0/archive/UI_cmn_jpn.arc (read-only).
"""
import hashlib
import json
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_placecard'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from dgs2tool.arc import parse_arc, build_arc_bytes  # noqa: E402
import gui2  # noqa: E402
import guiparse  # noqa: E402  (second, independent reader)

TREES = (os.environ['TGAA_ROOT'] + r'\_gaps\issue1_20261007\_trees')
MEMBER = 'UI/1_ig/13_dtc/dtc_move_sub.gui'
GAMES = {'TGAA1': 'T1base', 'TGAA2': 'T2base'}
EXPECT_ARC_SHA = {'TGAA1': 'aea76ef4972a28ba36323755cc97887f4874df34ff7aabdb9835def5115f4709',
                  'TGAA2': '31fce0a99ac22638b6a77b6fcde11b50d617a6c80f88077962d94dd4a20192c8'}
VARIANTS = {
    'FIX': {'TGAA1': dict(posx=141.0, width=186.0), 'TGAA2': dict(posx=141.0, width=186.0)},
    'ALT_centred': {'TGAA1': dict(posx=None, width=152.0), 'TGAA2': dict(posx=None, width=168.0)},
}
SHIFTED_OFFS = None  # computed per file


def sha(b):
    return hashlib.sha256(b).hexdigest()


def name_props(G):
    ob = [x for x in G.objs if x['name'] == 'm_name_jpn']
    assert len(ob) == 1, 'expected exactly one m_name_jpn'
    ob = ob[0]
    assert ob['type'] == '2FB82EAE' and ob['i'] == 25, (ob['type'], ob['i'])
    return ob, {p['name']: p for p in G.props_of(ob)}


def slot_users(G, pooled):
    users = []
    for k in range(G.n_prop):
        q = G.prop(k)
        if q['pooled'] is not None and q['pooled'] == pooled:
            users.append(k)
    return users


def check_refs_inside_pools(G, b):
    """Every float prop / float-ish track reference must lie inside the float pool."""
    o = G.offs
    fsize = o[28] - o[27]
    bad = []
    for k in range(G.n_prop):
        q = G.prop(k)
        if q['type'] in (1, 2, 8, 0xE) and not (0 <= q['raw'] <= fsize - 4):
            bad.append(('prop', k, q['raw']))
    if G.prec == 16:   # TGAA1 track records decoded (24 B); TGAA2 track layout not decoded -> not needed (no insert)
        n_tr = (o[6] - o[5]) // 24
        tr = [struct.unpack_from('<6I', b, o[5] + i * 24) for i in range(n_tr)]
        nk_total = G.counts[10]
        for i, t in enumerate(tr):
            nk = (tr[i + 1][4] if i + 1 < n_tr else nk_total) - t[4]
            el = t[0] & 0xFF
            if el in (2, 0x10):
                if not (t[5] + 4 * nk <= fsize):
                    bad.append(('track', i, t[5], nk))
            elif el == 4:
                if not (t[5] + 16 * nk <= o[29] - o[28]):
                    bad.append(('track4', i, t[5], nk))
            elif el == 3:
                if not (t[5] + nk <= o[27] - o[26]):
                    bad.append(('track3', i, t[5], nk))
    return bad


def edit_gui(b, game, v, log):
    G = gui2.Gui(b)
    ob, P = name_props(G)
    out = bytearray(b)
    changes = []   # (offset_in_NEW_file, old_bytes, new_bytes, meaning)
    # AutoScale (inline)
    pa = P['AutoScale']
    assert pa['type'] == 0x11 and pa['raw'] == 0
    old = bytes(out[pa['voff']:pa['voff'] + 4])
    struct.pack_into('<I', out, pa['voff'], 1)
    changes.append([pa['voff'], old, bytes(out[pa['voff']:pa['voff'] + 4]), 'm_name_jpn AutoScale 0 -> 1 (prop %d value word)' % pa['k']])
    # Size.x (vec4 slot, must be unshared)
    ps = P['Size']
    users = slot_users(G, ps['pooled'])
    assert users == [ps['k']], ('Size slot shared', users)
    old = bytes(out[ps['pooled']:ps['pooled'] + 4])
    struct.pack_into('<f', out, ps['pooled'], v['width'])
    changes.append([ps['pooled'], old, bytes(out[ps['pooled']:ps['pooled'] + 4]),
                    'm_name_jpn Size.x %.0f -> %.0f (vec4 pool slot +%d, used only by prop %d)' % (ps['val'][0], v['width'], ps['raw'], ps['k'])])
    insert = None
    if v['posx'] is not None:
        px = P['PosX']
        users = slot_users(G, px['pooled'])
        log.append('%s PosX slot @%d (pool +%d) value %.1f users %s' % (game, px['pooled'], px['raw'], px['val'], users))
        if users == [px['k']]:
            old = bytes(out[px['pooled']:px['pooled'] + 4])
            struct.pack_into('<f', out, px['pooled'], v['posx'])
            changes.append([px['pooled'], old, bytes(out[px['pooled']:px['pooled'] + 4]),
                            'm_name_jpn PosX %.0f -> %.0f (float pool slot +%d, used only by prop %d)' % (px['val'], v['posx'], px['raw'], px['k'])])
        else:
            bad = check_refs_inside_pools(G, b)
            assert not bad, ('references outside their pool; insertion unsafe', bad[:5])
            o = G.offs
            ins_at = o[28]                       # end of float pool == start of vec4 pool
            new_rel = o[28] - o[27]              # pool-relative offset of the new slot
            assert ins_at % 16 == 0
            block = struct.pack('<4f', v['posx'], 0.0, 0.0, 0.0)
            # re-point PosX value word (it lies before the insertion point)
            assert px['voff'] < ins_at
            old = bytes(out[px['voff']:px['voff'] + 4])
            struct.pack_into('<I', out, px['voff'], new_rel)
            changes.append([px['voff'], old, bytes(out[px['voff']:px['voff'] + 4]),
                            'm_name_jpn PosX value word: float-pool offset %d (122.0, shared with i_scale PosY) -> %d (new slot 141.0)' % (px['raw'], new_rel)])
            # header offsets after the insertion point (+16), file size (+16)
            hdr = []
            for i in range(len(o)):
                if o[i] >= ins_at and o[i] != 0 and i != 30:
                    pos = 0xA4 + 4 * i
                    oldw = bytes(out[pos:pos + 4])
                    struct.pack_into('<I', out, pos, o[i] + 16)
                    hdr.append([pos, oldw, bytes(out[pos:pos + 4]), 'header section offset offs[%d] %d -> %d' % (i, o[i], o[i] + 16)])
            fs = struct.unpack_from('<I', out, 8)[0]
            assert fs == len(b), (fs, len(b))
            oldw = bytes(out[8:12])
            struct.pack_into('<I', out, 8, fs + 16)
            hdr.append([8, oldw, bytes(out[8:12]), 'header file size %d -> %d' % (fs, fs + 16)])
            out[ins_at:ins_at] = block
            # offsets of changes that lie after the insertion point shift by 16 in the NEW file
            for c in changes:
                if c[0] >= ins_at:
                    c[0] += 16
            changes = hdr + changes
            insert = (ins_at, block)
    return bytes(out), changes, insert


def verify_gui(base, new, game, v, insert, log):
    """Method 1: gui2 re-parse. Method 2: guiparse.parse (placecard tool, own header/pool logic).
    Every prop of every record must equal base except the intended three; every object record equal."""
    G0, G1 = gui2.Gui(base), gui2.Gui(new)
    assert G0.n_prop == G1.n_prop and G0.n_obj == G1.n_obj
    _, P1 = name_props(G1)
    exp = {'AutoScale': 1, 'Size': v['width']}
    if v['posx'] is not None:
        exp['PosX'] = v['posx']
    diffs1 = []
    for k in range(G0.n_prop):
        a, c = G0.prop(k), G1.prop(k)
        if (a['type'], a['name'], a['val']) != (c['type'], c['name'], c['val']):
            diffs1.append((k, a['name'], a['val'], c['val']))
    for i in range(G0.n_obj):
        r0, r1 = G0.objs[i]['raw'], G1.objs[i]['raw']
        assert r0 == r1, ('object record changed', i)
    # method 2
    g0, g1 = guiparse.parse(base), guiparse.parse(new)
    diffs2 = [(k, x[1], x[2], y[2]) for k, (x, y) in enumerate(zip(g0['params'], g1['params'])) if x != y]
    log.append('%s gui2 prop diffs: %s' % (game, diffs1))
    log.append('%s guiparse prop diffs: %s' % (game, diffs2))
    want_k = sorted(P1[n]['k'] for n in exp)
    assert sorted(d[0] for d in diffs1) == want_k, diffs1
    assert sorted(d[0] for d in diffs2) == want_k, diffs2
    for d in diffs1:
        nm = d[1]
        val = d[3][0] if nm == 'Size' else d[3]
        assert abs(val - exp[nm]) < 1e-6, d
        if nm == 'Size':
            assert d[3][1:] == d[2][1:], 'Size h/z/w must be unchanged'
    # text_objects sanity with guiparse (object names still resolve)
    names0 = [n for n, _ in guiparse.text_objects(base)]
    names1 = [n for n, _ in guiparse.text_objects(new)]
    assert names0 == names1
    # strings table, blob, tail, vec4 pool (except Size slot) unchanged after alignment
    if insert:
        ins_at, block = insert
        assert new[ins_at:ins_at + 16] == block
        aligned = new[:ins_at] + new[ins_at + 16:]
    else:
        aligned = new
    assert len(aligned) == len(base)
    bd = [i for i in range(len(base)) if base[i] != aligned[i]]
    return bd


def main():
    log = []
    report = {}
    for vname, per in VARIANTS.items():
        for game, tree in GAMES.items():
            src = os.path.join(TREES, tree, 'c0', 'archive', 'UI_cmn_jpn.arc')
            raw = open(src, 'rb').read()
            assert sha(raw) == EXPECT_ARC_SHA[game], 'base arc changed: ' + sha(raw)
            arc = parse_arc(raw)
            assert build_arc_bytes(arc) == raw, 'null round-trip failed'
            log.append('%s %s base arc %s null round-trip identical' % (vname, game, sha(raw)[:16]))
            ent = [e for e in arc['entries'] if e.name == MEMBER]
            assert len(ent) == 1
            base = ent[0].data
            new, changes, insert = edit_gui(base, game, per[game], log)
            bd = verify_gui(base, new, game, per[game], insert, log)
            out_arc = build_arc_bytes(arc, {MEMBER: new})
            # re-parse rebuilt arc and compare every member
            arc2 = parse_arc(out_arc)
            assert [e.name for e in arc2['entries']] == [e.name for e in arc['entries']]
            changed = []
            for e0, e1 in zip(arc['entries'], arc2['entries']):
                if e0.name == MEMBER:
                    assert e1.data == new
                    changed.append(e0.name)
                else:
                    assert e0.data == e1.data and e0.stored_data == e1.stored_data, e0.name
                    assert e0.compressed == e1.compressed
            assert changed == [MEMBER]
            dst_dir = os.path.join(HERE, vname, game, 'romfs', 'archive')
            os.makedirs(dst_dir, exist_ok=True)
            dst = os.path.join(dst_dir, 'UI_cmn_jpn.arc')
            open(dst, 'wb').write(out_arc)
            back = open(dst, 'rb').read()
            assert back == out_arc
            rows = [(c[0], c[1].hex(), c[2].hex(), c[3]) for c in changes]
            report['%s/%s' % (vname, game)] = dict(
                arc=dst, arc_sha=sha(out_arc), arc_size=len(out_arc), base_sha=sha(raw), base_size=len(raw),
                member_base_sha=sha(base), member_new_sha=sha(new), member_base_len=len(base), member_new_len=len(new),
                untouched_members=len(arc['entries']) - 1, changes=rows,
                inserted=None if not insert else dict(at=insert[0], bytes=insert[1].hex()),
                aligned_byte_diff_offsets=bd)
            print('== %s %s -> %s' % (vname, game, dst))
            print('   arc %d -> %d bytes, sha256 %s' % (len(raw), len(out_arc), sha(out_arc)))
            print('   member %s %d -> %d bytes; other %d members byte-identical (data and stored bytes)' % (
                MEMBER, len(base), len(new), len(arc['entries']) - 1))
            if insert:
                print('   inserted 16 bytes at member offset %d: %s' % insert)
            print('   %-7s %-10s %-10s %s' % ('offset', 'old', 'new', 'meaning'))
            for r in rows:
                print('   %-7d %-10s %-10s %s' % r)
            print('   byte diff vs base after removing the insertion (offsets): %s' % bd)
    for l in log:
        print('LOG', l)
    json.dump(report, open(os.path.join(HERE, 'fix_build_report.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
