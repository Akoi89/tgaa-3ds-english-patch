# -*- coding: utf-8 -*-
r"""v1.9v Japanese-voice base update CIAs, both games (parametrized copy of jpv19u_build.py; original untouched).

  TGAA1: shipped jpvoice 3.4.4 + the 3.4.5 English msg_cmn_jpn.arc + stamp "ENG 3.4.4" -> "ENG 3.4.5" (.code) + TMD (3,4,4) -> (3,4,5)
  TGAA2: shipped jpvoice 1.0.32 + the 1.0.33 English msg_cmn_jpn.arc + the stamped 1.0.33 title atlas + TMD (3,2,0) -> (3,2,1)

Method (as v1.9u): extract, replace, testimony_pipeline\build.py plaintext NCCH splice. The new arc and atlas are COPIED from the
extracted staged English CIA, after asserting
  (1) English shipped -> staged romfs differs in exactly the arc (TGAA1) / the arc and the title atlas (TGAA2),
  (2) the old jpvoice arc (whole file) equals the shipped English arc, and for TGAA2 the old jpvoice atlas equals the shipped English atlas
      and stamp_tex(atlas, "ENG 1.0.32") == atlas, stamp_tex(atlas, "ENG 1.0.33") == the staged English atlas.

    python -B -X utf8 jpv19v_build.py 1|2 null|build
"""
import filecmp
import hashlib
import os
import shutil
import struct
import subprocess
import sys

R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                   # noqa: E402
import ncch                                           # noqa: E402
import rebuild_common as RC                           # noqa: E402
from patch_code_string import exefs_files, MU         # noqa: E402
import stamp_title_versions as stv                    # noqa: E402

CUR = os.path.join(R, 'Final', '_CURRENT')
NEW = os.path.join(R, 'Final', '_new', 'v1.9v')
ARC = os.path.join('archive', 'msg_cmn_jpn.arc')
TEX = os.path.join('UI', '4_menu', '40_title', 'tex', 'title_jpn_01_BM_NOMIP_HQ.tex')
CFG = {
    1: dict(g='TGAA1', tid=0x0004000e0014ad00,
            oldjp=os.path.join(CUR, 'jpvoice', 'TGAA1', 'TGAA1-base-3.4.4-jpvoice.cia'),
            oldjp_sha='714afc0f38fd96e28a2b64e1eb530c2f505f846c3cac2467eed9c7843e305975',
            enold=os.path.join(CUR, 'TGAA1-base-3.4.4.cia'), enold_sha='3b7ad9ff356116a291d78fb577da8e8fd7c67387fb444c8d7685477e770b0ed1',
            ennew=os.path.join(NEW, 'TGAA1-base-3.4.5.cia'), ennew_sha='97f2262f098f7815b41be244f17484bc9c541fca6991564a104c5eebc4501de1',
            oldv=(3, 4, 4), newv=(3, 4, 5), vstr='3.4.5', outname='TGAA1-base-3.4.5-jpvoice.cia',
            romfs_diff=['archive/msg_cmn_jpn.arc'], stamp=(b'ENG 3.4.4\x00', b'ENG 3.4.5\x00')),
    2: dict(g='TGAA2', tid=0x0004000e001ae200,
            oldjp=os.path.join(CUR, 'jpvoice', 'TGAA2', 'TGAA2-base-1.0.32-jpvoice.cia'),
            oldjp_sha='20a719f20deff7d9713e3c7bcaee432da72fc8942764b778f45a5832c3400b2c',
            enold=os.path.join(CUR, 'TGAA2-base-1.0.32.cia'), enold_sha='84c6b79034118e3f17a4987df1c5bfc26bb5ffa7cbb17dfad43cf0e0ddca2e7e',
            ennew=os.path.join(NEW, 'TGAA2-base-1.0.33.cia'), ennew_sha='b570790fccaacfa7fdda83ff9ae7b83abb98b7c1a191d9abd29e268407c344e3',
            oldv=(3, 2, 0), newv=(3, 2, 1), vstr='3.2.1', outname='TGAA2-base-1.0.33-jpvoice.cia',
            romfs_diff=['archive/msg_cmn_jpn.arc', 'UI/4_menu/40_title/tex/title_jpn_01_BM_NOMIP_HQ.tex'], stamp=None),
}
CODE_OFF = 0xD6B88


def check(name, cond, detail=''):
    print('%s  %s %s' % ('PASS' if cond else 'FAIL', name, detail), flush=True)
    if not cond:
        raise SystemExit('ASSERTION FAILED: ' + name)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def stamp_ncch(blob, old_stamp, new_stamp):
    d = bytearray(blob)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytes(d[start:start + size])
        assert code.count(b'ENG 3.') == 1 and code[CODE_OFF:CODE_OFF + len(old_stamp)] == old_stamp, 'stamp not where it was'
        code = code[:CODE_OFF] + new_stamp + code[CODE_OFF + len(new_stamp):]
        assert code[CODE_OFF:CODE_OFF + len(new_stamp)] == new_stamp and len(code) == size
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(code).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def code_of(c):
    exo, files = exefs_files(bytearray(c.contents[0]))
    return [bytes(c.contents[0][st:st + sz]) for i, n, st, sz in files if n == b'.code'][0]


