# -*- coding: utf-8 -*-
"""v1.9n ROUND 1 (SPEC _gaps/v19n/SPEC_v19n_r1.md): 6 prompt-page gmds + 186 shout clips (option B, staged/).
Writes replacement files into fix_t1upd/content0, fix_t2upd/content0, fix_t2dlc/content2 (only changed files; whole
arcs where a member changed) from the fresh extractions of the SHIPPED v1.9m CIAs (fresh_*).

Asserted for every replacement: exists in the shipped tree (arc member found exactly once), differs from shipped,
staged sha256 == CLIPS.tsv, staged size == new_size, old member size == ours_old_size, new size <= jp_size.
Arcs: build_arc_bytes(parse_arc(shipped)) == shipped (null round trip), only the intended members replaced, every
other member byte-identical (data, stored bytes, raw name), arc size before/after == ARC_SIZES.tsv.
Text: staged gmd parses, null round trip, every entry but the intended one identical, the intended entry == shipped
with page 0 replaced by CHANGES.tsv new_text (and shipped page 0 == CHANGES old_text).

    python -B fix_v19n.py [--write]   -> fix_v19n_log.txt, clips_v19n.tsv
"""
import csv, hashlib, os, shutil, sys
G = os.environ['TGAA_ROOT']
sys.path.insert(0, G + '/dlc_icons/tgaa2-en-patch')
sys.path.insert(0, G + '/testimony_pipeline')
sys.stdout.reconfigure(encoding='utf-8')
from dgs2tool.arc import parse_arc, build_arc_bytes     # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes, build_gmd_bytes   # noqa: E402

W = G + '/Final/_new/v1.9n_work'
P = G + '/_gaps/v19n'
WRITE = '--write' in sys.argv
log = open(W + '/fix_v19n_log.txt', 'w', encoding='utf-8', newline='\n')
STOPS = []


def out(s=''):
    print(s)
    log.write(s + '\n')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def stop(s):
    STOPS.append(s)
    out('STOP: ' + s)


# set -> (fix dir name, fresh tree name, content dir, strip prefix from CLIPS path)
SETS = {'tgaa1_base': ('t1upd', 'fresh_t1upd', 'content0', ''),
        'tgaa2_base': ('t2upd', 'fresh_t2upd', 'content0', ''),
        'tgaa2_dlc': ('t2dlc', 'fresh_t2dlc', 'content2', 'romfs2/')}
EXPECT_CLIPS = {'tgaa1_base': 40, 'tgaa2_base': 65, 'tgaa2_dlc': 81}
EXPECT_ARCS = {'tgaa1_base': 22, 'tgaa2_base': 30, 'tgaa2_dlc': 18}
EXPECT_LOOSE = {'tgaa1_base': 0, 'tgaa2_base': 9, 'tgaa2_dlc': 4}

payload = {}        # (fixname, relpath-under-content) -> bytes
member_repl = {}    # (set, arcrel) -> {entry name: bytes}
loose_repl = {}     # (set, relpath) -> bytes
rows = []


def tree_path(set_, rel):
    fix, fresh, cdir, strip = SETS[set_]
    assert rel.startswith(strip)
    return os.path.join(W, fresh, cdir, *rel[len(strip):].split('/'))


# ------------------------------------------------------------------ audio
clips = [r for r in csv.DictReader(open(P + '/audio/CLIPS.tsv', encoding='utf-8'), delimiter='\t') if r['option'] == 'B']
out('CLIPS.tsv option B rows: %d (spec: 186)' % len(clips))
if len(clips) != 186:
    stop('option B rows != 186')
if any(r['default'] != 'yes' for r in clips):
    stop('a B row is not default=yes')
for s_ in SETS:
    n = sum(1 for r in clips if r['set'] == s_)
    out('  %s: %d clips (expect %d)' % (s_, n, EXPECT_CLIPS[s_]))
    if n != EXPECT_CLIPS[s_]:
        stop('%s clip count' % s_)
