# -*- coding: utf-8 -*-
"""SPEC G2: Move-row name widget as a left-aligned column right of the tag. TEST TREES ONLY, NOT A RELEASE.

Geometry (both games share panel quads, pg_now/pg_new tag and the bar; only m_name_jpn PosX/PosY differ):
  screen x = 160 - 120 + PosX (ControlPoint 5 = box centre).  Box 88..273 inclusive = width 186 (cream ends 275,
  minus 2 px), centre 88 + 93 = 181 -> PosX 141 in BOTH games (T1 122 -> 141, T2 130 -> 141).
Alignment: Layout = (V << 4) | H (H 0 left, 1 centre, 2 right). Two candidates, rig decides:
  _a  Layout 17 -> 16 (left, keep the vertical-centre nibble)       <- recommended
  _b  Layout 17 -> 0  (the exact CP5/L0/H0/V3 combination of together_topic m_base and the dialogue/sound-list widgets)
FontSize: LEFT (16,16) unchanged; LEFT14 (14,14).  AutoScale stays 0; LetterHAlign stays 0.
Edits on obj 25 m_name_jpn of UI/1_ig/13_dtc/dtc_move_sub.gui:
  Layout    inline value word of its prop record
  Size.x    vec4 pool slot (must be used only by this prop)
  FontSize  vec4 pool slot: in place if used only by this prop, else re-point to an existing identical (14,14,0,0) slot
  PosX      T2: own float slot, in place.  T1: slot shared with i_scale PosY -> 16 B inserted at the end of the float
            pool (as s20 FIX), PosX value word re-pointed, later header offsets and file size +16.
Outputs: LEFT{,14}_{a,b}/<game>/romfs/archive/UI_cmn_jpn.arc and MOVETEST_LEFT{,14}_{a,b}/<game>/romfs/archive/
  {UI_cmn_jpn.arc, msg_cmn_jpn.arc (copied from MOVETEST)}.  Report: s61_build_left.json.
"""
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_placecard'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from dgs2tool.arc import parse_arc, build_arc_bytes  # noqa: E402
import gui2  # noqa: E402
import guiparse  # noqa: E402
from s20_build_fix import name_props, slot_users, check_refs_inside_pools, sha, TREES, MEMBER, GAMES, EXPECT_ARC_SHA  # noqa: E402

LEFT_X, WIDTH = 88.0, 186.0
POSX = LEFT_X + WIDTH / 2.0 - 40.0          # 141
VARIANTS = {}
for fs in (16, 14):
    for cand, lay in (('a', 16), ('b', 0)):
        VARIANTS['LEFT%s_%s' % ('' if fs == 16 else '14', cand)] = dict(layout=lay, fontsize=float(fs))
MOVETEST_MSG_SHA = {'TGAA1': 'b46c50038b5954cc25f8d21114025705fab6760da60719e2d0969dc0038af210',
                    'TGAA2': '99ce40800b3c999de8b4108fa22a28cf5ca60ded1666085924a3c5714d835dfd'}


def find_vec4(G, b, val):
    o = G.offs
    out = []
    for p in range(o[28], o[29], 16):
        if struct.unpack_from('<4f', b, p) == val:
            out.append(p - o[28])
    return out


