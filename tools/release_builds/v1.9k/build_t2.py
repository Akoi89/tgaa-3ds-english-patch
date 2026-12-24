# -*- coding: utf-8 -*-
"""TGAA2-base-1.0.26 (v1.9k) = shipped v1.9j TGAA2-base-1.0.25.cia (sha256 7d0ca9b3...) with
  - the gmds in fix_t2upd/content0 REPLACED in place (no new or removed files; stray rejoin spaces removed)
  - title atlas restamped "ENG 1.0.25" -> "ENG 1.0.26" FROM THE SHIPPED 1.0.25 ATLAS (stamp_tex clears the stamp
    rectangle and repaints it). Proofs first: stamp_tex(shipped, "ENG 1.0.25") == shipped byte for byte, and the
    jpvoice/_v17 clean plate stamped "ENG 1.0.26" gives the same bytes. Pixels outside STAMP_REGION: 0 differ
    (never dlc_story_audit/tgaa2/v233_dir).
TMD (3, 1, 9) -> (3, 1, 10) (micro 10 <= 15). No ExeFS/.code change, UI_cmn_jpn.arc untouched.
Template: v1.9j_work/build_t2.py (font step removed, gmd replacement from v1.9h build_t1upd.py).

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
W = os.path.join(R, 'Final', '_new', 'v1.9k_work')
SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA2-base-1.0.25.cia')
EXPECT_SHELL_SHA = '7d0ca9b379d230147f7382dd087101c4d0e30894e46b1f4a9bef4395c6f56cd5'
FIX_DIR = os.path.join(W, 'fix_t2upd', 'content0')
WORKROOT = os.path.join(W, 'build_t2')
FRESH = os.path.join(WORKROOT, 'fresh')
WORK = os.path.join(WORKROOT, 'tree')
OUT = os.path.join(R, 'Final', '_new', 'v1.9k', 'TGAA2-base-1.0.26.cia')
VERIFY = os.path.join(WORKROOT, 'verify')
OLD_V, NEW_V = (3, 1, 9), (3, 1, 10)
TITLE_REL = 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'
CLEAN_SRC = os.path.join(R, 'jpvoice', '_v17', 'title_jpn_01_BM_NOMIP_HQ_fixed.tex')
PNG2 = os.path.join(W, 'tgaa2_stamp_1026_2x.png')
PNG4 = os.path.join(W, 'tgaa2_stamp_1026_4x.png')


def main():
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    assert RC.sha256_file(SHELL) == EXPECT_SHELL_SHA, 'shell is not shipped 1.0.25'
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
    for n in repl:
        t = os.path.join(WORK, n.replace('/', os.sep))
        assert os.path.isfile(t), 'would be a NEW file: %s' % n
        shutil.copyfile(os.path.join(FIX_DIR, n.replace('/', os.sep)), t)
    print('replaced %d files, all pre-existing' % len(repl))

    import stamp_title_versions as stv
    shipped_title = open(os.path.join(fresh0, TITLE_REL), 'rb').read()
    again, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.25')
    assert again == shipped_title, 'stamp_tex(shipped 1.0.25 atlas, "ENG 1.0.25") is not the shipped atlas'
    print('restamp proof: stamp_tex(SHIPPED 1.0.25 atlas, "ENG 1.0.25") == shipped atlas, %d bytes, 0 differ'
          % len(shipped_title))
    new_title, _ = stv.stamp_tex(shipped_title, 'ENG 1.0.26')
    via_plate, _ = stv.stamp_tex(open(CLEAN_SRC, 'rb').read(), 'ENG 1.0.26')
    print('cross-check: jpvoice/_v17 plate stamped "ENG 1.0.26" == shipped-atlas restamp: %s' % (via_plate == new_title))
    assert via_plate == new_title
    open(os.path.join(WORK, TITLE_REL), 'wb').write(new_title)

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        SHELL, OUT, '3.1.10', '0=%s' % WORK], capture_output=True, text=True)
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
    print('built romfs vs shipped 1.0.25: %d differ (expect %d = %d gmds + title atlas), %d extra, %d missing'
          % (len(d2), len(exp), len(repl), len(ma2), len(mb2)))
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
    print('title pixel diff vs shipped 1.0.25 atlas: %d changed, bbox x%d-%d y%d-%d, %d outside %s'
          % (int(dm.sum()), xs.min(), xs.max(), ys.min(), ys.max(), int((dm & ~inside).sum()), stv.STAMP_REGION))
    assert int((dm & ~inside).sum()) == 0
    from PIL import Image
    bi = Image.fromarray(np.dstack([rgbS, aS])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    ai = Image.fromarray(np.dstack([rgbN, aN])[y0 - 4:y1 + 4, x0 - 4:x1 + 4])
    pair = Image.new('RGBA', (bi.width * 2 + 8, bi.height), (0, 0, 0, 255))
    pair.paste(bi, (0, 0)); pair.paste(ai, (bi.width + 8, 0))
    pair.convert('RGB').resize((pair.width * 2, pair.height * 2), Image.NEAREST).save(PNG2)
    pair.convert('RGB').resize((pair.width * 4, pair.height * 4), Image.NEAREST).save(PNG4)
    print('stamp render (left = shipped 1.0.25, right = built 1.0.26):', PNG2, PNG4)
    print('OK', OUT, 'version', out_c.version(), 'sha256', RC.sha256_file(OUT), os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
