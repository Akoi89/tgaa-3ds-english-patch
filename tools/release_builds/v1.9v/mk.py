# -*- coding: utf-8 -*-
"""Build a txtcut-fix candidate CIA.   python -I mk.py <1|2> [--only label,label] [--nobuild]
Reads the ship tree extracted by extract_c0.py (ship1/ship2), rewrites the named pages in
archive/msg_cmn_jpn.arc, copies the tree to work<N>, restamps, rebuilds content 0 with
testimony_pipeline/build.py (plaintext NCCH splice), writes out/<name>.cia"""
import sys, os, re, shutil, subprocess, hashlib, struct
sys.stdout.reconfigure(encoding='utf-8')
R = os.environ['TGAA_ROOT']
W = (os.environ['TGAA_WORK'] + r'\fix_txtcut')
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, os.path.join(R, 'dlc_icons', 'tgaa2-en-patch'))
import pxwidth as PW
from dgs2tool.arc import parse_arc, build_arc_bytes
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes
from cia import Cia
import stamp_title_versions as stv

EOL = '\r\n'
G = int(sys.argv[1])
only = None
if '--only' in sys.argv:
    only = sys.argv[sys.argv.index('--only') + 1].split(',')
NOBUILD = '--nobuild' in sys.argv

CFG = {
    1: dict(ship=r'Final\_CURRENT\TGAA1-base-3.4.4.cia', tree=os.path.join(W, 'ship1', 'tree'), work=os.path.join(W, 'work1'),
            limit=355, out='TGAA1-base-3.4.5.cia', ver=(3, 4, 5), stamp='ENG 3.4.5',
            labels=['txtcut0_12_02_c0', 'txtcut4_12_0_c0', 'txtcut4_19_0_c0', 'txtcut4_19_0_c1']),
    2: dict(ship=r'Final\_CURRENT\TGAA2-base-1.0.32.cia', tree=os.path.join(W, 'ship2', 'tree'), work=os.path.join(W, 'work2'),
            limit=345, out='TGAA2-base-1.0.33.cia', ver=(3, 2, 1), stamp='ENG 1.0.33',
            labels=['txtcut4_14_01_c2']),
}[G]
LIMIT = CFG['limit']
gfd = os.path.join(W, 'font00_t%d.gfd' % G)
adv = PW.advances(gfd)
px = lambda s: PW.px(s.rstrip(), adv)


def greedy(prefix, body, limit):
    out, cur = [], ''
    for w in body.split():
        t = (cur + ' ' + w) if cur else w
        if px(prefix + t) <= limit or not cur:
            cur = t
        else:
            out.append(prefix + cur)
            cur = w
    if cur:
        out.append(prefix + cur)
    return out


def balanced(prefix, body, limit):
    """Same row count as greedy at `limit`, narrowest max width (avoids orphan last rows)."""
    rows = greedy(prefix, body, limit)
    n = len(rows)
    lo = max(px(prefix + w) for w in body.split())
    hi = limit
    while lo < hi:
        mid = (lo + hi) // 2
        if len(greedy(prefix, body, mid)) <= n:
            hi = mid
        else:
            lo = mid + 1
    return greedy(prefix, body, lo)


def new_text(label, old):
    rows = old.split(EOL)
    if label == 'txtcut0_12_02_c0':          # plain prose, two paragraphs; rejoin and re-wrap, keep the blank row
        assert rows[4] == '' and all(rows[i] for i in (0, 1, 2, 3, 5, 6, 7, 8))
        p1 = ' '.join(r.strip() for r in rows[0:4])
        p2 = ' '.join(r.strip() for r in rows[5:9])
        return EOL.join(balanced('', p1, LIMIT) + [''] + balanced('', p2, LIMIT))
    if label == 'txtcut4_12_0_c0':           # structured contract: drop the LEADING blank row only
        assert rows[0] == '' and rows[4] == ''
        return EOL.join(rows[1:])
    if label in ('txtcut4_19_0_c0', 'txtcut4_19_0_c1'):   # structured summary: drop the blank row between the two blocks
        assert rows[4] == ''
        return EOL.join(rows[:4] + rows[5:])
    if label == 'txtcut4_14_01_c2':          # structured autopsy form: drop the blank row before "Time of Death"
        assert rows[5] == '' and rows[6] == 'Time of Death'
        return EOL.join(rows[:5] + rows[6:])
    raise SystemExit('no rule for ' + label)


def words(t):
    return t.split()