def edit_gui(b, game, v, log):
    """In-place edits first (offsets in the ORIGINAL file), then 16-byte insertions at pool ends, highest first.
    Returns new bytes, change rows with offsets in the NEW file, and the inserted blocks with NEW-file positions."""
    G = gui2.Gui(b)
    ob, P = name_props(G)
    o = G.offs
    out = bytearray(b)
    ch = []
    inserts = []   # (orig_pos, block, meaning)
    # Layout (inline literal, type 0x12)
    pl = P['Layout']
    assert pl['type'] == 0x12 and pl['raw'] == 17, pl
    old = bytes(out[pl['voff']:pl['voff'] + 4])
    struct.pack_into('<I', out, pl['voff'], v['layout'])
    ch.append([pl['voff'], old, bytes(out[pl['voff']:pl['voff'] + 4]), 'm_name_jpn Layout 17 -> %d (prop %d value word)' % (v['layout'], pl['k'])])
    # untouched-by-design checks
    assert P['AutoScale']['raw'] == 0 and P['LetterHAlign']['raw'] == 0 and P['ControlPoint']['raw'] == 5
    # Size.x
    ps = P['Size']
    assert slot_users(G, ps['pooled']) == [ps['k']], 'Size slot shared'
    old = bytes(out[ps['pooled']:ps['pooled'] + 4])
    struct.pack_into('<f', out, ps['pooled'], WIDTH)
    ch.append([ps['pooled'], old, bytes(out[ps['pooled']:ps['pooled'] + 4]),
               'm_name_jpn Size.x %.0f -> %.0f (vec4 slot +%d, used only by prop %d)' % (ps['val'][0], WIDTH, ps['raw'], ps['k'])])
    # FontSize
    pf = P['FontSize']
    assert pf['val'] == (16.0, 16.0, 0.0, 0.0), pf['val']
    if v['fontsize'] != 16.0:
        users = slot_users(G, pf['pooled'])
        log.append('%s FontSize slot +%d users %s' % (game, pf['raw'], users))
        new = (v['fontsize'], v['fontsize'], 0.0, 0.0)
        if users == [pf['k']]:
            old = bytes(out[pf['pooled']:pf['pooled'] + 16])
            struct.pack_into('<4f', out, pf['pooled'], *new)
            ch.append([pf['pooled'], old, bytes(out[pf['pooled']:pf['pooled'] + 16]),
                       'm_name_jpn FontSize (16,16) -> (%g,%g) (vec4 slot +%d, used only by prop %d)' % (new[0], new[1], pf['raw'], pf['k'])])
        else:
            assert not find_vec4(G, b, new), 'an identical slot exists; prefer it'
            ins_at = o[29]                      # end of vec4 pool
            new_rel = o[29] - o[28]
            assert ins_at % 16 == 0 and pf['voff'] < o[28]
            old = bytes(out[pf['voff']:pf['voff'] + 4])
            struct.pack_into('<I', out, pf['voff'], new_rel)
            ch.append([pf['voff'], old, bytes(out[pf['voff']:pf['voff'] + 4]),
                       'm_name_jpn FontSize value word: vec4 offset %d ((16,16) shared with props %s) -> %d (new slot (%g,%g,0,0))' % (pf['raw'], users, new_rel, new[0], new[1])])
            inserts.append((ins_at, struct.pack('<4f', *new), 'new vec4 slot (%g,%g,0,0) at end of vec4 pool' % (new[0], new[1])))
    # PosX
    px = P['PosX']
    users = slot_users(G, px['pooled'])
    log.append('%s PosX slot +%d value %.1f users %s' % (game, px['raw'], px['val'], users))
    if users == [px['k']]:
        old = bytes(out[px['pooled']:px['pooled'] + 4])
        struct.pack_into('<f', out, px['pooled'], POSX)
        ch.append([px['pooled'], old, bytes(out[px['pooled']:px['pooled'] + 4]),
                   'm_name_jpn PosX %.0f -> %.0f (float slot +%d, used only by prop %d)' % (px['val'], POSX, px['raw'], px['k'])])
    else:
        ins_at = o[28]                          # end of float pool
        new_rel = o[28] - o[27]
        assert ins_at % 16 == 0 and px['voff'] < o[27]
        old = bytes(out[px['voff']:px['voff'] + 4])
        struct.pack_into('<I', out, px['voff'], new_rel)
        ch.append([px['voff'], old, bytes(out[px['voff']:px['voff'] + 4]),
                   'm_name_jpn PosX value word: float offset %d (%.1f, shared with props %s) -> %d (new slot %.1f)' % (px['raw'], px['val'], users, new_rel, POSX)])
        inserts.append((ins_at, struct.pack('<4f', POSX, 0.0, 0.0, 0.0), 'new float slot %.1f at end of float pool' % POSX))
    if inserts:
        if G.prec == 16:
            bad = check_refs_inside_pools(G, b)
            assert not bad, bad[:5]
        else:
            log.append('%s insertion with undecoded track layout (v%X): appended at a pool END, so pool-relative refs are unchanged' % (game, G.version))
        hdr_before = bytes(out[:0x124])
        for pos, block, _ in sorted(inserts, key=lambda t: -t[0]):
            cur = struct.unpack_from('<%dI' % 32, out, 0xA4)
            for i, val in enumerate(cur):
                if val >= pos and val != 0 and i != 30:
                    struct.pack_into('<I', out, 0xA4 + 4 * i, val + 16)
            fsz = struct.unpack_from('<I', out, 8)[0]
            assert fsz == len(out)
            struct.pack_into('<I', out, 8, fsz + 16)
            out[pos:pos + 0] = block
        for c in ch:
            c[0] += 16 * sum(1 for p, _, _ in inserts if p <= c[0])
        hdr = []
        for w in range(0, 0x124, 4):
            if hdr_before[w:w + 4] != b[w:w + 4]:
                raise AssertionError('header touched before insertion')
            if out[w:w + 4] != b[w:w + 4]:
                ov, nv = struct.unpack_from('<I', b, w)[0], struct.unpack_from('<I', out, w)[0]
                what = 'file size' if w == 8 else 'section offset offs[%d]' % ((w - 0xA4) // 4)
                hdr.append([w, bytes(b[w:w + 4]), bytes(out[w:w + 4]), 'header %s %d -> %d' % (what, ov, nv)])
        ch = hdr + ch
    final_ins = [(p + 16 * sum(1 for q, _, _ in inserts if q < p), blk, m) for p, blk, m in inserts]
    for p, blk, m in final_ins:
        assert bytes(out[p:p + 16]) == blk
        ch.append([p, b'', blk, 'INSERTED 16 B: ' + m])
    return bytes(out), ch, final_ins


def verify_gui(base, new, game, v, inserts, log):
    G0, G1 = gui2.Gui(base), gui2.Gui(new)
    assert G0.n_prop == G1.n_prop and G0.n_obj == G1.n_obj
    _, P1 = name_props(G1)
    exp = {'Layout': v['layout'], 'Size': (WIDTH, 30.0, 0.0, 0.0), 'PosX': POSX}
    if v['fontsize'] != 16.0:
        exp['FontSize'] = (v['fontsize'], v['fontsize'], 0.0, 0.0)
    d1 = []
    for k in range(G0.n_prop):
        a, c = G0.prop(k), G1.prop(k)
        if (a['type'], a['name'], a['val']) != (c['type'], c['name'], c['val']):
            d1.append((k, a['name'], a['val'], c['val']))
    for i in range(G0.n_obj):
        assert G0.objs[i]['raw'] == G1.objs[i]['raw'], ('object record changed', i)
    g0, g1 = guiparse.parse(base), guiparse.parse(new)
    d2 = [(k, x[1], x[2], y[2]) for k, (x, y) in enumerate(zip(g0['params'], g1['params'])) if x != y]
    log.append('%s gui2 prop diffs: %s' % (game, d1))
    log.append('%s guiparse prop diffs: %s' % (game, d2))
    want = sorted(P1[n]['k'] for n in exp)
    assert sorted(d[0] for d in d1) == want, d1
    assert sorted(d[0] for d in d2) == want, d2
    for d in d1:
        e = exp[d[1]]
        if isinstance(e, tuple):
            assert all(abs(x - y) < 1e-6 for x, y in zip(d[3], e)), d
        else:
            assert abs(d[3] - e) < 1e-6, d
    assert [n for n, _ in guiparse.text_objects(base)] == [n for n, _ in guiparse.text_objects(new)]
    # every section other than the header and the edited words must be byte-identical once the inserts are removed
    aligned = bytearray(new)
    for p, blk, _ in sorted(inserts, key=lambda t: -t[0]):
        assert bytes(aligned[p:p + 16]) == blk
        del aligned[p:p + 16]
    assert len(aligned) == len(base)
    return [i for i in range(len(base)) if base[i] != aligned[i]]


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    assert open(path, 'rb').read() == data


def main():
    log, report = [], {}
    # same bar art in both games (geometry claim)
    tex = {}
    for game, tree in GAMES.items():
        p = os.path.join(TREES, tree, 'c0', 'UI', '1_ig', '13_dtc', 'tex', 'dtc_move_01_BM_NOMIP.tex')
        tex[game] = sha(open(p, 'rb').read())
    print('dtc_move_01 tex sha T1 %s T2 %s %s' % (tex['TGAA1'][:16], tex['TGAA2'][:16],
                                                  'IDENTICAL' if tex['TGAA1'] == tex['TGAA2'] else 'DIFFER'))
    print('geometry: box x %.0f..%.0f (width %.0f), PosX %.0f both games' % (LEFT_X, LEFT_X + WIDTH - 1, WIDTH, POSX))
    for vname, v in VARIANTS.items():
        for game, tree in GAMES.items():
            src = os.path.join(TREES, tree, 'c0', 'archive', 'UI_cmn_jpn.arc')
            raw = open(src, 'rb').read()
            assert sha(raw) == EXPECT_ARC_SHA[game]
            arc = parse_arc(raw)
            assert build_arc_bytes(arc) == raw, 'null round-trip failed'
            ent = [e for e in arc['entries'] if e.name == MEMBER]
            assert len(ent) == 1
            base = ent[0].data
            new, ch, insert = edit_gui(base, game, v, log)
            bd = verify_gui(base, new, game, v, insert, log)
            out_arc = build_arc_bytes(arc, {MEMBER: new})
            arc2 = parse_arc(out_arc)
            assert [e.name for e in arc2['entries']] == [e.name for e in arc['entries']]
            n_same = 0
            for e0, e1 in zip(arc['entries'], arc2['entries']):
                if e0.name == MEMBER:
                    assert e1.data == new
                else:
                    assert e0.data == e1.data and e0.stored_data == e1.stored_data and e0.compressed == e1.compressed, e0.name
                    n_same += 1
            dst = os.path.join(HERE, vname, game, 'romfs', 'archive', 'UI_cmn_jpn.arc')
            write(dst, out_arc)
            msg_src = os.path.join(HERE, 'MOVETEST', game, 'romfs', 'archive', 'msg_cmn_jpn.arc')
            msg = open(msg_src, 'rb').read()
            assert sha(msg) == MOVETEST_MSG_SHA[game]
            mdir = os.path.join(HERE, 'MOVETEST_' + vname, game, 'romfs', 'archive')
            write(os.path.join(mdir, 'UI_cmn_jpn.arc'), out_arc)
            write(os.path.join(mdir, 'msg_cmn_jpn.arc'), msg)
            files = sorted(os.listdir(os.path.dirname(dst))), sorted(os.listdir(mdir))
            assert files == (['UI_cmn_jpn.arc'], ['UI_cmn_jpn.arc', 'msg_cmn_jpn.arc']), files
            rows = [(c[0], c[1].hex() or '-', c[2].hex(), c[3]) for c in ch]
            report['%s/%s' % (vname, game)] = dict(arc=dst, arc_sha=sha(out_arc), arc_size=len(out_arc),
                                                   base_sha=sha(raw), member_base_sha=sha(base), member_new_sha=sha(new),
                                                   member_len=[len(base), len(new)], untouched_members_identical=n_same,
                                                   movetest_dir=mdir, movetest_msg_sha=sha(msg), changes=rows,
                                                   inserted=[[q, blk.hex(), m] for q, blk, m in insert],
                                                   aligned_byte_diff_offsets=bd)
            print('== %s %s  Layout %d FontSize %g' % (vname, game, v['layout'], v['fontsize']))
            print('   arc %d -> %d bytes sha256 %s' % (len(raw), len(out_arc), sha(out_arc)))
            print('   member %d -> %d bytes; other %d members byte-identical (data, stored, flag); MOVETEST copy + msg %s' % (
                len(base), len(new), n_same, sha(msg)[:16]))
            print('   %-7s %-34s %-34s %s' % ('offset', 'old', 'new', 'meaning'))
            for r in rows:
                print('   %-7d %-34s %-34s %s' % r)
            print('   aligned byte diff offsets: %s' % bd)
    for l in log:
        print('LOG', l)
    json.dump(report, open(os.path.join(HERE, 's61_build_left.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
