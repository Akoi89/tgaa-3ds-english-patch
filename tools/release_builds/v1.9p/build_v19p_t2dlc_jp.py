# -*- coding: utf-8 -*-
"""v1.9p STAGING, TGAA2 DLC JAPANESE-VOICE edition: shipped TGAA2-DLC-1.0.17-jpvoice.cia -> TGAA2-DLC-1.0.18-jpvoice.cia

  shipped  Final/_CURRENT/jpvoice/TGAA2/TGAA2-DLC-1.0.17-jpvoice.cia  (sha256 c198235e..., 40,323,456 B, NoCrypto form,
           TMD 1.1.1, 3 contents; contents 0 and 1 byte-identical to the English NoCrypto form, content 2 differs from it in
           22 sound files only; its font/ folder is byte-identical to the English DLC's)
  changes  ONLY (same as the English pair, build_v19p_t2dlc.py):
           content 2  font/font03_jpn_00_AM_NOMIP.tex  10 pixels (RULE below)
           content 1  dlc_costumepack_BM_NOMIP_HQ.tex  stamp "DLC 1.0.17" -> "DLC 1.0.18" (stamp_dlc_banners.py)
           TMD and ticket version 1.1.1 -> 1.1.2 (0x0412); content 0 untouched.

RULE: for H, E, F, for every x in the glyph's GFD cell where atlas row (cell y + 8) is 0 and row (cell y + 7, the bar) is
non-zero: bar level 15 -> 9 (153); fainter edge level v -> max(1, round(v*0.6)). Non-zero pixels are never changed.

Built with testimony_pipeline/build.py (NoCrypto: plaintext splice + superblock hash repair). Candidate goes to scratch;
verify_v19p_t2dlc_jp.py --stage copies it to Final/_new/v1.9p_work after every check passes.
    python -X utf8 -B build_v19p_t2dlc_jp.py
"""
import hashlib, os, shutil, subprocess, sys
import numpy as np

R = os.environ['TGAA_ROOT']
STAGE = os.path.join(R, 'Final', '_new', 'v1.9p_work')
sys.path.insert(0, STAGE)
import build_v19p_t2dlc as B                       # noqa: E402  (paths, constants, encode_a4_raw, run_stamp; main not run)
from cia import Cia                                  # noqa: E402
import rebuild_common as RC                            # noqa: E402
from ncch import splice, verify as ncch_verify         # noqa: E402
from a4 import decode_a4, dims as a4dims               # noqa: E402
from fontlib import gfd_parse                          # noqa: E402
from tex_rgba8 import decode_rgba8                     # noqa: E402
from PIL import Image                                  # noqa: E402
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
import build as BUILD                                  # noqa: E402  (testimony_pipeline/build.py: make_romfs)

SCR = B.SCR
SHELL = os.path.join(R, 'Final', '_CURRENT', 'jpvoice', 'TGAA2', 'TGAA2-DLC-1.0.17-jpvoice.cia')
SHELL_SHA = 'c198235ea0974cdc6d44951a89371998906de06058b80f4948e899fd9c37682d'
OUT = os.path.join(SCR, 'TGAA2-DLC-1.0.18-jpvoice.cia')
XJP = os.path.join(SCR, 'x_jp_shell')
TREE1, TREE2 = os.path.join(SCR, 'jp_tree_c1'), os.path.join(SCR, 'jp_tree_c2')
LOG = []


