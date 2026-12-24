# -*- coding: utf-8 -*-
"""v1.9q jpvoice redo (2026-10-29): TGAA2-DLC-1.0.18-jpvoice.cia -> TGAA2-DLC-1.0.19-jpvoice.cia

Same three edits that produced the English TGAA2-DLC-1.0.19 / TGAA2-EN-DLC-v1.9q from the 1.0.18 pair
(<TGAA_WORK>\\font_fix\\font_fix.py do_dlc, <TGAA_WORK>\\dlc1019\\build_dlc1019.py):
  (a) content 2  font/font00_jpn_00_AM_NOMIP.tex  our edited atlas (sha a29b39a8...) -> Scarlet Study's original (9fe671f5...)
  (b) content 1  dlc_costumepack_BM_NOMIP_HQ.tex  stamp "DLC 1.0.18" -> "DLC 1.0.19" (testimony_pipeline/stamp_dlc_banners.py)
  (c) TMD / ticket version 1.1.2 -> 1.1.3 (0x0413)
Everything else (content 0, the Japanese audio in content 2, all other files) is carried; proven by extracted-file comparison.
The jpvoice DLC is the NoCrypto (decrypted) form, so build.py does a plaintext splice + superblock hash repair.

    python -X utf8 -B build_v19q2_t2dlc_jp.py   (output in <TGAA_WORK>\\v19q_jp\\dlc\\out)
"""
import hashlib, os, shutil, subprocess, sys
import numpy as np

R = os.environ['TGAA_ROOT']
JOB = (os.environ['TGAA_WORK'] + r'\v19q_jp\dlc')
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402
from tex_rgba8 import decode_rgba8                     # noqa: E402
from ncch import splice                                # noqa: E402
import build as BUILD                                  # noqa: E402

SHELL = os.path.join(R, 'Final', '_new', 'v1.9p_work', 'TGAA2-DLC-1.0.18-jpvoice.cia')
SHELL_SHA = '44e0d61b333bfe2b18033620aad5a4490452f5d8762bf1ea6a4ae0eeb68e2d10'
OUTD = os.path.join(JOB, 'out')
OUT = os.path.join(OUTD, 'TGAA2-DLC-1.0.19-jpvoice.cia')
EN_TWIN = os.path.join(R, 'Final', '_new', 'v1.9q', 'TGAA2-EN-DLC-v1.9q.cia')
EN_TWIN_SHA = '6e2537016fc3802e3b07a5e7543d4f4433e45c900c921bebcf51448de5c1cb55'
ATLAS_NEW = (os.environ['TGAA_WORK'] + r'\font_cmp\src\scarlet_tgaa2_v2.1.0_font00_jpn_00_AM_NOMIP.tex')
ATLAS_NEW_SHA = '9fe671f50474650cd8810958db1c03b9d393d1fe33266fd25cea31d7082888d2'
ATLAS_OLD_SHA = 'a29b39a8a5f7abe2b221e697066a605f665dfddf618eb0fa6c6cb11dd977b301'   # our edited atlas = English 1.0.18 DLC's (font_fix.py SHIP2_SHA)
ATLAS_REL = 'font/font00_jpn_00_AM_NOMIP.tex'
BANNER_SRC = os.path.join(R, 'dlc_story_audit', 'tgaa2', 'dlc')
BAN_REL = 'dlc_costumepack_BM_NOMIP_HQ.tex'
STAMP_OLD, STAMP_NEW = 'DLC 1.0.18', 'DLC 1.0.19'
STAMP_BOX = (350, 233, 418, 244)
DRAW = (24, 8, 423, 247)
OLD_V, NEW_V = (1, 1, 2), (1, 1, 3)
LOG = []


