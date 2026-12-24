# -*- coding: utf-8 -*-
"""v1.9l ROUND 2 hook data (SPEC _gaps/v19l/SPEC_v19l_r2.md), imported by fix_v19l.py. Read only on every input.
  1  HOOK_UI_CMN_BASE: LEFT_a UI_cmn_jpn.arc per game (sha per _gaps/issue1_20261007/RESULT_G2.md), asserted to differ
     from the SHIPPED arc only in the dtc_move_sub.gui member, at exactly the byte offsets of s61_build_left.log.
  2  place_jpn edits (entry level, whole shipped entry text -> the "Taken" name), cross-checked against CANDIDATES.tsv.
  3  juror overlay: every L_EXAM_*_MSG* entry the TRIM tree changes in the 8 gmds (expect 46), entry level, with the two
     `alt` wordings from edits_trim.tsv.
STOP list in STOPS_R2 (fix_v19l.py adds it to its own STOP conditions)."""
import csv, hashlib, os, re, sys
G = os.environ['TGAA_ROOT']
sys.path.insert(0, G + '/dlc_icons/tgaa2-en-patch')
sys.path.insert(0, G + '/testimony_pipeline')
sys.path.insert(0, G + '/_gaps/issue1_20261007/build_gui')
from dgs2tool.arc import parse_arc, build_arc_bytes      # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes                # noqa: E402
import pxwidth as P                                     # noqa: E402
import gfd2                                             # noqa: E402

W = G + '/Final/_new/v1.9l_work'
I1 = G + '/_gaps/issue1_20261007'
GAME = {'t1upd': 'TGAA1', 't2upd': 'TGAA2'}
STOPS_R2 = []
LOG = []


def say(s):
    LOG.append(s)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fresh(title, rel):
    return open(os.path.join(W, 'fresh_' + title, *rel.split('/')), 'rb').read()


# ------------------------------------------------------------------ 1 Move list arc (LEFT_a)
LEFT_A = {'t1upd': ('89d8d1f7c61107884a5dee6d31e9f4e938acfcb953ec50efb356bee77c618a3e',
                    [8, 260, 276, 280, 288, 17052, 17148, 17149, 42786], 16),
          't2upd': ('159555210feff7e2dee79e51f0394f94e0d0021308b80ffa9b594cd524cf8872',
                    [19008, 49366, 50178], 0)}
MOVE_SUB = 'UI/1_ig/13_dtc/dtc_move_sub.gui'
HOOK_UI_CMN_BASE = {}
for t, (want, offs_log, grow) in LEFT_A.items():
    p = '%s/build_gui/LEFT_a/%s/romfs/archive/UI_cmn_jpn.arc' % (I1, GAME[t])
    raw = open(p, 'rb').read()
    if sha(raw) != want:
        STOPS_R2.append('%s LEFT_a arc sha %s != RESULT_G2 %s' % (t, sha(raw), want))
    la = parse_arc(raw)
    sa = parse_arc(fresh(t, 'content0/archive/UI_cmn_jpn.arc'))
    if build_arc_bytes(la) != raw:
        STOPS_R2.append('%s LEFT_a arc does not null round-trip' % t)
    if [e.name for e in la['entries']] != [e.name for e in sa['entries']]:
        STOPS_R2.append('%s LEFT_a member list != shipped' % t)
    diff = []
    for a, b in zip(sa['entries'], la['entries']):
        if a.data != b.data or a.raw_name != b.raw_name or a.compressed != b.compressed:
            diff.append(b.name)
        elif a.stored_data != b.stored_data:
            diff.append(b.name + ' (stored bytes only)')
    if diff != [MOVE_SUB]:
        STOPS_R2.append('%s LEFT_a differs from shipped in %s, expected only %s' % (t, diff, MOVE_SUB))
    old = {e.name: e.data for e in sa['entries']}[MOVE_SUB]
    new = {e.name: e.data for e in la['entries']}[MOVE_SUB]
    # aligned byte diff as s61_build_left.log reports it (T1: the 16-byte float-pool insert at 42528 removed)
    if grow:
        ins = 42528
        if len(new) != len(old) + 16:
            STOPS_R2.append('%s dtc_move_sub size %d -> %d, expected +16' % (t, len(old), len(new)))
        al = new[:ins] + new[ins + 16:]
        inserted = new[ins:ins + 16]
    else:
        al, inserted = new, b''
    offs = [i for i in range(min(len(old), len(al))) if old[i] != al[i]]
    say('%s LEFT_a UI_cmn_jpn.arc sha %s (RESULT_G2 match %s); members differing from shipped: %s; dtc_move_sub %d -> %d B; '
        'aligned byte diff offsets %s (s61 log %s: %s); inserted %s'
        % (t, sha(raw)[:16], sha(raw) == want, diff, len(old), len(new), offs, offs_log, offs == offs_log, inserted.hex()))
    if offs != offs_log:
        STOPS_R2.append('%s dtc_move_sub byte diff %s != s61 log %s' % (t, offs, offs_log))
    if grow and inserted != bytes.fromhex('00000d43000000000000000000000000'):
        STOPS_R2.append('%s inserted block %s' % (t, inserted.hex()))
    HOOK_UI_CMN_BASE[t] = p