def out(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    LOG.append(s)


def check(name, cond, detail=''):
    out('%s  %s %s' % ('PASS' if cond else 'FAIL', name, detail))
    if not cond:
        raise SystemExit('ASSERTION FAILED: ' + name)


B.out = out        # B.run_stamp logs through B.out
B.check = check


def main():
    os.makedirs(SCR, exist_ok=True)
    got = RC.sha256_file(SHELL)
    c = Cia(SHELL)
    check('shipped jpvoice DLC sha256 c198235e..., 40,323,456 B', got == SHELL_SHA and os.path.getsize(SHELL) == 40323456, got)
    check('shipped jpvoice DLC: TMD (1,1,1), 3 contents, title 0004008c001ae200, all NCCH flag bytes 0x04 (NoCrypto form)',
          c.version() == (1, 1, 1) and c.count == 3 and RC.title_id(c) == 0x0004008C001AE200 and [c.contents[i][0x18F] for i in range(3)] == [4, 4, 4])
    _, rep = RC.extract_cia(SHELL, XJP)
    out('extract shipped jpvoice DLC:', [(i, n) for i, n, _ in rep])
    for d_, tgt in (('content1', TREE1), ('content2', TREE2)):
        if os.path.isdir(tgt):
            shutil.rmtree(tgt)
        shutil.copytree(os.path.join(XJP, d_), tgt)
    # null test: the unmodified trees must splice back to the shipped contents byte for byte
    tmp = os.path.join(SCR, 'nulltest')
    os.makedirs(tmp, exist_ok=True)
    for ci, tr in ((1, TREE1), (2, TREE2)):
        rom = BUILD.make_romfs(tr, os.path.join(tmp, 'n%d.romfs' % ci))
        nb = splice(bytes(c.contents[ci]), open(rom, 'rb').read())
        check('null test content %d: unmodified tree -> make_romfs -> splice reproduces the shipped content byte for byte' % ci, nb == bytes(c.contents[ci]))
    shutil.rmtree(tmp, ignore_errors=True)

    # ---- font03 atlas (content 2, loose file)
    fp, gp = (os.path.join(TREE2, *r.split('/')) for r in (B.FONT_REL, B.GFD_REL))
    ftex, gfd = open(fp, 'rb').read(), open(gp, 'rb').read()
    check('jpvoice font03 atlas 131092 B, sha bd38e893..., 512x512 (same as the English DLC and base game)',
          len(ftex) == 131092 and hashlib.sha256(ftex).hexdigest() == B.FONT_SHA_OLD and a4dims(ftex) == (512, 512))
    gf = gfd_parse(gfd)
    check('font03 GFD: declared size 13, 921 glyphs', gf['declared'] == 13.0 and gf['n'] == 921)
    for ch, (cx, cy, cw) in B.BAR_CELLS.items():
        gl = gf['glyphs'][ord(ch)]
        check('font03 %s GFD cell == (%d,%d,w%d,h15,page0)' % (ch, cx, cy, cw), (gl['x'], gl['y'], gl['w'], gl['h'], gl['page']) == (cx, cy, cw, 15, 0))
    old_atlas = np.asarray(decode_a4(ftex, 512, 512)).copy()
    for ch, (cx, cy, cw) in B.BAR_CELLS.items():
        bar = ''.join('%x' % (old_atlas[cy + 7, x] // 17) if old_atlas[cy + 7, x] else '.' for x in range(cx, cx + cw))
        check('font03 %s one-row bar %r' % (ch, bar), bar == B.BAR_ROW[ch])
    check('A4 codec round trip reproduces shipped bytes', B.encode_a4_raw(old_atlas // 17, 512, 512, ftex[:20]) == ftex)
    new_atlas = old_atlas.copy()
    changes = []
    for ch, (cx, cy, cw) in B.BAR_CELLS.items():
        for x in range(cx, cx + cw):
            v = int(old_atlas[cy + 7, x])
            if v and old_atlas[cy + 8, x] == 0:
                lvl = v // 17
                nl = 9 if lvl == 15 else max(1, int(round(lvl * 0.6)))
                new_atlas[cy + 8, x] = nl * 17
                changes.append((ch, x, cy + 8, 0, nl * 17))
    out('   changed pixels (glyph, x, y, old, new):', changes)
    check('rule yields exactly the expected 10-pixel list (== TGAA2 base and English DLC lists)', changes == B.EXPECTED)
    blob = B.encode_a4_raw(new_atlas // 17, 512, 512, ftex[:20])
    back = np.asarray(decode_a4(blob, 512, 512))
    ys, xs = np.nonzero(back != old_atlas)
    check('decode old vs new differs in exactly the listed pixels', sorted(zip(xs.tolist(), ys.tolist(), back[ys, xs].tolist())) ==
          sorted((x, y, n) for _, x, y, _, n in B.EXPECTED) and bool((old_atlas[ys, xs] == 0).all()))
    check('blob same length and 20 B header', len(blob) == len(ftex) and blob[:20] == ftex[:20])
    open(fp, 'wb').write(blob)

    # ---- content 1 banner restamp
    bp = os.path.join(TREE1, B.BAN_REL)
    shipped_ban = open(bp, 'rb').read()
    repro = B.run_stamp(os.path.join(SCR, 'stamp_jp', '_repro_1017'), B.STAMP_OLD)
    check('stamp tool "%s" reproduces the SHIPPED jpvoice costume banner byte for byte (%d B, sha256 %s)' % (B.STAMP_OLD, len(shipped_ban), hashlib.sha256(shipped_ban).hexdigest()[:16]), repro == shipped_ban)
    newban = B.run_stamp(os.path.join(SCR, 'stamp_jp', '_1018'), B.STAMP_NEW)
    check('new banner same length, differs', len(newban) == len(shipped_ban) and newban != shipped_ban)
    open(bp, 'wb').write(newban)
    rS, aS = decode_rgba8(shipped_ban)
    rN, aN = decode_rgba8(newban)
    dm = (np.abs(rS.astype(int) - rN.astype(int)).max(axis=2) > 0) | (aS != aN)
    yy, xx = np.nonzero(dm)

    def outside(box):
        m = np.zeros(dm.shape, bool)
        m[box[1]:box[3] + 1, box[0]:box[2] + 1] = True
        return int((dm & ~m).sum())
    check('banner pixel diff: %d px, bbox x%d-%d y%d-%d, outside stamp box %d, outside drawable %d, alpha-0 changed %d' %
          (int(dm.sum()), xx.min(), xx.max(), yy.min(), yy.max(), outside(B.STAMP_BOX), outside(B.DRAW), int((dm & (aS == 0)).sum())),
          outside(B.STAMP_BOX) == 0 and outside(B.DRAW) == 0 and int((dm & (aS == 0)).sum()) == 0)

    # ---- build
    if os.path.exists(OUT):
        os.remove(OUT)
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(R, 'testimony_pipeline', 'build.py'), SHELL, OUT, '1.1.2',
                        '1=%s' % TREE1, '2=%s' % TREE2], capture_output=True, text=True)
    out(r.stdout[-1200:], r.stderr[-800:])
    if r.returncode:
        raise SystemExit('build.py failed')
    oc = Cia(OUT)
    check('built version (1,1,2), 3 contents, indices/ids and title id == shipped',
          oc.version() == (1, 1, 2) and oc.count == 3 and RC.content_indexes(oc) == RC.content_indexes(c) and RC.title_id(oc) == RC.title_id(c))
    check('built content 0 byte-identical to shipped', bytes(oc.contents[0]) == bytes(c.contents[0]))
    out('OK %s sha256 %s %d bytes' % (OUT, RC.sha256_file(OUT), os.path.getsize(OUT)))


if __name__ == '__main__':
    main()
