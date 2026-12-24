# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.24 (v1.9i) = shipped TGAA2-base-1.0.23.cia (sha256 f4bd55ab...) with
  - archive/UI_cmn_jpn.arc: font00 GFD member only, glyph U+0077 'w' advance 12 -> 11
    (low 12 bits of t3; nothing else in the GFD; other arc members keep their stored bytes;
    repacked with dgs2tool.arc.build_arc_bytes like the v1.9f rev4 UI_cmn arcs)
  - title atlas restamped "ENG 1.0.23" -> "ENG 1.0.24" on the jpvoice/_v17 clean plate, only after
    proving stamp_tex(plate, "ENG 1.0.23") == the SHIPPED 1.0.23 atlas byte for byte.
TMD (3, 1, 7) -> (3, 1, 8). No ExeFS/.code change. Template: v1.9g_work/build_t2.py (copied).

    python -B build_t2.py
"""
import hashlib, os, shutil, struct, subprocess, sys, zlib

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_t_glyph'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402
from dgs2tool.arc import parse_arc, build_arc_bytes   # noqa: E402
from fontlib import gfd_parse                          # noqa: E402
import pxwidth                                         # noqa: E402

MU = 0x200
W = os.path.join(R, 'Final', '_new', 'v1.9i_work')
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.23.cia')
EXPECT_SHELL_SHA = 'f4bd55abb2be2c6463d3ea34ecea36c3a8ac0bb9e30c78b31e51670d1b0d8a54'
WORKROOT = os.path.join(W, 'build_t2')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
OUT = os.path.join(R, 'Final', '_new', 'v1.9i', 'TGAA2-base-1.0.24.cia')
VERIFY = os.path.join(WORKROOT, 'verify')
OLD_V, NEW_V = (3, 1, 7), (3, 1, 8)
ARC_REL = 'archive/UI_cmn_jpn.arc'
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'
CLEAN_SRC = os.path.join(R, 'jpvoice', '_v17', 'title_jpn_01_BM_NOMIP_HQ_fixed.tex')
PNG2 = os.path.join(W, 'tgaa2_stamp_1024_2x.png')
PNG4 = os.path.join(W, 'tgaa2_stamp_1024_4x.png')
GFD_OLD = os.path.join(W, 'font00_shipped_1023.gfd')
GFD_NEW = os.path.join(W, 'font00_built_1024.gfd')
CP_W = 0x77


def sha(b):
    return hashlib.sha256(b).hexdigest()


def patch_arc(arc_bytes):
    arc = parse_arc(arc_bytes)
    assert build_arc_bytes(arc) == arc_bytes, 'dgs2tool repack of the unmodified arc is not byte-identical'
    print('arc repack null test: build_arc_bytes(parse_arc(shipped)) == shipped, %d bytes' % len(arc_bytes))
    fm = [e for e in arc['entries'] if 'font00' in e.name and e.name.endswith('.gfd')]
    assert len(fm) == 1, [e.name for e in fm]
    ent = fm[0]
    old = ent.data
    print('font00 member: %r, %d bytes, sha256 %s, compressed %s, stored %d'
          % (ent.name, len(old), sha(old), ent.compressed, len(ent.stored_data)))
    print('stored == zlib.compress(data, 9):', zlib.compress(old, 9) == ent.stored_data)
    ver = struct.unpack_from('<I', old, 4)[0]
    assert ver == 0x00010F06, hex(ver)
    G = gfd_parse(old)
    g = G['glyphs'][CP_W]
    rec = g['off']
    cp, t1, t2, t3, t4 = struct.unpack_from('<5I', old, rec)
    assert cp == CP_W
    adv = t3 & 0xFFF
    h = (t3 >> 12) & 0xFFF
    top = t3 >> 24
    print("'w' record at GFD +0x%X: t1 %08X t2 %08X t3 %08X t4 %08X (adv %d, h %d, top byte 0x%X)"
          % (rec, t1, t2, t3, t4, adv, h, top))
    assert top == 0x14, hex(top)
    open(GFD_OLD, 'wb').write(old)
    up = pxwidth.advances(GFD_OLD)
    assert up[CP_W] == adv == 12, (up[CP_W], adv)
    print("shipped 'w' advance: fontlib %d, upstream read_3ds_advances %d" % (adv, up[CP_W]))
    new_t3 = (t3 & ~0xFFF) | 11
    new = bytearray(old)
    struct.pack_into('<I', new, rec + 12, new_t3)
    new = bytes(new)
    diffs = [i for i in range(len(old)) if old[i] != new[i]]
    print('GFD bytes changed: %s' % ['+0x%X %02X->%02X' % (i, old[i], new[i]) for i in diffs])
    assert diffs == [rec + 12] and len(new) == len(old)
    open(GFD_NEW, 'wb').write(new)
    upn = pxwidth.advances(GFD_NEW)
    chg = {c: (up[c], upn.get(c)) for c in set(up) | set(upn) if up.get(c) != upn.get(c)}
    print('advance table delta (upstream parser):', {hex(k): v for k, v in chg.items()})
    assert chg == {CP_W: (12, 11)}
    out = build_arc_bytes(arc, {ent.name: new})
    arc2 = parse_arc(out)
    assert [e.name for e in arc2['entries']] == [e.name for e in arc['entries']]
    nd = 0
    for a, b in zip(arc['entries'], arc2['entries']):
        if a.name == ent.name:
            assert b.data == new
            continue
        assert a.data == b.data and a.stored_data == b.stored_data and a.extension_hash == b.extension_hash \
            and a.raw_decompressed_size == b.raw_decompressed_size, a.name
        nd += 1
    print('rebuilt arc: %d members, %d others identical (data + stored bytes), %d -> %d bytes, sha256 %s'
          % (len(arc2['entries']), nd, len(arc_bytes), len(out), sha(out)))
    return out


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    assert RC.sha256_file(SHELL) == EXPECT_SHELL_SHA, 'shell is not shipped 1.0.23'
    print('shell sha256 OK', EXPECT_SHELL_SHA)
    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, shell_c.version()
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)

    arc_path = os.path.join(WORK, ARC_REL.replace('/', os.sep))
    new_arc = patch_arc(open(arc_path, 'rb').read())
    open(arc_path, 'wb').write(new_arc)

    import stamp_title_versions as stv
    clean = open(CLEAN_SRC, 'rb').read()
    shipped_title = open(os.path.join(fresh0, TITLE_REL), 'rb').read()
    repro, _ = stv.stamp_tex(clean, 'ENG 1.0.23')
    assert repro == shipped_title, 'stamp_tex(plate, ENG 1.0.23) does not reproduce the shipped 1.0.23 atlas'
    print('title reproduction proof: stamp_tex(plate, "ENG 1.0.23") == shipped 1.0.23 atlas, %d bytes, 0 differ'
          % len(shipped_title))
    new_title, _ = stv.stamp_tex(clean, 'ENG 1.0.24')
    open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.8', '0=%s' % WORK], capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed')

    out_c = Cia(OUT)
    assert out_c.version() == NEW_V, out_c.version()
    a, b = shell_c.contents[0], out_c.contents[0]
    romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
    outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
    hf = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    bad = [r for r in outside if not any(r[0] >= lo and r[1] <= hi for lo, hi in hf)]
    print('romfs splice: outside-romfs ranges %s, unexpected %s' % (outside, bad))
    assert not bad
    assert a[0x200:0x600] == b[0x200:0x600], 'exheader changed'
    print('exheader identical shell->built: True')
    ids_s = (RC.title_id(shell_c), shell_c.count, RC.content_indexes(shell_c))
    ids_o = (RC.title_id(out_c), out_c.count, RC.content_indexes(out_c))
    print('title id / count / indexes match:', ids_s == ids_o, hex(ids_o[0]))
    assert ids_s == ids_o

    RC.extract_cia(OUT, VERIFY)
    tree0 = os.path.join(VERIFY, 'content0')
    d1, ma, mb, na, nb = RC.tree_diff(WORK, tree0)
    print('built romfs vs WORK: %d vs %d files, %d differ, %d extra, %d missing' % (na, nb, len(d1), len(ma), len(mb)))
    assert not d1 and not ma and not mb
    d2, ma2, mb2, na2, nb2 = RC.tree_diff(fresh0, tree0)
    exp = sorted([ARC_REL, TITLE_REL])
    print('built romfs vs shipped 1.0.23: %d differ %s (expect %s), %d extra, %d missing' % (len(d2), d2, exp, len(ma2), len(mb2)))
    assert sorted(d2) == exp and not ma2 and not mb2

    import numpy as np
    import tex_rgba8
    built_title = open(os.path.join(tree0, TITLE_REL), 'rb').read()
    rgbS, aS = tex_rgba8.decode_rgba8(shipped_title)
    rgbN, aN = tex_rgba8.decode_rgba8(built_title)
    dm = (np.abs(rgbS.astype(int) - rgbN.astype(int)).max(axis=2) > 0) | (aS != aN)
    ys, xs = np.nonzero(dm)
    x0, y0, x1, y1 = stv.STAMP_REGION
    inside = np.zeros(dm.shape, bool); inside[y0:y1, x0:x1] = True
    print('title pixel diff vs shipped 1.0.23 atlas: %d changed, bbox x%d-%d y%d-%d, %d outside %s'
          % (int(dm.sum()), xs.min(), xs.max(), ys.min(), ys.max(), int((dm & ~inside).sum()), stv.STAMP_REGION))
    assert int((dm & ~inside).sum()) == 0
    from PIL import Image
    bi = Image.fromarray(np.dstack([rgbS, aS])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    ai = Image.fromarray(np.dstack([rgbN, aN])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    pair = Image.new('RGBA', (bi.width * 2 + 8, bi.height), (0, 0, 0, 255))
    pair.paste(bi, (0, 0)); pair.paste(ai, (bi.width + 8, 0))
    pair.convert('RGB').resize((pair.width * 2, pair.height * 2), Image.NEAREST).save(PNG2)
    pair.convert('RGB').resize((pair.width * 4, pair.height * 4), Image.NEAREST).save(PNG4)
    print('stamp render (left = shipped 1.0.23, right = built 1.0.24):', PNG2, PNG4)
    print('OK', OUT, 'version', out_c.version(), 'sha256', RC.sha256_file(OUT), os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
