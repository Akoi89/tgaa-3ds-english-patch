# -*- coding: utf-8 -*-
r"""v1.9t TGAA1 base update CIA: shipped TGAA1-base-3.4.2.cia + five one-entry text edits -> TGAA1-base-3.4.3.cia.

  1. shell = Final\_new\v1.9s\TGAA1-base-3.4.2.cia (== Final\_CURRENT, sha256 d61d9b52...), identified by TMD title id,
     content count and version, not by name.
  2. extract the shell, edit exactly five loose script/_output/*_jpn.gmd entries (prompt pages replaced by ONE page),
     assert every replacement hits once and nothing else in the gmd moved.
  3. stamp: .code "ENG 3.4.2" -> "ENG 3.4.3" (same 16-byte field, hashes repaired as build_v19q.py did) and TMD (3,4,2) -> (3,4,3)
     into an intermediate shell; testimony_pipeline\build.py then splices the new romfs into content 0 (NoCrypto plaintext
     splice, never 3dstool -ctf cxi) and repairs the header. Content 1 (manual) is the shell's.
  4. null test first: the same build with the UNEDITED tree must give content 0 == the stamped shell (shows the romfs rebuild is faithful).

    python -B -X utf8 build_v19t.py null|build
"""
import hashlib
import os
import re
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
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes   # noqa: E402

SCR = (os.environ['TGAA_WORK'] + r'\v19t')
SHELL = os.path.join(R, 'Final', '_new', 'v1.9s', 'TGAA1-base-3.4.2.cia')
SHELL_SHA = 'd61d9b52a2d15e0847c8d04c99c008a1bed6ae5b9e41ac3f048beca40be7b1ed'
FRESH = os.path.join(SCR, 'ex_shipped')
WORK = os.path.join(SCR, 'work_tree')
OUTD = os.path.join(SCR, 'out')
STAMPED = os.path.join(SCR, 'shell_stamped_3.4.3.cia')
OLD_V, NEW_V = (3, 4, 2), (3, 4, 3)
CODE_OFF = 0xD6B88
OLD_STAMP, NEW_STAMP = b'ENG 3.4.2\x00', b'ENG 3.4.3\x00'
SUB = os.path.join('script', '_output')

# (gmd file, label, line1, line2)
EDITS = [
    ('_sce00_c012_0001_jpn.gmd', 'L_POINT_START_0',
     "Show the court <E003 6><E338><E341>where in this print we see", "the 'significant detail' you alluded to!"),
    ('_sce00_c014_0008_jpn.gmd', 'L_POINT_START_0',
     "It's here somewhere.<E003 10> The clue that shows", "who really killed Dr Wilson is..."),
    ('_sce01_c005_0002_jpn.gmd', 'L_POINT_START_0',
     "Point out the telling signs of how the", "cabin door bolt was slid from outside!"),
    ('_sce02_c103_0006_jpn.gmd', 'L_POINT_START',
     "Where exactly in the omnibus could this", "potential extra passenger have been?"),
    ('_sce04_c204_0001_jpn.gmd', 'L_POINT_START_0',
     "If someone else killed the victim,<E003 6> indicate", "from where they could have fired the gun!"),
]
# two prompt pages: <E041 a b><E025 2.5><E008>..<E023><PAGE>\r\n<E041 a b><E025 2.5><E008>..<E023><PAGE>\r\n then <E800 n>
PAGES = re.compile(r'(<E041 \d+ \d+><E025 2\.5><E008>)(.*?)<E023><PAGE>\r\n\1(.*?)<E023><PAGE>\r\n(?=<E800 \d+>)', re.S)
LOG = []