seen_keys = set()
for r in clips:
    s_ = r['set']
    stagedp = P + '/audio/' + r['path'].replace('\\', '/')
    assert 'staged_alt_A' not in stagedp and '/toitsume/' not in stagedp
    new = open(stagedp, 'rb').read()
    if sha(new) != r['sha256']:
        stop('staged sha != CLIPS.tsv: ' + stagedp)
    if len(new) != int(r['new_size']):
        stop('staged size != new_size: ' + stagedp)
    if len(new) > int(r['jp_size']):
        stop('new clip bigger than JP clip: ' + stagedp)
    loose = r['member'] == '(loose file)'
    key = (s_, r['arc'], r['member'])
    if key in seen_keys:
        stop('duplicate CLIPS row ' + str(key))
    seen_keys.add(key)
    if loose:
        old = open(tree_path(s_, r['arc']), 'rb').read()
        loose_repl[(s_, r['arc'])] = new
        tgt = r['arc']
    else:
        arcrel = r['arc']
        arc = parse_arc(open(tree_path(s_, arcrel), 'rb').read())
        hits = [e for e in arc['entries'] if e.name == r['member']]
        if len(hits) != 1:
            stop('member found %d times: %s::%s' % (len(hits), arcrel, r['member']))
            continue
        old = hits[0].data
        d = member_repl.setdefault((s_, arcrel), {})
        if r['member'] in d:
            stop('two writers for %s::%s' % (arcrel, r['member']))
        d[r['member']] = new
        tgt = arcrel + '::' + r['member']
    if len(old) != int(r['ours_old_size']):
        stop('old size %d != ours_old_size %s: %s' % (len(old), r['ours_old_size'], tgt))
    if old == new:
        stop('replacement identical to shipped: ' + tgt)
    if new[:4] != old[:4]:
        out('   note: first 4 bytes differ old/new for %s: %r %r' % (tgt, old[:4], new[:4]))
    rows.append((s_, tgt, sha(old), sha(new), len(old), len(new), int(r['jp_size']), r['jp_samples'], r['new_samples']))

# arcs
arc_rows = {}
for rr in csv.DictReader(open(P + '/audio/ARC_SIZES.tsv', encoding='utf-8'), delimiter='\t'):
    arc_rows[(rr['set'], rr['archive'])] = rr
for (s_, arcrel), repl in sorted(member_repl.items()):
    base_raw = open(tree_path(s_, arcrel), 'rb').read()
    base = parse_arc(base_raw)
    assert build_arc_bytes(base) == base_raw, 'arc does not round-trip: %s %s' % (s_, arcrel)
    nb = build_arc_bytes(base, repl)
    chk = parse_arc(nb)
    assert len(chk['entries']) == len(base['entries'])
    same = 0
    changed = []
    for a, b in zip(base['entries'], chk['entries']):
        assert a.name == b.name and a.raw_name == b.raw_name and a.extension_hash == b.extension_hash
        if b.name in repl:
            assert b.data == repl[b.name] and b.compressed == a.compressed
            changed.append(b.name.rsplit('/', 1)[-1])
        else:
            assert a.data == b.data and a.stored_data == b.stored_data
            same += 1
    ar = arc_rows[(s_, arcrel)]
    ok = (len(base_raw) == int(ar['arc_bytes_now']) and len(nb) == int(ar['arc_bytes_after'])
          and len(chk['entries']) == int(ar['members_total']) and len(repl) == int(ar['members_replaced']))
    out('arc %s %s: null round trip OK, %d members, %d replaced %s, %d byte-identical; %d -> %d bytes (%+d) '
        'ARC_SIZES now/after %s/%s %s; JP arc %s, after-JP %+d'
        % (s_, arcrel, len(chk['entries']), len(repl), changed, same, len(base_raw), len(nb), len(nb) - len(base_raw),
           ar['arc_bytes_now'], ar['arc_bytes_after'], 'MATCH' if ok else 'MISMATCH', ar['jp_arc_bytes'], len(nb) - int(ar['jp_arc_bytes'])))
    if not ok:
        stop('ARC_SIZES mismatch for %s %s' % (s_, arcrel))
    payload[(s_, arcrel[len(SETS[s_][3]):])] = nb
for (s_, rel), b in sorted(loose_repl.items()):
    payload[(s_, rel[len(SETS[s_][3]):])] = b
for s_ in SETS:
    na = sum(1 for (t, _) in member_repl if t == s_)
    nl = sum(1 for (t, _) in loose_repl if t == s_)
    out('%s: arcs %d (expect %d), loose files %d (expect %d)' % (s_, na, EXPECT_ARCS[s_], nl, EXPECT_LOOSE[s_]))
    if na != EXPECT_ARCS[s_] or nl != EXPECT_LOOSE[s_]:
        stop('%s arc/loose count' % s_)

# ------------------------------------------------------------------ text
out('')
chg = [r for r in csv.DictReader(open(P + '/text/CHANGES.tsv', encoding='utf-8'), delimiter='\t')
       if r['set'] == 'main' and not r['file'].startswith('[')]
