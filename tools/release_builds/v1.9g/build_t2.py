# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.23 (v1.9g, issue #3 page-B state) =
shipped v1.9f TGAA2-base-1.0.22.cia (sha256 b1a9c1d1...) with the gmds in
fix_t2/ REPLACED in place (no new or removed files) + the title atlas restamped
"ENG 1.0.22" -> "ENG 1.0.23". The stamp is drawn on the clean plate
jpvoice/_v17/title_jpn_01_BM_NOMIP_HQ_fixed.tex ONLY after proving that
stamp_tex(plate, "ENG 1.0.22") reproduces the SHIPPED v1.9f atlas byte for
byte, and the result must differ from the shipped 1.0.22 atlas only inside
STAMP_REGION (never v233_dir). No ExeFS/.code change.
TMD (3, 1, 6) -> (3, 1, 7) (displayed micro - 16, 4-bit micro field).

    python -B build_t2.py
"""
import os, shutil, struct, subprocess, sys

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402

MU = 0x200
W = os.path.join(R, 'Final', '_new', 'v1.9g_work')
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.22.cia')
EXPECT_SHELL_SHA = 'b1a9c1d18e714226494eaedcdcae4e3738eefaa5ba9fe081e778165d13a0973c'
FIX_DIR = os.path.join(W, 'fix_t2')
WORKROOT = os.path.join(W, 'build_t2')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
OUT = os.path.join(R, 'Final', '_new', 'v1.9g', 'TGAA2-base-1.0.23.cia')
VERIFY = os.path.join(WORKROOT, 'verify')
OLD_V, NEW_V = (3, 1, 6), (3, 1, 7)
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'
CLEAN_SRC = os.path.join(R, 'jpvoice', '_v17', 'title_jpn_01_BM_NOMIP_HQ_fixed.tex')
PNG = os.path.join(W, 'tgaa2_stamp_1023.png')
PNG4 = os.path.join(W, 'tgaa2_stamp_1023_4x.png')


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    assert RC.sha256_file(SHELL) == EXPECT_SHELL_SHA, 'shell is not shipped v1.9f'
    print('shell sha256 OK', EXPECT_SHELL_SHA)
    repl = sorted(os.path.relpath(os.path.join(dp, f), FIX_DIR).replace(os.sep, '/')
                  for dp, _, fs in os.walk(FIX_DIR) for f in fs)
    print('replacement files: %d' % len(repl))
    assert TITLE_REL not in repl

    shell_c = Cia(SHELL)
    assert shell_c.version() == OLD_V, shell_c.version()
    RC.extract_cia(SHELL, FRESH)
    fresh0 = os.path.join(FRESH, 'content0')
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(fresh0, WORK)
    for n in repl:
        t = os.path.join(WORK, n.replace('/', os.sep))
        assert os.path.isfile(t), 'would be a NEW file: %s' % n
        shutil.copyfile(os.path.join(FIX_DIR, n.replace('/', os.sep)), t)
    print('replaced %d files, all pre-existing' % len(repl))

    import stamp_title_versions as stv
    clean = open(CLEAN_SRC, 'rb').read()
    shipped_title = open(os.path.join(fresh0, TITLE_REL), 'rb').read()
    repro, _ = stv.stamp_tex(clean, 'ENG 1.0.22')
    assert repro == shipped_title, 'stamp_tex(plate, ENG 1.0.22) does not reproduce the shipped v1.9f atlas'
    print('title reproduction proof: stamp_tex(plate, "ENG 1.0.22") == shipped v1.9f atlas, %d bytes, 0 differ'
          % len(shipped_title))
    new_title, _ = stv.stamp_tex(clean, 'ENG 1.0.23')
    open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.7', '0=%s' % WORK], capture_output=True, text=True)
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
    exp = sorted(repl + [TITLE_REL])
    print('built romfs vs shipped v1.9f: %d differ (expect %d), %d extra, %d missing' % (len(d2), len(exp), len(ma2), len(mb2)))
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
    print('title pixel diff vs shipped 1.0.22 atlas: %d changed, bbox x%d-%d y%d-%d, %d outside %s'
          % (int(dm.sum()), xs.min(), xs.max(), ys.min(), ys.max(), int((dm & ~inside).sum()), stv.STAMP_REGION))
    assert int((dm & ~inside).sum()) == 0
    from PIL import Image
    bi = Image.fromarray(np.dstack([rgbS, aS])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    ai = Image.fromarray(np.dstack([rgbN, aN])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    pair = Image.new('RGBA', (bi.width * 2 + 8, bi.height), (0, 0, 0, 255))
    pair.paste(bi, (0, 0)); pair.paste(ai, (bi.width + 8, 0))
    pair.save(PNG)
    pair.convert('RGB').resize((pair.width * 4, pair.height * 4), Image.NEAREST).save(PNG4)
    print('stamp render:', PNG, PNG4)
    print('OK', OUT, 'version', out_c.version(), 'sha256', RC.sha256_file(OUT), os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
