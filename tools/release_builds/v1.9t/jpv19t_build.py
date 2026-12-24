# -*- coding: utf-8 -*-
r"""v1.9t Japanese-voice TGAA1 base update CIA: old jpvoice TGAA1-base-3.4.2-jpvoice.cia + the five v1.9t English gmds
+ stamp "ENG 3.4.2" -> "ENG 3.4.3" + TMD (3,4,2) -> (3,4,3)  =  TGAA1-base-3.4.3-jpvoice.cia.

Same method as build_v19t.py (extract, replace, stamp .code, testimony_pipeline\build.py plaintext splice), reusing its
stamp_ncch(). The five gmds are COPIED from the v1.9t English CIA's extracted romfs (not re-edited), after asserting that
the old jpvoice gmds equal the shipped English 3.4.2 gmds (so a jpvoice base and an English base carried the same text).

    python -B -X utf8 jpv19t_build.py null|build
"""
import filecmp
import hashlib
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_v19t as B                      # noqa: E402  (stamp_ncch, constants; main() is guarded)
from build_v19t import R, RC, Cia, ncch, sha, check, out, SUB, EDITS, NEW_STAMP, CODE_OFF, code_of   # noqa: E402

SCR = (os.environ['TGAA_WORK'] + r'\jpv19t')
OLDJP = os.path.join(R, 'Final', '_new', 'v1.9s', 'jpvoice', 'TGAA1', 'TGAA1-base-3.4.2-jpvoice.cia')
OLDJP_SHA = '1219f581108103d384226fd7cfeebcfbf99b1075eca1703104f894e13484dceb'
EN342 = os.path.join(R, 'Final', '_new', 'v1.9s', 'TGAA1-base-3.4.2.cia')
EN343 = os.path.join(R, 'Final', '_new', 'v1.9t', 'TGAA1-base-3.4.3.cia')
EN343_SHA = 'ebebc59e9b589ee9e26e699ee17f720572ec7088e369b71755aac634642886c8'
OLD_V, NEW_V = (3, 4, 2), (3, 4, 3)
STAMPED = os.path.join(SCR, 'jpshell_stamped_3.4.3.cia')
OUTD = os.path.join(SCR, 'out')


def main(mode):
    os.makedirs(OUTD, exist_ok=True)
    check('old jpvoice sha256 1219f581', sha(OLDJP) == OLDJP_SHA)
    shell = Cia(OLDJP)
    tid = RC.title_id(shell)
    check('old jpvoice: title id 0004000e0014ad00, version 3.4.2, 2 contents', tid == 0x0004000e0014ad00 and shell.version() == OLD_V and shell.count == 2 and shell.indices == [0, 1], '%x %s %d' % (tid, shell.version(), shell.count))
    check('English 3.4.3 sha256 ebebc59e', sha(EN343) == EN343_SHA)
    stamped0 = B.stamp_ncch(shell.contents[0])
    sd = RC.diff_ranges(shell.contents[0], stamped0)
    out('stamp step: content0 changed ranges', [(hex(a), hex(b)) for a, b in sd])
    shell.write(STAMPED, replace={0: stamped0}, version=NEW_V)

    FRESH = os.path.join(SCR, 'ex_oldjp')
    WORK = os.path.join(SCR, 'work_tree')
    RC.extract_cia(OLDJP, FRESH)
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(os.path.join(FRESH, 'content0'), WORK)
    if mode == 'build':
        e342 = os.path.join(SCR, 'ex_en342'); e343 = os.path.join(SCR, 'ex_en343')
        RC.extract_cia(EN342, e342); RC.extract_cia(EN343, e343)
        for fn, label, l1, l2 in EDITS:
            p_old = os.path.join(WORK, SUB, fn)
            p_342 = os.path.join(e342, 'content0', SUB, fn)
            p_343 = os.path.join(e343, 'content0', SUB, fn)
            check('%s: old jpvoice gmd == shipped English 3.4.2 gmd' % fn, filecmp.cmp(p_old, p_342, shallow=False))
            check('%s: English 3.4.3 gmd differs from 3.4.2 (a real change)' % fn, not filecmp.cmp(p_342, p_343, shallow=False))
            shutil.copyfile(p_343, p_old)
        outp = os.path.join(OUTD, 'TGAA1-base-3.4.3-jpvoice.cia')
    else:
        outp = os.path.join(OUTD, 'null_jp_3.4.3.cia')
    r = subprocess.run([sys.executable, '-I', os.path.join(R, 'testimony_pipeline', 'build.py'), STAMPED, outp, '3.4.3', '0=%s' % WORK],
                       capture_output=True, text=True)
    out(r.stdout[-600:], r.stderr[-300:])
    check('build.py rc 0', r.returncode == 0)
    oc = Cia(outp)
    check('output parses (every content hash verifies), 3.4.3, 2 contents, same title id, same content ids', oc.version() == NEW_V and oc.count == 2 and oc.indices == [0, 1] and oc.cids == shell.cids and RC.title_id(oc) == tid)
    check('content 1 (manual) byte-identical to old jpvoice', oc.contents[1] == shell.contents[1])
    check('NCCH romfs superblock hash valid', ncch.verify(oc.contents[0])[0])
    if mode == 'null':
        eq = oc.contents[0] == stamped0
        out('NULL TEST: content 0 of the unedited rebuild == stamped old-jpvoice content 0 :', eq, len(oc.contents[0]), len(stamped0))
        if not eq:
            d = RC.diff_ranges(stamped0, oc.contents[0]) if len(stamped0) == len(oc.contents[0]) else 'length differs'
            out('  differing ranges (first 20):', d[:20] if d != 'length differs' else d)
        os.remove(outp)
        return
    ca, cb = code_of(shell), code_of(oc)
    check('.code differs only in the stamp field; new reads ENG 3.4.3 once', cb.count(b'ENG 3.') == 1 and cb[CODE_OFF:CODE_OFF + 10] == NEW_STAMP and ca[:CODE_OFF] == cb[:CODE_OFF] and ca[CODE_OFF + 10:] == cb[CODE_OFF + 10:])
    out('size', os.path.getsize(outp), 'sha256', sha(outp))


if __name__ == '__main__':
    main(sys.argv[1])
