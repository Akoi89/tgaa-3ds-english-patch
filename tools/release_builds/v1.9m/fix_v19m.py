# -*- coding: utf-8 -*-
"""v1.9m ROUND 1 (SPEC _gaps/v19m/SPEC_v19m_r1.md): picture fixes only. Writes replacement files into
fix_t1upd / fix_t2upd / fix_t1dlc (only changed files; whole arcs where a member changed), from the fresh
extractions of the SHIPPED v1.9l CIAs (fresh_*). The T2 title atlas restamp and the T1 DLC cover (#219) restamp
are done by the build scripts, not here.

Arcs: parse the shipped arc, assert build_arc_bytes(parsed) == shipped (null round trip), replace only the intended
members, re-parse and assert every other member is byte-identical (data, stored bytes, raw name).
Every replacement must: exist in the shipped tree, be the same length with the same 20-byte header, differ from
shipped, and (credit cards) match the sha256 in credits_new/ACCEPTED.txt.

    python -B fix_v19m.py [--write]   -> fix_v19m_log.txt, pics_v19m.tsv
"""
import hashlib, os, shutil, sys
G = os.environ['TGAA_ROOT']
sys.path.insert(0, G + '/dlc_icons/tgaa2-en-patch')
sys.path.insert(0, G + '/testimony_pipeline')
sys.stdout.reconfigure(encoding='utf-8')
from dgs2tool.arc import parse_arc, build_arc_bytes   # noqa: E402

W = G + '/Final/_new/v1.9m_work'
P = G + '/_gaps/v19m'
WRITE = '--write' in sys.argv
log = open(W + '/fix_v19m_log.txt', 'w', encoding='utf-8', newline='\n')
STOPS = []


def out(s=''):
    print(s)
    log.write(s + '\n')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fresh(title, rel):
    return open(os.path.join(W, 'fresh_' + title, *rel.split('/')), 'rb').read()


payload = {}      # (title, rel) -> bytes
member_repl = {}  # (title, rel) -> {member: bytes}
rows = []         # tsv rows
EXPECT = {'t1upd': 0, 't2upd': 0, 't1dlc': 0}


def check_pic(label, ship, new):
    if len(ship) != len(new):
        STOPS.append('%s: length %d -> %d' % (label, len(ship), len(new)))
    if ship[:20] != new[:20]:
        STOPS.append('%s: 20-byte header differs' % label)
    if ship == new:
        STOPS.append('%s: identical to shipped' % label)


def add_loose(title, rel, path, tag):
    new = open(path, 'rb').read()
    ship = fresh(title, rel)
    check_pic('%s %s' % (title, rel), ship, new)
    if (title, rel) in payload:
        STOPS.append('two writers for %s %s' % (title, rel))
    payload[(title, rel)] = new
    rows.append((tag, title, rel, '', os.path.relpath(path, G).replace(os.sep, '/'), sha(ship), sha(new), len(new)))


def add_member(title, arcrel, member_base, path, tag, expect_sha=None):
    new = open(path, 'rb').read()
    if expect_sha is not None and sha(new) != expect_sha:
        STOPS.append('%s: staged sha %s != expected %s' % (path, sha(new), expect_sha))
    arc = parse_arc(fresh(title, arcrel))
    hits = [e for e in arc['entries'] if e.name == member_base or e.name.endswith('/' + member_base)]
    if len(hits) != 1:
        STOPS.append('%s %s: member %s found %d times' % (title, arcrel, member_base, len(hits)))
        return
    e = hits[0]
    check_pic('%s %s::%s' % (title, arcrel, e.name), e.data, new)
    d = member_repl.setdefault((title, arcrel), {})
    if e.name in d:
        STOPS.append('two writers for %s::%s' % (arcrel, e.name))
    d[e.name] = new
    rows.append((tag, title, arcrel, e.name, os.path.relpath(path, G).replace(os.sep, '/'), sha(e.data), sha(new), len(new)))


TOG = 'content0/UI/3_mg/30_together/tex/'
# ---- TGAA1 update
pl = P + '/plates/UI/3_mg/30_together/tex/txt'
names = sorted(f for f in os.listdir(pl) if f.endswith('.tex'))
out('Dance plates dir: %d .tex files (spec: 74)' % len(names))
if len(names) != 74:
    STOPS.append('plates dir has %d files, expected 74' % len(names))
for f in names:
    add_loose('t1upd', TOG + 'txt/' + f, pl + '/' + f, 'T1 plate')
