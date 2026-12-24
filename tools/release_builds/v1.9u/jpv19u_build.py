# -*- coding: utf-8 -*-
r"""v1.9u Japanese-voice TGAA1 base update CIA: v1.9t jpvoice TGAA1-base-3.4.3-jpvoice.cia + the five v1.9u English gmds
+ stamp "ENG 3.4.3" -> "ENG 3.4.4" + TMD (3,4,3) -> (3,4,4)  =  TGAA1-base-3.4.4-jpvoice.cia.

Parametrized copy of jpv19t_build.py + build_v19t.py's stamp_ncch (originals untouched). Same method: extract, replace, stamp .code,
testimony_pipeline\build.py plaintext splice. The five gmds are COPIED from the v1.9u English CIA's extracted romfs, after asserting
(1) the old jpvoice gmds equal the shipped English 3.4.3 gmds and (2) the English 3.4.3 -> 3.4.4 romfs differs in exactly those five.

    python -B -X utf8 jpv19u_build.py null|build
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

SCR = (os.environ['TGAA_WORK'] + r'\v19u\jp')
OLDJP = os.path.join(R, 'Final', '_new', 'v1.9t', 'jpvoice', 'TGAA1', 'TGAA1-base-3.4.3-jpvoice.cia')
OLDJP_SHA = '7e50ee4dd38665853eb9c35d775c2ce0a28fed68fa850d289bba4c627b882227'
EN343 = os.path.join(R, 'Final', '_CURRENT', 'TGAA1-base-3.4.3.cia')
EN343_SHA = 'ebebc59e9b589ee9e26e699ee17f720572ec7088e369b71755aac634642886c8'
EN344 = os.path.join(R, 'Final', '_new', 'v1.9u', 'TGAA1-base-3.4.4.cia')
EN344_SHA = '3b7ad9ff356116a291d78fb577da8e8fd7c67387fb444c8d7685477e770b0ed1'
OLD_V, NEW_V = (3, 4, 3), (3, 4, 4)
CODE_OFF = 0xD6B88
OLD_STAMP, NEW_STAMP = b'ENG 3.4.3\x00', b'ENG 3.4.4\x00'
SUB = os.path.join('script', '_output')
FILES = ['_sce00_c013_0001_jpn.gmd', '_sce03_c105_0002_jpn.gmd', '_sce04_c002_0011_jpn.gmd',
         '_sce04_c002_0013_jpn.gmd', '_sce04_c002_0014_jpn.gmd']
STAMPED = os.path.join(SCR, 'jpshell_stamped_3.4.4.cia')
OUTD = os.path.join(SCR, 'out')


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


def stamp_ncch(blob):
    d = bytearray(blob)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytes(d[start:start + size])
        assert code.count(b'ENG 3.') == 1 and code[CODE_OFF:CODE_OFF + len(OLD_STAMP)] == OLD_STAMP, 'stamp not where it was'
        code = code[:CODE_OFF] + NEW_STAMP + code[CODE_OFF + len(NEW_STAMP):]
        assert code[CODE_OFF:CODE_OFF + len(NEW_STAMP)] == NEW_STAMP and len(code) == size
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


def main(mode):
    os.makedirs(OUTD, exist_ok=True)
    check('old jpvoice sha256 7e50ee4d', sha(OLDJP) == OLDJP_SHA)
    shell = Cia(OLDJP)
    tid = RC.title_id(shell)
    check('old jpvoice: title id 0004000e0014ad00, version 3.4.3, 2 contents', tid == 0x0004000e0014ad00 and shell.version() == OLD_V and shell.count == 2 and shell.indices == [0, 1], '%x %s %d' % (tid, shell.version(), shell.count))
    check('English 3.4.3 sha256 ebebc59e', sha(EN343) == EN343_SHA)
    check('English 3.4.4 sha256 3b7ad9ff', sha(EN344) == EN344_SHA)
    stamped0 = stamp_ncch(shell.contents[0])
    print('stamp step: content0 changed ranges', [(hex(a), hex(b)) for a, b in RC.diff_ranges(shell.contents[0], stamped0)])
    shell.write(STAMPED, replace={0: stamped0}, version=NEW_V)

    FRESH = os.path.join(SCR, 'ex_oldjp')
    WORK = os.path.join(SCR, 'work_tree')
    RC.extract_cia(OLDJP, FRESH)
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(os.path.join(FRESH, 'content0'), WORK)
    if mode == 'build':
        e343 = os.path.join(SCR, 'ex_en343'); e344 = os.path.join(SCR, 'ex_en344')
        RC.extract_cia(EN343, e343); RC.extract_cia(EN344, e344)
        diffs, ma, mb, na, nb = RC.tree_diff(os.path.join(e343, 'content0'), os.path.join(e344, 'content0'))
        want = sorted('script/_output/' + fn for fn in FILES)
        check('English 3.4.3 -> 3.4.4 romfs: %d vs %d files, differing == exactly the five gmds' % (na, nb), diffs == want and not ma and not mb, diffs)
        for fn in FILES:
            p_old = os.path.join(WORK, SUB, fn)
            p_343 = os.path.join(e343, 'content0', SUB, fn)
            p_344 = os.path.join(e344, 'content0', SUB, fn)
            check('%s: old jpvoice gmd == shipped English 3.4.3 gmd' % fn, filecmp.cmp(p_old, p_343, shallow=False))
            check('%s: English 3.4.4 gmd differs from 3.4.3 (a real change)' % fn, not filecmp.cmp(p_343, p_344, shallow=False))
            shutil.copyfile(p_344, p_old)
        outp = os.path.join(OUTD, 'TGAA1-base-3.4.4-jpvoice.cia')
    else:
        outp = os.path.join(OUTD, 'null_jp_3.4.4.cia')
    r = subprocess.run([sys.executable, '-I', os.path.join(R, 'testimony_pipeline', 'build.py'), STAMPED, outp, '3.4.4', '0=%s' % WORK],
                       capture_output=True, text=True)
    print(r.stdout[-600:], r.stderr[-300:])
    check('build.py rc 0', r.returncode == 0)
    oc = Cia(outp)
    check('output parses (every content hash verifies), 3.4.4, 2 contents, same title id, same content ids', oc.version() == NEW_V and oc.count == 2 and oc.indices == [0, 1] and oc.cids == shell.cids and RC.title_id(oc) == tid)
    check('content 1 (manual) byte-identical to old jpvoice', oc.contents[1] == shell.contents[1])
    check('NCCH romfs superblock hash valid', ncch.verify(oc.contents[0])[0])
    if mode == 'null':
        eq = oc.contents[0] == stamped0
        print('NULL TEST: content 0 of the unedited rebuild == stamped old-jpvoice content 0 :', eq, len(oc.contents[0]), len(stamped0))
        if not eq:
            d = RC.diff_ranges(stamped0, oc.contents[0]) if len(stamped0) == len(oc.contents[0]) else 'length differs'
            print('  differing ranges (first 20):', d[:20] if d != 'length differs' else d)
        os.remove(outp)
        return
    ca, cb = code_of(shell), code_of(oc)
    check('.code differs only in the stamp field; new reads ENG 3.4.4 once', cb.count(b'ENG 3.') == 1 and cb[CODE_OFF:CODE_OFF + 10] == NEW_STAMP and ca[:CODE_OFF] == cb[:CODE_OFF] and ca[CODE_OFF + 10:] == cb[CODE_OFF + 10:])
    print('size', os.path.getsize(outp), 'sha256', sha(outp))


if __name__ == '__main__':
    main(sys.argv[1])