def main(game, mode):
    C = CFG[game]
    SCR = (os.environ['TGAA_WORK'] + r'\v19v\jp%d') % game
    OUTD = os.path.join(SCR, 'out')
    os.makedirs(OUTD, exist_ok=True)
    STAMPED = os.path.join(SCR, 'jpshell_stamped.cia')
    check('old jpvoice sha256 %s' % C['oldjp_sha'][:8], sha(C['oldjp']) == C['oldjp_sha'])
    shell = Cia(C['oldjp'])
    tid = RC.title_id(shell)
    check('old jpvoice: title id %016x, version %s, 2 contents' % (C['tid'], C['oldv']), tid == C['tid'] and shell.version() == C['oldv'] and shell.count == 2 and shell.indices == [0, 1], '%x %s %d' % (tid, shell.version(), shell.count))
    check('English shipped sha256 %s' % C['enold_sha'][:8], sha(C['enold']) == C['enold_sha'])
    check('English staged sha256 %s' % C['ennew_sha'][:8], sha(C['ennew']) == C['ennew_sha'])
    if C['stamp']:
        stamped0 = stamp_ncch(shell.contents[0], *C['stamp'])
        print('stamp step: content0 changed ranges', [(hex(a), hex(b)) for a, b in RC.diff_ranges(shell.contents[0], stamped0)])
    else:
        stamped0 = shell.contents[0]                      # TGAA2: the stamp is a painted atlas inside the romfs, nothing in .code
    shell.write(STAMPED, replace={0: stamped0}, version=C['newv'])

    FRESH = os.path.join(SCR, 'ex_oldjp')
    WORK = os.path.join(SCR, 'work_tree')
    RC.extract_cia(C['oldjp'], FRESH)
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(os.path.join(FRESH, 'content0'), WORK)
    if mode == 'build':
        eo = os.path.join(SCR, 'ex_enold'); en = os.path.join(SCR, 'ex_ennew')
        RC.extract_cia(C['enold'], eo); RC.extract_cia(C['ennew'], en)
        diffs, ma, mb, na, nb = RC.tree_diff(os.path.join(eo, 'content0'), os.path.join(en, 'content0'))
        check('English shipped -> staged romfs: %d vs %d files, differing == exactly %s' % (na, nb, C['romfs_diff']), diffs == sorted(C['romfs_diff']) and not ma and not mb, diffs)
        p_old_arc = os.path.join(WORK, ARC)
        p_eo_arc = os.path.join(eo, 'content0', ARC)
        p_en_arc = os.path.join(en, 'content0', ARC)
        check('old jpvoice msg_cmn_jpn.arc (whole file) == shipped English msg_cmn_jpn.arc (%d B)' % os.path.getsize(p_old_arc), filecmp.cmp(p_old_arc, p_eo_arc, shallow=False))
        check('staged English arc differs from shipped (a real change): %d -> %d B' % (os.path.getsize(p_eo_arc), os.path.getsize(p_en_arc)), not filecmp.cmp(p_eo_arc, p_en_arc, shallow=False))
        shutil.copyfile(p_en_arc, p_old_arc)
        if game == 2:
            p_old_tex = os.path.join(WORK, TEX); p_eo_tex = os.path.join(eo, 'content0', TEX); p_en_tex = os.path.join(en, 'content0', TEX)
            check('old jpvoice title atlas == shipped English atlas (byte-identical)', filecmp.cmp(p_old_tex, p_eo_tex, shallow=False))
            tx = open(p_old_tex, 'rb').read()
            rep, _ = stv.stamp_tex(tx, 'ENG 1.0.32')
            check('stamp_tex(jpvoice atlas, "ENG 1.0.32") == jpvoice atlas', rep == tx)
            new, _ = stv.stamp_tex(tx, 'ENG 1.0.33')
            check('stamp_tex(jpvoice atlas, "ENG 1.0.33") == staged English atlas (so stamping here = copying)', new == open(p_en_tex, 'rb').read() and new != tx)
            open(p_old_tex, 'wb').write(new)
        outp = os.path.join(OUTD, C['outname'])
    else:
        outp = os.path.join(OUTD, 'null_jp.cia')
    r = subprocess.run([sys.executable, '-I', os.path.join(R, 'testimony_pipeline', 'build.py'), STAMPED, outp, C['vstr'], '0=%s' % WORK],
                       capture_output=True, text=True)
    print(r.stdout[-600:], r.stderr[-300:])
    check('build.py rc 0', r.returncode == 0)
    oc = Cia(outp)
    check('output parses (every content hash verifies), %s, 2 contents, same title id, same content ids' % (C['newv'],), oc.version() == C['newv'] and oc.count == 2 and oc.indices == [0, 1] and oc.cids == shell.cids and RC.title_id(oc) == tid)
    check('content 1 (manual) byte-identical to old jpvoice', oc.contents[1] == shell.contents[1])
    check('NCCH romfs superblock hash valid', ncch.verify(oc.contents[0])[0])
    if mode == 'null':
        eq = oc.contents[0] == stamped0
        print('NULL TEST: content 0 of the unedited rebuild == stamped old-jpvoice content 0 :', eq, len(oc.contents[0]), len(stamped0))
        if not eq:
            d = RC.diff_ranges(stamped0, oc.contents[0]) if len(stamped0) == len(oc.contents[0]) else 'length differs'
            print('  differing ranges (first 20):', d[:20] if d != 'length differs' else d)
        os.remove(outp)
        if not eq:
            raise SystemExit('NULL TEST FAILED')
        return
    ca, cb = code_of(shell), code_of(oc)
    if C['stamp']:
        check('.code differs only in the stamp field; new reads %s once' % C['stamp'][1][:-1].decode(), cb.count(b'ENG 3.') == 1 and cb[CODE_OFF:CODE_OFF + 10] == C['stamp'][1] and ca[:CODE_OFF] == cb[:CODE_OFF] and ca[CODE_OFF + 10:] == cb[CODE_OFF + 10:])
    else:
        check('.code unchanged (TGAA2 stamp is in the atlas)', ca == cb)
    print('size', os.path.getsize(outp), 'sha256', sha(outp))


if __name__ == '__main__':
    main(int(sys.argv[1]), sys.argv[2])