add_loose('t1upd', TOG + 'together_topic00_BM_NOMIP.tex', P + '/imgfix/30_v3_new.tex', 'T1 30')
add_loose('t1upd', TOG + 'together_topic02_BM_NOMIP.tex', P + '/imgfix/31_v3_new.tex', 'T1 31')
add_member('t1upd', 'content0/archive/evi3d_0_03_00_jpn.arc', 'item0_03_00_1_BM_NOMIP.tex', P + '/imgfix/187_new.tex', 'T1 187')
add_member('t1upd', 'content0/archive/evi3d_0_03_10_jpn.arc', 'item0_03_10_1_BM_NOMIP.tex', P + '/imgfix/189_new.tex', 'T1 189')
add_member('t1upd', 'content0/archive/place0101_jpn.arc', 'p0101_10_BM_NOMIP.tex', P + '/imgfix/195_new.tex', 'T1 195')
# credit cards (ACCEPTED.txt: arc, member name, staged path column is the literal 'tex$n' placeholder, sha256)
acc = [l.rstrip('\r\n').split('\t') for l in open(P + '/credits_new/ACCEPTED.txt', encoding='utf-8')
       if l.strip() and not l.startswith('#')]
out('ACCEPTED.txt rows: %d (spec: 45); staged-path column of row 1 = %r (placeholder; resolved as credits_new/tex/<member name>)'
    % (len(acc), acc[0][2]))
if len(acc) != 45:
    STOPS.append('ACCEPTED.txt has %d rows' % len(acc))
seen = set()
for arc, mem, _stagedcol, esha in acc:
    assert arc in ('archive/UI_credit_f_jpn.arc', 'archive/UI_credit_s_jpn.arc'), arc
    if mem in seen:
        STOPS.append('duplicate member %s' % mem)
    seen.add(mem)
    add_member('t1upd', 'content0/' + arc, mem, P + '/credits_new/tex/' + mem, 'T1 credit', expect_sha=esha)
# ---- TGAA2 update
add_loose('t2upd', TOG + 'together_topic00_BM_NOMIP.tex', P + '/imgfix/312_v3_new.tex', 'T2 312')
add_loose('t2upd', TOG + 'together_topic02_BM_NOMIP.tex', P + '/imgfix/313_v3_new.tex', 'T2 313')
add_loose('t2upd', TOG + 'together_topic03_BM_NOMIP.tex', P + '/imgfix/314_v3_new.tex', 'T2 314')
add_loose('t2upd', 'content0/UI/5_guide/50_tutorial/tex/guide_sce3_jpn_BM_NOMIP.tex', P + '/imgfix/422_v2_new.tex', 'T2 422')
# ---- TGAA1 DLC (content 4)
add_loose('t1dlc', 'content4/tex/aoc02_design_04_BM_NOMIP_HQ.tex', P + '/imgfix/234_new.tex', 'DLC 234')

# ------------------------------------------------------------------ arcs
for (title, rel), repl in sorted(member_repl.items()):
    base_raw = fresh(title, rel)
    base = parse_arc(base_raw)
    assert build_arc_bytes(base) == base_raw, 'arc does not round-trip: %s %s' % (title, rel)
    nb = build_arc_bytes(base, repl)
    chk = parse_arc(nb)
    assert len(chk['entries']) == len(base['entries'])
    same = 0
    for a, b in zip(base['entries'], chk['entries']):
        assert a.name == b.name and a.raw_name == b.raw_name and a.extension_hash == b.extension_hash
        if b.name in repl:
            assert b.data == repl[b.name] and b.compressed == a.compressed
        else:
            assert a.data == b.data and a.stored_data == b.stored_data
            same += 1
    out('arc %s %s: null round trip OK, %d members, %d replaced, %d byte-identical; %d -> %d bytes'
        % (title, rel, len(chk['entries']), len(repl), same, len(base_raw), len(nb)))
    if len(nb) > len(base_raw):
        out('   note: arc grew by %d bytes' % (len(nb) - len(base_raw)))
    payload[(title, rel)] = nb

out('')
for t in EXPECT:
    fl = sorted(r for (tt, r) in payload if tt == t)
    out('replacement files %s: %d' % (t, len(fl)))
    for f in fl:
        out('   ' + f)
out('picture rows: %d (T1 plates 74 + 2 topics + 3 evi/place + 45 credits = 124; T2 4; DLC 1)' % len(rows))
with open(W + '/pics_v19m.tsv', 'w', encoding='utf-8', newline='') as fh:
    fh.write('tag\ttitle\ttarget\tmember\tstaged\tshipped_sha256\tnew_sha256\tbytes\n')
    for r in rows:
        fh.write('\t'.join(str(x) for x in r) + '\n')
out('STOP conditions: %d' % len(STOPS))
for s in STOPS:
    out('  ' + s)
if WRITE and not STOPS:
    for t in EXPECT:
        d = os.path.join(W, 'fix_' + t)
        if os.path.isdir(d):
            shutil.rmtree(d)
    for (title, rel), b in sorted(payload.items()):
        p = os.path.join(W, 'fix_' + title, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(b)
    out('wrote %d files into fix_*/' % len(payload))
else:
    out('nothing written (%s)' % ('dry run' if not WRITE else 'STOPPED'))