def out(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    LOG.append(s)


def check(name, cond, detail=''):
    out('%s  %s %s' % ('PASS' if cond else 'FAIL', name, detail))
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


def edit_tree(tree):
    """Edit the five gmds in tree/script/_output. Returns a list of per-entry records."""
    recs = []
    for fn, label, l1, l2 in EDITS:
        p = os.path.join(tree, SUB, fn)
        raw = open(p, 'rb').read()
        g = parse_gmd_bytes(raw)
        check('%s null round trip' % fn, build_gmd_bytes(g) == raw)
        before = [(e['label'], e['text_hex']) for e in g['entries']]
        hits = [e for e in g['entries'] if e['label'] == label]
        check('%s: label %s once' % (fn, label), len(hits) == 1)
        e = hits[0]
        old = e['text']
        ms = list(PAGES.finditer(old))
        check('%s %s: the two-page prompt block matches exactly once' % (fn, label), len(ms) == 1)
        m = ms[0]
        check('%s %s: block sits before the E563/E307 tail (E307 present after it)' % (fn, label), '<E307' in old[m.end():])
        new_page = m.group(1) + l1 + '\r\n' + l2 + '<E023><PAGE>\r\n'
        new = old[:m.start()] + new_page + old[m.end():]
        e['text'] = new
        e['text_hex'] = new.encode('utf-8').hex()
        blob = build_gmd_bytes(g)
        g2 = parse_gmd_bytes(blob)
        changed = [a[0] for a, b in zip(before, [(x['label'], x['text_hex']) for x in g2['entries']]) if a != b]
        check('%s: exactly one entry changed (%s)' % (fn, label), changed == [label] and len(g2['entries']) == len(before) and g2['metadata'] == g['metadata'])
        open(p, 'wb').write(blob)
        recs.append(dict(file=fn, label=label, old_block=m.group(0), new_block=new_page, old_len=len(raw), new_len=len(blob)))
        out('   %s %s: old block %d chars -> new page %d chars; gmd %d -> %d bytes' % (fn, label, len(m.group(0)), len(new_page), len(raw), len(blob)))
    return recs


def code_of(c):
    exo, files = exefs_files(bytearray(c.contents[0]))
    return [bytes(c.contents[0][st:st + sz]) for i, n, st, sz in files if n == b'.code'][0]


def main(mode):
    os.makedirs(OUTD, exist_ok=True)
    check('shell sha256 d61d9b52', sha(SHELL) == SHELL_SHA)
    shell = Cia(SHELL)                                # re-parse verifies every content hash
    tid = RC.title_id(shell)
    check('shell TGAA1 update: title id 0004000e0014ad00, version 3.4.2, 2 contents', tid == 0x0004000e0014ad00 and shell.version() == OLD_V and shell.count == 2 and shell.indices == [0, 1], '%x %s %d' % (tid, shell.version(), shell.count))
    check('NEW version fits the 4-bit micro (%d <= 15)' % NEW_V[2], NEW_V[2] <= 15)
    stamped0 = stamp_ncch(shell.contents[0])
    sd = RC.diff_ranges(shell.contents[0], stamped0)
    out('stamp step: content0 changed ranges', [(hex(a), hex(b)) for a, b in sd])
    shell.write(STAMPED, replace={0: stamped0}, version=NEW_V)
    out('intermediate stamped shell written (version 3.4.3, .code ENG 3.4.3)')

    RC.extract_cia(SHELL, FRESH)
    F0 = os.path.join(FRESH, 'content0')
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(F0, WORK)
    if mode == 'build':
        recs = edit_tree(WORK)
        import json
        json.dump(recs, open(os.path.join(SCR, 'edit_records.json'), 'w'), indent=1)
        outp = os.path.join(OUTD, 'TGAA1-base-3.4.3.cia')
    else:
        outp = os.path.join(OUTD, 'null_3.4.3.cia')
    r = subprocess.run([sys.executable, '-I', os.path.join(R, 'testimony_pipeline', 'build.py'), STAMPED, outp, '3.4.3', '0=%s' % WORK],
                       capture_output=True, text=True)
    out(r.stdout[-600:], r.stderr[-300:])
    check('build.py rc 0', r.returncode == 0)
    oc = Cia(outp)
    check('output parses (every content hash verifies), 3.4.3, 2 contents, same title id, same content ids', oc.version() == NEW_V and oc.count == 2 and oc.indices == [0, 1] and oc.cids == shell.cids and RC.title_id(oc) == tid)
    check('content 1 (manual) byte-identical to shipped', oc.contents[1] == shell.contents[1])
    check('NCCH romfs superblock hash valid', ncch.verify(oc.contents[0])[0])
    if mode == 'null':
        eq = oc.contents[0] == stamped0
        out('NULL TEST: content 0 of the unedited rebuild == stamped shell content 0 :', eq, len(oc.contents[0]), len(stamped0))
        if not eq:
            d = RC.diff_ranges(stamped0, oc.contents[0])
            out('  differing ranges (first 20):', [(hex(a), hex(b)) for a, b in d[:20]], 'total', len(d))
        os.remove(outp)
        return
    a_, b_ = shell.contents[0], oc.contents[0]
    ro = struct.unpack_from('<I', bytearray(a_), 0x1B0)[0] * 0x200
    ranges = RC.diff_ranges(a_[:ro], b_[:ro])
    out('content 0 before the romfs: differing ranges', [(hex(x), hex(y)) for x, y in ranges])
    ca, cb = code_of(shell), code_of(oc)
    check('.code differs only in the stamp field; new reads ENG 3.4.3 once', cb.count(b'ENG 3.') == 1 and cb[CODE_OFF:CODE_OFF + 10] == NEW_STAMP and ca[:CODE_OFF] == cb[:CODE_OFF] and ca[CODE_OFF + 10:] == cb[CODE_OFF + 10:])
    out('size', os.path.getsize(outp), 'sha256', sha(outp))
    open(os.path.join(SCR, 'build_log.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