out('CHANGES.tsv main rows (variants excluded): %d (spec: 6)' % len(chg))
if len(chg) != 6:
    stop('main CHANGES rows != 6')
text_files = []
for r in chg:
    game, _, rest = r['file'].partition('/')
    fix = 't1upd' if game == 'TGAA1' else 't2upd'
    rel = rest      # script/_output/<name>_jpn.gmd
    shipped_p = os.path.join(W, 'fresh_' + fix, 'content0', *rel.split('/'))
    staged_p = P + '/text/' + r['file']
    ship = open(shipped_p, 'rb').read()
    new = open(staged_p, 'rb').read()
    sd, nd = parse_gmd_bytes(ship), parse_gmd_bytes(new)
    assert build_gmd_bytes(sd) == ship, 'shipped gmd does not null round trip: ' + rel
    assert build_gmd_bytes(nd) == new, 'staged gmd does not null round trip: ' + rel
    assert sd['metadata'] == nd['metadata'] and len(sd['entries']) == len(nd['entries']), rel
    idx = int(r['entry_idx'])
    nbad = 0
    for a, b in zip(sd['entries'], nd['entries']):
        if a['index'] == idx:
            continue
        if a != b:
            nbad += 1
    ea, eb = sd['entries'][idx], nd['entries'][idx]
    assert ea['index'] == idx and ea['label'] == r['entry'] == eb['label'], (rel, ea['label'])
    old_t, new_t = r['old_text'].replace('\\r\\n', '\r\n'), r['new_text'].replace('\\r\\n', '\r\n')
    if not ea['text'].startswith(old_t):
        stop('shipped entry does not start with CHANGES old_text: ' + rel)
    tail = ea['text'][len(old_t):]
    if eb['text'] != new_t + tail:
        stop('staged entry != CHANGES new_text + shipped tail: ' + rel)
    if nbad:
        stop('%d other entries differ: %s' % (nbad, rel))
    if sha(ship) == sha(new):
        stop('staged gmd identical to shipped: ' + rel)
    out('gmd %s %s idx %d %s: other %d entries identical, intended entry == CHANGES; bytes %d -> %d; sha256 shipped %s staged %s'
        % (game, os.path.basename(rel), idx, r['entry'], len(sd['entries']) - 1, len(ship), len(new), sha(ship), sha(new)))
    payload[(fix, rel)] = new
    text_files.append((fix, rel, sha(ship), sha(new)))

# ------------------------------------------------------------------ outputs
out('')
for f in ('t1upd', 't2upd', 't2dlc'):
    n = sum(1 for (t, _) in payload if t == f) if False else None
by = {}
for (t, rel), b in payload.items():
    key = t if t in ('t1upd', 't2upd') else t
    by.setdefault(t, []).append(rel)
# audio payload keys use the set name; map to fix names
final = {}
for (t, rel), b in payload.items():
    fix = SETS[t][0] if t in SETS else t
    cdir = SETS[t][2] if t in SETS else 'content0'
    k = (fix, cdir + '/' + rel)
    if k in final:
        stop('two writers for %s' % (k,))
    final[k] = b
for fix in ('t1upd', 't2upd', 't2dlc'):
    fl = sorted(rel for (f, rel) in final if f == fix)
    out('replacement files %s: %d' % (fix, len(fl)))
    for f_ in fl:
        out('   ' + f_)
with open(W + '/clips_v19n.tsv', 'w', encoding='utf-8', newline='') as fh:
    fh.write('set\ttarget\tshipped_sha256\tnew_sha256\tshipped_bytes\tnew_bytes\tjp_bytes\tjp_samples\tnew_samples\n')
    for r in rows:
        fh.write('\t'.join(str(x) for x in r) + '\n')
with open(W + '/text_v19n.tsv', 'w', encoding='utf-8', newline='') as fh:
    fh.write('fix\trel\tshipped_sha256\tnew_sha256\n')
    for r in text_files:
        fh.write('\t'.join(r) + '\n')
out('STOP conditions: %d' % len(STOPS))
if WRITE and not STOPS:
    for fix in ('t1upd', 't2upd', 't2dlc'):
        d = os.path.join(W, 'fix_' + fix)
        if os.path.isdir(d):
            shutil.rmtree(d)
    for (fix, rel), b in sorted(final.items()):
        p = os.path.join(W, 'fix_' + fix, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(b)
    out('wrote %d files into fix_*/' % len(final))
else:
    out('nothing written (%s)' % ('dry run' if not WRITE else 'STOPPED'))