# ------------------------------------------------------------------ 2 place names
MSG = 'content0/archive/msg_cmn_jpn.arc'
PLACE_GMD = 'msg/place_jpn.gmd'
TAKEN = {
    't1upd': [('P1202', "Olive's Hospital Bed"), ('P0206 P0207', "Naruhodo's Office"), ('P0100 P2100', 'Supreme Court'),
              ('P0211 P1500', 'Pawnbrokery'), ('P0200', "Chief Justice's Office"), ('P1102', "Kazuma's (At Night)"),
              ('P0212', 'Storeroom'), ('P1500_1', 'Main Shop'), ('P1200_1', "Natsume's Lodgings"),
              ('P0101', '1st-Class Passageway')],
    't2upd': [('P0206 P0207', "Naruhodo's Office"), ('P0309', 'The Great Exhibition'), ('P0100 P2100', 'Supreme Court'),
              ('P1500', 'Pawnbrokery'), ('P0200', "Chief Justice's Office"), ('P1202', "Olive's Hospital Bed"),
              ('P0401', "Governor's Office"), ('P1301', "Drebber's Back Room"), ('P0305', "Drebber's Workshop"),
              ('P1201', "Shamspeare's Room"), ('P0217', 'Dover Quayside'), ('P1200_1', "Natsume's Lodgings"),
              ('P1302 P0303 P0308', 'Experiment Stage'), ('P0101', '1st-Class Passageway'),
              ('P0214', "Vigil's Hospital Bed"), ('P0501', 'Grouse Passageway')]}
cand = {}
for r in csv.DictReader(open(I1 + '/placenames/CANDIDATES.tsv', encoding='utf-8'), delimiter='\t'):
    cand[(r['game'], r['label'])] = r['current']
FONT02 = {}
for t in GAME:
    gb = [e.data for e in parse_arc(fresh(t, 'content0/archive/UI_cmn_jpn.arc'))['entries'] if e.name.endswith('font02_jpn.gfd')]
    assert len(gb) == 1
    fp = os.path.join(W, '_font02_%s.gfd' % t)
    open(fp, 'wb').write(gb[0])
    FONT02[t] = (P.advances(fp), gfd2.read(gb[0]))
PLACE_EDITS = []      # (title, rel, member, label, old, new)
PLACE_ROWS = []       # (title, label, old, new, w_pxwidth, w_gfd2)
n_lab = 0
for t, rows in TAKEN.items():
    ents = {e['label']: e['text'] for e in parse_gmd_bytes(
        {e.name: e.data for e in parse_arc(fresh(t, MSG))['entries']}[PLACE_GMD])['entries']}
    if len(TAKEN[t]) != sum(1 for k in cand if k[0] == GAME[t]):
        STOPS_R2.append('%s: %d taken rows vs %d CANDIDATES rows' % (t, len(TAKEN[t]), sum(1 for k in cand if k[0] == GAME[t])))
    for labs, new in rows:
        cur = cand.get((GAME[t], labs))
        if cur is None:
            STOPS_R2.append('%s %s not in CANDIDATES.tsv' % (t, labs))
            continue
        adv, g2 = FONT02[t]
        w1, w2 = P.px(new, adv), gfd2.width(new, g2)
        miss = [c for c in new if ord(c) not in g2['glyphs']]
        if w1 != w2 or w1 > 182 or miss:
            STOPS_R2.append('%s %s %r width %s/%s missing %s (limit 182, routes must agree)' % (t, labs, new, w1, w2, miss))
        for lab in labs.split():
            old = ents.get(lab)
            if old != cur:
                STOPS_R2.append('%s %s shipped text %r != CANDIDATES current %r' % (t, lab, old, cur))
                continue
            PLACE_EDITS.append((t, MSG, PLACE_GMD, lab, old, new))
            PLACE_ROWS.append((t, lab, old, new, w1, w2))
            n_lab += 1