def out(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    LOG.append(s)


def check(name, cond, detail=''):
    out('%s  %s %s' % ('PASS' if cond else 'FAIL', name, detail))
    if not cond:
        open(os.path.join(JOB, 'build_out.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
        raise SystemExit('ASSERTION FAILED: ' + name)


def marker(s):
    open(os.path.join(JOB, 'MARKER.txt'), 'a', encoding='utf-8').write(s + '\n')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run_stamp(out_dir, text):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(R, 'testimony_pipeline', 'stamp_dlc_banners.py'),
                        BANNER_SRC, out_dir, text], capture_output=True, text=True)
    out(r.stdout.strip(), r.stderr.strip())
    if r.returncode:
        raise SystemExit('stamp_dlc_banners.py failed')
    return open(os.path.join(out_dir, 'cost', BAN_REL), 'rb').read()


def trees_cmp(a, b):
    ta, tb = RC.tree_files(a), RC.tree_files(b)
    only_a, only_b = sorted(set(ta) - set(tb)), sorted(set(tb) - set(ta))
    diff = [r for r in sorted(set(ta) & set(tb)) if open(ta[r], 'rb').read() != open(tb[r], 'rb').read()]
    return only_a, only_b, diff, len(ta)


def main():
    os.makedirs(OUTD, exist_ok=True)
    got = RC.sha256_file(SHELL)
    c = Cia(SHELL)
    check('input jpvoice DLC sha256 44e0d61b..., 40,323,456 B', got == SHELL_SHA and os.path.getsize(SHELL) == 40323456, got)
    check('input: TMD %s, 3 contents, title id 0004008c001ae200, NCCH flag bytes 0x04 (NoCrypto form)' % (OLD_V,),
          c.version() == OLD_V and c.count == 3 and RC.title_id(c) == 0x0004008C001AE200 and [c.contents[i][0x18F] for i in range(3)] == [4, 4, 4])
    atlas_new = open(ATLAS_NEW, 'rb').read()
    check('new atlas Scarlet original 524,308 B sha256 9fe671f5...', len(atlas_new) == 524308 and sha(atlas_new) == ATLAS_NEW_SHA)
    marker('stage1 inputs verified')

    X = os.path.join(JOB, 'x_in')
    if os.path.isdir(X):
        shutil.rmtree(X)
    _, rep = RC.extract_cia(SHELL, X)
    out('extract input:', [(i, n) for i, n, _ in rep])
    TREE1, TREE2 = os.path.join(JOB, 'tree_c1'), os.path.join(JOB, 'tree_c2')
    for d_, tgt in (('content1', TREE1), ('content2', TREE2)):
        if os.path.isdir(tgt):
            shutil.rmtree(tgt)
        shutil.copytree(os.path.join(X, d_), tgt)
    tmp = os.path.join(JOB, 'nulltest')
    os.makedirs(tmp, exist_ok=True)
    for ci, tr in ((1, TREE1), (2, TREE2)):
        rom = BUILD.make_romfs(tr, os.path.join(tmp, 'n%d.romfs' % ci))
        nb = splice(bytes(c.contents[ci]), open(rom, 'rb').read())
        check('null test content %d: unmodified tree -> make_romfs -> splice reproduces the input content byte for byte' % ci, nb == bytes(c.contents[ci]))
    shutil.rmtree(tmp, ignore_errors=True)
    marker('stage2 extracted + null tests')

    # (a) atlas
    fp = os.path.join(TREE2, *ATLAS_REL.split('/'))
    cur = open(fp, 'rb').read()
    check('(a) input DLC atlas %s: 524,308 B, sha256 a29b39a8... (our edited atlas = English 1.0.18 DLC)' % ATLAS_REL, len(cur) == 524308 and sha(cur) == ATLAS_OLD_SHA, sha(cur))
    open(fp, 'wb').write(atlas_new)

    # (b) banner
    bp = os.path.join(TREE1, BAN_REL)
    shipped = open(bp, 'rb').read()
    repro = run_stamp(os.path.join(JOB, 'stamp_repro_1018'), STAMP_OLD)
    check('(b) stamp tool "%s" reproduces the INPUT jpvoice costume banner byte for byte (%d B, sha256 %s)' % (STAMP_OLD, len(shipped), sha(shipped)[:16]), repro == shipped)
    newban = run_stamp(os.path.join(JOB, 'stamp_1019'), STAMP_NEW)
    check('new banner same length, differs', len(newban) == len(shipped) and newban != shipped)
    open(bp, 'wb').write(newban)
    rS, aS = decode_rgba8(shipped)
    rN, aN = decode_rgba8(newban)
    dm = (np.abs(rS.astype(int) - rN.astype(int)).max(axis=2) > 0) | (aS != aN)
    yy, xx = np.nonzero(dm)

    def outside(box):
        m = np.zeros(dm.shape, bool)
        m[box[1]:box[3] + 1, box[0]:box[2] + 1] = True
        return int((dm & ~m).sum())
    check('banner pixel diff: %d px, bbox x%d-%d y%d-%d, outside stamp box %d, outside drawable %d, alpha-0 changed %d' %
          (int(dm.sum()), xx.min(), xx.max(), yy.min(), yy.max(), outside(STAMP_BOX), outside(DRAW), int((dm & (aS == 0)).sum())),
          outside(STAMP_BOX) == 0 and outside(DRAW) == 0 and int((dm & (aS == 0)).sum()) == 0)
    marker('stage3 atlas + banner edited')

    # (c) build, version 1.1.3
    if os.path.exists(OUT):
        os.remove(OUT)
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(R, 'testimony_pipeline', 'build.py'), SHELL, OUT, '%d.%d.%d' % NEW_V,
                        '1=%s' % TREE1, '2=%s' % TREE2], capture_output=True, text=True, encoding='utf-8', errors='replace')
    out(r.stdout[-1200:], r.stderr[-800:])
    if r.returncode:
        raise SystemExit('build.py failed')
    oc = Cia(OUT)
    check('built TMD %s, 3 contents, indices/ids and title id == input' % (NEW_V,),
          oc.version() == NEW_V and oc.count == 3 and RC.content_indexes(oc) == RC.content_indexes(c) and RC.title_id(oc) == RC.title_id(c))
    check('built content 0 byte-identical to input (%d B)' % len(c.contents[0]), bytes(oc.contents[0]) == bytes(c.contents[0]))
    check('built NCCH flag bytes still 0x04', [oc.contents[i][0x18F] for i in range(3)] == [4, 4, 4])
    marker('stage4 built ' + OUT)

    # extracted-file comparison, output vs input
    OX = os.path.join(JOB, 'x_out')
    if os.path.isdir(OX):
        shutil.rmtree(OX)
    RC.extract_cia(OUT, OX)
    exp = {0: [], 1: [BAN_REL], 2: [ATLAS_REL]}
    for i in (0, 1, 2):
        oa, ob, df, n = trees_cmp(os.path.join(X, 'content%d' % i), os.path.join(OX, 'content%d' % i))
        out('   content %d: %d files; only-in-input %s only-in-output %s differing %s' % (i, n, oa, ob, df))
        check('output vs input content %d: differing files == %s, none added or removed' % (i, exp[i]), df == exp[i] and not oa and not ob)
    ta = RC.tree_files(os.path.join(OX, 'content2'))
    check('output atlas sha256 == Scarlet original', sha(open(ta[ATLAS_REL], 'rb').read()) == ATLAS_NEW_SHA)
    # against the English twin of this release
    check('English twin sha256 6e253701...', RC.sha256_file(EN_TWIN) == EN_TWIN_SHA)
    ec = Cia(EN_TWIN)
    check('English twin TMD (1,1,3), 3 contents', ec.version() == NEW_V and ec.count == 3)
    for i in (0, 1):
        check('jpvoice output content %d byte-identical to the English twin content %d (%d B)' % (i, i, len(ec.contents[i])), bytes(oc.contents[i]) == bytes(ec.contents[i]))
    EX = os.path.join(JOB, 'x_en')
    if os.path.isdir(EX):
        shutil.rmtree(EX)
    RC.extract_cia(EN_TWIN, EX)
    oa, ob, df, n = trees_cmp(os.path.join(EX, 'content2'), os.path.join(OX, 'content2'))
    nsound = sum(1 for x in df if x.startswith('sound/'))
    out('   content 2 English twin vs jpvoice output: %d files; differing %d (%d under sound/); only-en %s only-jp %s' % (n, len(df), nsound, oa, ob))
    out('   non-sound differing:', [x for x in df if not x.startswith('sound/')])
    check('content 2 vs English twin: exactly 22 files differ (the voice files, same count as 1.0.17/1.0.18), none under font/ (atlas identical)',
          not oa and not ob and len(df) == 22 and not [x for x in df if x.startswith('font/')])
    out('OK %s sha256 %s %d bytes' % (OUT, RC.sha256_file(OUT), os.path.getsize(OUT)))
    open(os.path.join(JOB, 'build_out.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
    marker('stage5 proofs done')


if __name__ == '__main__':
    main()
