# -*- coding: utf-8 -*-
"""build_rev3_t1.py : TGAA1 3.4.1 rev3 = the staged 3.4.1 (509e2a74) + <CNTR> on the 47 chapter plain labels (EDITS_t1.tsv chapter rows)
and NOTHING else (no data.gui edit, no title string change). Derived from eplabel3\\build_t1c.py minus the gui part.
Output: <TGAA_WORK>\\v19p\\out\\TGAA1-base-3.4.1.cia ; log build_rev3_t1_out.txt next to this script."""
import hashlib, os, shutil, struct, subprocess, sys
R = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_rebuild'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia
import ncch
import rebuild_common as RC
from patch_code_string import exefs_files
from dgs2tool.arc import parse_arc, build_arc_bytes
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes

SC = (os.environ['TGAA_WORK'] + r'\v19p')
SHELL = (os.environ['TGAA_WORK'] + r'\eplabel3\prev\TGAA1-base-3.4.1.cia')
SHELLSHA = '509e2a74af871ebee3897e5c10bf315f2fb97baa2d96d662d0400ed01108105d'
T1C = (os.environ['TGAA_WORK'] + r'\eplabel3\build\TGAA1-base-3.4.1-T1c.cia')
FRESH = os.path.join(SC, 'ex_t1_staged')
WORK = os.path.join(SC, 'work_t1')
OUTD = os.path.join(SC, 'out')
OUTP = os.path.join(OUTD, 'TGAA1-base-3.4.1.cia')
TSV = (os.environ['TGAA_WORK'] + r'\epsurvey\EDITS_t1.tsv')
MSG = os.path.join('archive', 'msg_cmn_jpn.arc')
UI = os.path.join('archive', 'UI_cmn_jpn.arc')
LOG = []


def out(*a):
    s = ' '.join(str(x) for x in a); print(s); LOG.append(s)


def check(name, cond, detail=''):
    out('%s  %s %s' % ('PASS' if cond else 'FAIL', name, detail))
    if not cond:
        raise SystemExit('ASSERTION FAILED: ' + name)


rows = []
for i, line in enumerate(open(TSV, encoding='utf-8').read().split('\n')):
    if i == 0 or not line.strip():
        continue
    f, label, old, new = line.split('\t')
    m = f.split('::')[1]
    if m != 'msg/title_jpn.gmd':
        rows.append((m, label, old.replace('\\r\\n', '\r\n'), new.replace('\\r\\n', '\r\n')))