say('place_jpn edits: %d labels (TGAA1 %d, TGAA2 %d); widest new name %d (font02, pxwidth == gfd2 on every row)'
    % (n_lab, sum(1 for r in PLACE_ROWS if r[0] == 't1upd'), sum(1 for r in PLACE_ROWS if r[0] == 't2upd'),
       max(r[4] for r in PLACE_ROWS)))

# ------------------------------------------------------------------ 3 juror overlay
TRIM = I1 + '/build_text/TRIM'
OVL = {'t1upd': ['_sce02_c102_0002', '_sce03_c102_0002', '_sce03_c105_0002', '_sce04_c202_0002', '_sce04_c205_0002'],
       't2upd': ['_sce01_c103_0020', '_sce01_c302_0020', '_sce02_c303_0020']}
ALT = {('_sce04_c202_0002', 'L_EXAM_02_MSG_UPDATE'), ('_sce03_c105_0002', 'L_EXAM_05_MSG_UPDATE')}
LAB_RE = re.compile(r'^L_EXAM_.*_MSG.*$')
alt_rows = {}
for r in csv.DictReader(open(I1 + '/build_text/edits_trim.tsv', encoding='utf-8'), delimiter='\t'):
    if (r['file'], r['label']) in ALT:
        alt_rows[(r['file'], r['label'])] = (r['chosen'].replace(' | ', '\r\n'), r['alt'].replace(' | ', '\r\n'))
if set(alt_rows) != ALT:
    STOPS_R2.append('alt rows found %s' % sorted(alt_rows))
OVL_EDITS = []        # (title, rel, None, label, old, new)
OVL_TRIM_BYTES = {}   # (title, rel) -> TRIM file bytes (cross-check for files with no alt entry)
for t, files in OVL.items():
    for f in files:
        rel = 'content0/script/_output/%s_jpn.gmd' % f
        tb = open('%s/%s/romfs/script/_output/%s_jpn.gmd' % (TRIM, GAME[t], f), 'rb').read()
        OVL_TRIM_BYTES[(t, rel)] = tb
        a = parse_gmd_bytes(fresh(t, rel))['entries']
        b = parse_gmd_bytes(tb)['entries']
        if [x['label'] for x in a] != [x['label'] for x in b]:
            STOPS_R2.append('%s label lists differ' % f)
            continue
        for x, y in zip(a, b):
            if x['text'] == y['text']:
                continue
            lab = x['label']
            if not LAB_RE.match(lab):
                STOPS_R2.append('%s %s: TRIM changes a non-overlay entry' % (f, lab))
                continue
            new = y['text']
            if (f, lab) in ALT:
                ch, al = alt_rows[(f, lab)]
                if new.count(ch) != 1:
                    STOPS_R2.append('%s %s: chosen text found %d times in TRIM entry' % (f, lab, new.count(ch)))
                    continue
                new = new.replace(ch, al)
                say('overlay ALT %s %s: %r -> %r' % (f, lab, ch, al))
            OVL_EDITS.append((t, rel, None, lab, x['text'], new))
say('overlay edits: %d entries in %d files (TGAA1 %d, TGAA2 %d); alt used for %d'
    % (len(OVL_EDITS), len({e[1] + e[0] for e in OVL_EDITS}), sum(1 for e in OVL_EDITS if e[0] == 't1upd'),
       sum(1 for e in OVL_EDITS if e[0] == 't2upd'), len(ALT)))
if len(OVL_EDITS) != 46:
    STOPS_R2.append('overlay edits %d != 46' % len(OVL_EDITS))

HOOK_TEXT_EDITS = PLACE_EDITS + OVL_EDITS
