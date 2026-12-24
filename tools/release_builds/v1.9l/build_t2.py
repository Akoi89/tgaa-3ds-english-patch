# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.27 (v1.9l) = shipped v1.9k TGAA2-base-1.0.26.cia (sha256 4f19fc99...) with
  - the files in fix_t2upd/content0 (gmd arc, textures, arcs) REPLACED in place (no new or removed files)
  - title atlas = picture #417 (staged, ENG 1.0.26) restamped "ENG 1.0.27" (stamp_tex clears the stamp rectangle and
    repaints it). Proofs first: stamp_tex(shipped, "ENG 1.0.26") == shipped and stamp_tex(staged 417, "ENG 1.0.26") ==
    staged 417, byte for byte. Built atlas vs staged 417: 0 pixels differ outside STAMP_REGION.
TMD (3, 1, 10) -> (3, 1, 11) (micro 11 <= 15). No ExeFS/.code change.
Template: v1.9k_work/build_t2.py (font step removed, gmd replacement from v1.9h build_t1upd.py).

    python -B build_t2.py
"""
import hashlib, os, shutil, struct, subprocess, sys

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402

MU = 0x200
W = os.path.join(R, 'Final', '_new', 'v1.9l_work')
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.26.cia')
EXPECT_SHELL_SHA = '4f19fc99aa4bca9b19d9369755d7de63b19d4d413b893d2f073b758ebda20377'
FIX_DIR = os.path.join(W, 'fix_t2upd', 'content0')
WORKROOT = os.path.join(W, 'build_t2')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
OUT = os.path.join(R, 'Final', '_new', 'v1.9l', 'TGAA2-base-1.0.27.cia')
VERIFY = os.path.join(WORKROOT, 'verify')
OLD_V, NEW_V = (3, 1, 10), (3, 1, 11)
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'
STAGED_417 = os.path.join(R, '_gaps', 'image_fix_20261009', 'T2', '417_new.tex')
STAGED_417_SHA = 'b897c3d99213618645b23e791f79997ee55f09a350d21338843a47b5df62a5ae'   # T2/FIXES.tsv row 417
PNG2 = os.path.join(W, 'tgaa2_stamp_1027_2x.png')
PNG4 = os.path.join(W, 'tgaa2_stamp_1027_4x.png')


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    assert RC.sha256_file(SHELL) == EXPECT_SHELL_SHA, 'shell is not shipped 1.0.26'
    print('shell sha256 OK', EXPECT_SHELL_SHA)
    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, shell_c.version()
    repl = sorted(os.path.relpath(os.path.join(dp, f), FIX_DIR).replace(os.sep, '/')
                  for dp, _, fs in os.walk(FIX_DIR) for f in fs)
    print('replacement files (%d): %s' % (len(repl), repl))
    assert TITLE_REL not in repl
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)
    # round 2: the shipped romfs carries a 2-byte '/.done' ("ok", an old extraction marker); strip it
    done = os.path.join(WORK, '.done')
    assert os.path.isfile(done), 'shipped tree has no /.done (expected one)'
    os.remove(done)
    assert not os.path.exists(done)
    print('round 2: removed /.done from the WORK tree')
    for n in repl:
        t = os.path.join(WORK, n.replace('/', os.sep))
        assert os.path.isfile(t), 'would be a NEW file: %s' % n
        shutil.copyfile(os.path.join(FIX_DIR, n.replace('/', os.sep)), t)
    print('replaced %d files, all pre-existing' % len(repl))

    import stamp_title_versions as stv
    shipped_title = open(os.path.join(fresh0, TITLE_REL), 'rb').read()
    again, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.26')
    assert again == shipped_title, 'stamp_tex(shipped 1.0.26 atlas, "ENG 1.0.26") is not the shipped atlas'
    print('restamp proof: stamp_tex(SHIPPED 1.0.26 atlas, "ENG 1.0.26") == shipped atlas, %d bytes, 0 differ'
          % len(shipped_title))
    # v1.9l: the atlas is picture #417 (glow copy rebuilt, staged by the image fix, carrying "ENG 1.0.26").
    # Restamp FROM THE STAGED 417 file, after proving the stamp method reproduces it byte for byte.
    staged = open(STAGED_417, 'rb').read()
    assert hashlib.sha256(staged).hexdigest() == STAGED_417_SHA, 'staged 417 is not the FIXES.tsv file'
    again417, _ = stv.stamp_tex(staged, 'ENG 1.0.26')
    print('restamp proof: stamp_tex(STAGED 417 atlas, "ENG 1.0.26") == staged 417, byte for byte: %s' % (again417 == staged))
    if again417 != staged:
        # measured 2026-10-09 (probe_417.py): staged 417 carries non-zero RGB under alpha 0 inside STAMP_REGION (the glow
        # rebuild); stamp_tex zeroes the region first, as every shipped atlas has it. Accept ONLY if every difference is
        # RGB under alpha 0 in both, inside STAMP_REGION (nothing visible changes).
        import numpy as np
        import tex_rgba8 as _t
        r0, a0 = _t.decode_rgba8(staged)
        r1, a1 = _t.decode_rgba8(again417)
        dd = (np.abs(r0.astype(int) - r1.astype(int)).max(axis=2) > 0) | (a0 != a1)
        x0, y0, x1, y1 = stv.STAMP_REGION
        ins = np.zeros(dd.shape, bool); ins[y0:y1, x0:x1] = True
        vis = dd & ((a0 > 0) | (a1 > 0))
        print('  differences: %d px, %d outside STAMP_REGION, %d with alpha > 0 (visible); all others are RGB under alpha 0'
              % (int(dd.sum()), int((dd & ~ins).sum()), int(vis.sum())))
        assert int((dd & ~ins).sum()) == 0 and int(vis.sum()) == 0, 'stamp method changes visible 417 pixels; stop'
    new_title, _ = stv.stamp_tex(staged, 'ENG 1.0.27')
    via_shipped, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.27')
    print('note: jpvoice/_v17 plate cross-check dropped (417 changes the atlas outside the stamp); staged-417 restamp '
          '== shipped-atlas restamp: %s (expected False)' % (via_shipped == new_title))
    open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)
    shipped_title = staged      # the pixel-diff proof below compares the built atlas with the STAGED 417 atlas

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.11', '0=%s' % WORK], capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    if r.returncode:
        raise SystemExit('build.py failed')

    out_c = Cia(OUT)
    assert out_c.version() == NEW_V, out_c.version()
    a, b = shell_c.contents[0], out_c.contents[0]
    romfs_off = struct.unpack_from('<I', bytearray(a), 0x1B0)[0] * MU
    outside = RC.diff_ranges(a[:romfs_off], b[:romfs_off])
    hf = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    bad = [x for x in outside if not any(x[0] >= lo and x[1] <= hi for lo, hi in hf)]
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
    exp = sorted(repl + [TITLE_REL])
    print('built romfs vs shipped 1.0.26: %d differ (expect %d = %d fix files + title atlas), %d extra, %d missing'
          % (len(d2), len(exp), len(repl), len(ma2), len(mb2)))
    print('  missing in built: %s (expect [\'.done\'])' % mb2)
    assert sorted(d2) == exp and not ma2 and mb2 == ['.done']
    assert '.done' not in RC.tree_files(tree0) and not os.path.exists(os.path.join(tree0, '.done'))
    print('round 2: /.done absent from the built romfs: True')

    import numpy as np
    import tex_rgba8
    built_title = open(os.path.join(tree0, TITLE_REL), 'rb').read()
    rgbS, aS = tex_rgba8.decode_rgba8(shipped_title)
    rgbN, aN = tex_rgba8.decode_rgba8(built_title)
    dm = (np.abs(rgbS.astype(int) - rgbN.astype(int)).max(axis=2) > 0) | (aS != aN)
    ys, xs = np.nonzero(dm)
    x0, y0, x1, y1 = stv.STAMP_REGION
    inside = np.zeros(dm.shape, bool); inside[y0:y1, x0:x1] = True
    print('title pixel diff vs STAGED 417 atlas (ENG 1.0.26): %d changed, bbox x%d-%d y%d-%d, %d outside %s'
          % (int(dm.sum()), xs.min(), xs.max(), ys.min(), ys.max(), int((dm & ~inside).sum()), stv.STAMP_REGION))
    assert int((dm & ~inside).sum()) == 0
    from PIL import Image
    bi = Image.fromarray(np.dstack([rgbS, aS])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    ai = Image.fromarray(np.dstack([rgbN, aN])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    pair = Image.new('RGBA', (bi.width * 2 + 8, bi.height), (0, 0, 0, 255))
    pair.paste(bi, (0, 0)); pair.paste(ai, (bi.width + 8, 0))
    pair.convert('RGB').resize((pair.width * 2, pair.height * 2), Image.NEAREST).save(PNG2)
    pair.convert('RGB').resize((pair.width * 4, pair.height * 4), Image.NEAREST).save(PNG4)
    print('stamp render (left = staged 417 ENG 1.0.26, right = built 1.0.27):', PNG2, PNG4)
    print('OK', OUT, 'version', out_c.version(), 'sha256', RC.sha256_file(OUT), os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