check('47 chapter rows (title rows excluded)', len(rows) == 47, str(len(rows)))
check('every new = <CNTR> + old', all(n == '<CNTR>' + o for _, _, o, n in rows))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def main():
    os.makedirs(OUTD, exist_ok=True)
    check('shell = staged 3.4.1 sha 509e2a74..', sha(SHELL) == SHELLSHA)
    shell = Cia(SHELL)
    check('shell TGAA1 3.4.1, 2 contents', shell.version() == (3, 4, 1) and shell.count == 2)
    RC.extract_cia(SHELL, FRESH)
    F0 = os.path.join(FRESH, 'content0')
    msg_raw = open(os.path.join(F0, MSG), 'rb').read()
    msg = parse_arc(msg_raw)
    check('msg arc null round trip', build_arc_bytes(msg) == msg_raw)
    ents = {e.name: e for e in msg['entries']}
    repl = {}
    for member in sorted(set(r[0] for r in rows)):
        g = parse_gmd_bytes(ents[member].data)
        check('%s gmd null round trip' % member, build_gmd_bytes(g) == ents[member].data)
        byl = {en['label']: en for en in g['entries']}
        before = {en['label']: en['text_hex'] for en in g['entries']}
        for m, label, old, new in rows:
            if m == member:
                assert byl[label]['text'] == old, (label, byl[label]['text'], old)
                byl[label]['text'] = new
                byl[label]['text_hex'] = new.encode('utf-8').hex()
        blob = build_gmd_bytes(g)
        g2 = parse_gmd_bytes(blob)
        changed = sorted(en['label'] for en in g2['entries'] if en['text_hex'] != before[en['label']])
        check('%s: exactly its %d expected labels changed' % (member, sum(1 for r in rows if r[0] == member)), changed == sorted(r[1] for r in rows if r[0] == member) and g2['metadata'] == g['metadata'])
        assert changed == sorted(r[1] for r in rows if r[0] == member), (member, changed)
        repl[member] = blob
    msg_new = build_arc_bytes(msg, repl)
    chk = parse_arc(msg_new)
    same = sum(1 for a, b in zip(msg['entries'], chk['entries']) if a.name not in repl and a.data == b.data and a.stored_data == b.stored_data)
    check('msg arc: %d chapter gmds replaced (47 labels), %d others byte-identical' % (len(repl), same), same == len(msg['entries']) - len(repl) and len(repl) == 5)
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(F0, WORK)
    open(os.path.join(WORK, MSG), 'wb').write(msg_new)
    r = subprocess.run([sys.executable, '-I', os.path.join(R, 'testimony_pipeline', 'build.py'), SHELL, OUTP, '3.4.1', '0=%s' % WORK], capture_output=True, text=True)
    check('build.py rc 0', r.returncode == 0, r.stderr[-300:])
    oc = Cia(OUTP)
    check('CIA parses, 3.4.1, 2 contents, manual identical', oc.version() == (3, 4, 1) and oc.count == 2 and oc.contents[1] == shell.contents[1])
    check('NCCH superblock hash valid', ncch.verify(oc.contents[0])[0])
    a_, b_ = shell.contents[0], oc.contents[0]
    ro = struct.unpack_from('<I', bytearray(a_), 0x1B0)[0] * 0x200
    ranges = RC.diff_ranges(a_[:ro], b_[:ro])
    hf = [(0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)]
    check('outside romfs only size fields/hash differ', all(any(x >= lo and y <= hi for lo, hi in hf) for x, y in ranges), str(ranges))
    # .code stamp
    def code_of(c):
        exo, files = exefs_files(bytearray(c.contents[0]))
        idx, cs, cl = [(i, st, sz) for i, n, st, sz in files if n == b'.code'][0]
        return bytes(c.contents[0][cs:cs + cl])
    ca, cb = code_of(shell), code_of(oc)
    check('.code byte-identical to staged; stamp field "ENG 3.4.1"', ca == cb and cb[0xD6B88:0xD6B98].startswith(b'ENG 3.4.1\x00') and cb.count(b'ENG 3.') == 1)
    ver = os.path.join(SC, 'ex_t1_new')
    RC.extract_cia(OUTP, ver)
    d, ma, mb, na, nb2 = RC.tree_diff(F0, os.path.join(ver, 'content0'))
    check('extracted tree vs staged 3.4.1: only msg_cmn_jpn.arc differs (%d files), UI arc byte-identical' % na, [x.replace('\\', '/') for x in d] == ['archive/msg_cmn_jpn.arc'] and not ma and not mb, str((d, ma, mb)))
    check('UI_cmn_jpn.arc byte-identical to staged', open(os.path.join(ver, 'content0', UI), 'rb').read() == open(os.path.join(F0, UI), 'rb').read())
    d1, m1, m2, _, _ = RC.tree_diff(os.path.join(FRESH, 'content1'), os.path.join(ver, 'content1'))
    check('manual tree identical', not d1 and not m1 and not m2)
    # gmd edits identical to the rig-tested T1c build's msg arc
    t1c = os.path.join(SC, 'ex_t1c')
    RC.extract_cia(T1C, t1c)
    check('msg_cmn_jpn.arc byte-identical to the rig-tested T1c CIA msg arc (same 47 gmd edits)', open(os.path.join(t1c, 'content0', MSG), 'rb').read() == open(os.path.join(ver, 'content0', MSG), 'rb').read())
    check('T1c UI arc differs from rev3 UI arc (the nudge is NOT in rev3)', open(os.path.join(t1c, 'content0', UI), 'rb').read() != open(os.path.join(ver, 'content0', UI), 'rb').read())
    for p in (ver, t1c, FRESH, WORK):
        shutil.rmtree(p)
    out('size', os.path.getsize(OUTP))
    out('sha256 cia', sha(OUTP))
    open(os.path.join(R, 'Final', '_new', 'v1.9p_work', 'build_rev3_t1_out.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')


main()