arcp = os.path.join(CFG['tree'], 'archive', 'msg_cmn_jpn.arc')
arcb = open(arcp, 'rb').read()
archive = parse_arc(arcb)
assert build_arc_bytes(archive) == arcb
todo = [l for l in CFG['labels'] if only is None or l in only]
repl, table, found = {}, [], set()
for e in archive['entries']:
    if 'txtcut' not in e.name:
        continue
    gm = parse_gmd_bytes(e.data)
    assert build_gmd_bytes(gm) == e.data
    ch = False
    for ent in gm['entries']:
        if ent['label'] in todo and ent.get('text') is not None:
            old = ent['text']
            assert not re.search(r'<[^>]*>', old), 'tag in ' + ent['label']
            new = new_text(ent['label'], old)
            assert words(old) == words(new), 'WORDS CHANGED ' + ent['label']
            ent['text'] = new
            found.add(ent['label'])
            ch = True
            table.append((e.name, ent['label'], old, new))
    if ch:
        repl[e.name] = build_gmd_bytes(gm)
assert found == set(todo), (found, todo)
new_arc = build_arc_bytes(archive, repl)
print('arc %d -> %d bytes; members changed: %s' % (len(arcb), len(new_arc), {k: (len(next(x for x in archive['entries'] if x.name == k).data), len(v)) for k, v in repl.items()}))

# before/after table
lines = []
for member, label, old, new in table:
    for tag, t in (('BEFORE', old), ('AFTER', new)):
        rs = t.split(EOL)
        body = [px(r) for r in rs if r.strip() and not r.startswith(' ' * 40)]
        pad = [px(r) for r in rs if r.startswith(' ' * 40)]
        lines.append('%s %s %s: %d rows, max px %d%s' % (label, member, tag, len(rs), max(body), (' (+ right-aligned pad row %s)' % pad) if pad else ''))
        for i, r in enumerate(rs):
            lines.append('   %d %4d |%s|' % (i, px(r), r))
    lines.append('')
out_txt = os.path.join(W, 'before_after_t%d.txt' % G)
open(out_txt, 'w', encoding='utf-8').write('\n'.join(lines))
print('\n'.join(lines))
if NOBUILD:
    sys.exit(0)

# work tree
if os.path.isdir(CFG['work']):
    shutil.rmtree(CFG['work'])
shutil.copytree(CFG['tree'], CFG['work'])
open(os.path.join(CFG['work'], 'archive', 'msg_cmn_jpn.arc'), 'wb').write(new_arc)

shell = os.path.join(R, CFG['ship'])
sc = Cia(shell)
stamped = os.path.join(W, 'shell-stamped%d.cia' % G)
if G == 1:
    c0, old = stv.patch_code(sc.contents[0], CFG['stamp'])
    print('code stamp', old, '->', CFG['stamp'])
    sc.write(stamped, replace={0: c0}, version=CFG['ver'])
else:
    # TGAA2: stamp is painted in the title atlas inside romfs
    tex_rel = os.path.join('UI', '4_menu', '40_title', 'tex', 'title_jpn_01_BM_NOMIP_HQ.tex')
    shipped_tex = open(os.path.join(CFG['tree'], tex_rel), 'rb').read()
    # the _v17 'clean' atlas is stale (art changed since); stamp_tex zeroes and repaints only STAMP_REGION,
    # so stamping the SHIPPED atlas is the faithful route. Proof: restamping it with its own text is a no-op.
    rep, _ = stv.stamp_tex(shipped_tex, 'ENG 1.0.32')
    print('stamp_tex(shipped, ENG 1.0.32) == shipped title tex:', rep == shipped_tex)
    assert rep == shipped_tex
    newtex, _ = stv.stamp_tex(shipped_tex, CFG['stamp'])
    open(os.path.join(CFG['work'], tex_rel), 'wb').write(newtex)
    print('title tex restamped', CFG['stamp'])
    sc.write(stamped, version=CFG['ver'])
os.makedirs(os.path.join(W, 'out'), exist_ok=True)
outp = os.path.join(W, 'out', CFG['out'])
r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'), stamped, outp, '.'.join(map(str, CFG['ver'])), '0=%s' % CFG['work']], capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-1500:])
if r.returncode:
    raise SystemExit('build.py failed')
os.remove(stamped)
h = hashlib.sha256(open(outp, 'rb').read()).hexdigest()
print('built', outp, os.path.getsize(outp), h)
