# -*- coding: utf-8 -*-
"""Rebuild the TGAA1 Episode 1 opening narration at natural speed and full
quality, for the new (lengthened) page windows.

    python -B rebuild_narration.py

Reuses split_narration.py's OWN split-point logic (find_gap, TEXT_SPLIT,
TIME_SPLIT, WHOLE_ON_FIRST, PAIRS) so the cut points are exactly the ones
recorded in _sdl/eng_halves.json. The only two things that differ from
split_narration.py's own --apply: NO atempo (compress() is never called) and
NO rate lowering (fit() is never called) -- the new opMessage01.gui / SDL
timeline (make_edit.py) already lengthened every page window to fit the
UNCOMPRESSED half, so both halves are written at Capcom's own donor rate
(32728 Hz, verified per pair below) end to end. Edge trim and the mid-cut
fade still run exactly as split_narration.build()/soften() do.

Writes into TREE (a copy of TGAA1-base-3.3.2-quality/content0):
  sound/stream/voice/wav/01000_000{10..105}_nrt.mca  (20 files)
  sound/stream/voice/go_nrt_voice.stqr                (synced rows)
  archive/UI_opdemo01_jpn.arc                         (replaced, see below)
"""
import json
import os
import re
import shutil
import struct
import sys

import numpy as np

TP = (os.environ['TGAA_ROOT'] + r'\testimony_pipeline')
sys.path.insert(0, TP)
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\audio_tools'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import split_narration as SN                          # noqa: E402
import mca                                             # noqa: E402
import gmdwalk                                          # noqa: E402
from dgs2tool.arc import parse_arc                      # noqa: E402
from dgs2tool.gmd import parse_gmd_bytes                # noqa: E402

# The real Japanese TGAA1 romfs -- split_narration.py's own I.JP points at a
# scratch path (tut/t1jap/romfs) that no longer exists on this machine.
SN.I.JP = os.path.join(
    (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\basegame\rom'), 'sound', 'stream', 'voice')

QUALITY_TREE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.2-quality\content0')
TREE = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.2-narration\content0')
WAV_OUT = os.path.join(TREE, 'sound', 'stream', 'voice', 'wav')
STQR_OUT = os.path.join(TREE, 'sound', 'stream', 'voice', 'go_nrt_voice.stqr')
# 2026-09-23, v1.9a: repointed from out_textfix (the pre-v1.9a timeline, the
# one with the unnatural pauses) to pacing\out (the approved re-paced
# timeline, md5 37888fe84469a3299bb4f5fea19bb6bd -- see
# _sdl\pacing\FINDINGS.md and pacing\out\EDIT_SUMMARY.txt) so a future rerun
# of this script does not put the old gui back. out_textfix itself is
# untouched and still on disk as a record of the pre-v1.9a state; it is no
# longer read by anything.
#
# Original comment (still true of what built out_textfix, kept for context):
# out_textfix was rebuilt by make_edit.py directly from THIS tree's own
# arc/gui (--arc/--gui pointed at -quality's own UI_opdemo01_jpn.arc, whose
# gui carries an extra PosY param -- Capcom's own English update, not our
# edit -- absent from the raw cartridge gui the script's defaults use). Using
# the tree's own arc/gui as source means make_edit.py's key remap runs over
# ALL of its keys (incl. PosY's 9), so nothing is silently dropped, and its
# own output arc already IS the ready-to-ship update-tree arc (its "22 other
# members byte-identical" check is against this same tree, not the
# cartridge). pacing\out\UI_opdemo01_jpn.arc was itself rebuilt from the
# same -quality tree's pre-edit arc (23 other members byte-identical, per
# FINDINGS.md), so this swap changes only which page-timing edit is applied,
# not the rebuild method.
EDIT_OUT_DIR = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_sdl\pacing\out')
ARC_SRC = os.path.join(EDIT_OUT_DIR, 'UI_opdemo01_jpn.arc')
ARC_OUT = os.path.join(TREE, 'archive', 'UI_opdemo01_jpn.arc')
HALVES_JSON = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_sdl\eng_halves.json')
EDIT_SUMMARY = os.path.join(EDIT_OUT_DIR, 'EDIT_SUMMARY.txt')
FPS = 30

BS = chr(92)


def stqr_names(blob):
    pat = ('sound' + BS + 'stream' + BS + 'voice' + BS + 'wav' + BS).encode()
    return [m.group(0).decode().split(BS)[-1]
            for m in re.finditer(re.escape(pat) + rb'[ -~]+', blob)]


def parse_window_frames():
    """win_new per stream, from EDIT_SUMMARY.txt's own table (30 fps)."""
    win = {}
    for line in open(EDIT_SUMMARY, encoding='utf-8'):
        m = re.match(r'\s*(\d{5})\s+([\d.]+)\s+(\d+)\s+([\d.]+)\s+(\d+)\s+([+-]\d+)', line)
        if m:
            win[m.group(1)] = int(m.group(5))
    return win


def corr(a, b):
    n = min(len(a), len(b))
    if n < 2:
        return 1.0
    a = np.asarray(a[:n], dtype=np.float64)
    b = np.asarray(b[:n], dtype=np.float64)
    a -= a.mean(); b -= b.mean()
    da, db = np.linalg.norm(a), np.linalg.norm(b)
    if da == 0 or db == 0:
        return 1.0
    return float(np.dot(a, b) / (da * db))


def load_sentences_from_tree(tree):
    """Fill SN.SENTENCES from the shipped page text (msg/opdemo01_jpn.gmd
    inside this tree's own archive/msg_cmn_jpn.arc), the way
    split_narration.load_sentences() does from its own (missing) scratch
    build path. MUST-FIX 2026-09-23: SN.load_sentences() is a no-op on this
    machine (its build/sp2/romfs00 path doesn't exist), which silently
    disabled TEXT_SPLIT for 00030/00080/00090 and let 00090 land on a
    mid-clause dip (rms 365) instead of the real clause-boundary silence."""
    arc_path = os.path.join(tree, 'archive', 'msg_cmn_jpn.arc')
    a = parse_arc(open(arc_path, 'rb').read())
    d = {e.name: e.data for e in a['entries']}
    g = parse_gmd_bytes(d['msg/opdemo01_jpn.gmd'])
    entries = {(e['label'] or '#%d' % i): e['text'] for i, e in enumerate(g['entries'])}
    labs = sorted(entries)
    for i, k in enumerate(range(10, 110, 5)):
        t = gmdwalk.visible(entries[labs[i]])
        if t:
            SN.SENTENCES['01000_%05d_nrt' % k] = t


def main():
    # 2026-09-23, v1.9a Ninth pass: REFUSING TO RUN. Three of this script's
    # 10 pairs (01000_00030/35, 00080/85, 00100/105 -- Episode 2 opening
    # narration pages 3, 8, 10) were re-split onto real pauses by
    # model_tests\_t2splits\resplit_fullrate.py, using a manually chosen
    # in-pause anchor time (quiet_run: expand from the anchor until the 5 ms
    # RMS mean drops <= QUIET_OK on both sides, no squeeze constraint, no
    # fade). THIS script still finds those same three splits through
    # TEXT_SPLIT ('01000_00030_nrt'/'01000_00080_nrt', the mid-word text
    # fractions being replaced) and the unconstrained find_gap() acoustic
    # search (00100, squeeze-scored against slot size). Repointing a data
    # path is not enough here: reproducing the re-split set needs the SAME
    # anchor times and the SAME quiet-run algorithm as resplit_fullrate.py
    # for exactly these three pairs while leaving the other seven on
    # TEXT_SPLIT/find_gap -- not a small change, and doing it wrong would
    # silently regress v1.9a back to the mid-word cuts on a routine rerun.
    # Until that merge is done, the authoritative rebuild for these three
    # pairs is model_tests\_t2splits\resplit_fullrate.py (out\), not this
    # script. Pre-refusal state backed up to
    # rebuild_narration.py.bak_pre_v19a_resplit.
    raise SystemExit(
        "rebuild_narration.py refuses to run: 01000_00030/35, 00080/85 and "
        "100/105 were re-split by model_tests\\_t2splits\\resplit_fullrate.py "
        "(pages 3, 8, 10, onto real pauses) and this script's own "
        "TEXT_SPLIT/find_gap logic would put the old mid-word cuts back for "
        "those three pairs. See the comment above main() before changing this.")
    load_sentences_from_tree(QUALITY_TREE)
    assert len(SN.SENTENCES) == 10, SN.SENTENCES
    halves = json.load(open(HALVES_JSON, encoding='utf-8'))
    win_new = parse_window_frames()
    os.makedirs(WAV_OUT, exist_ok=True)

    updates = {}
    rows = []
    for h in halves:
        first, second = h['first'], h['second']
        ha = mca.parse(os.path.join(SN.I.JP, 'wav', first + '.mca'))
        hb = mca.parse(os.path.join(SN.I.JP, 'wav', second + '.mca'))
        rate = ha['rate']
        assert hb['rate'] == rate, (first, second, ha['rate'], hb['rate'])
        da, db = ha['samples'] / rate, hb['samples'] / rate
        pcm = SN.I.trim_edges(SN.I.decode(
            os.path.join(SN.I.PC, first + '_eng.sngw'), rate))

        frac = None
        if first in SN.TIME_SPLIT:
            frac = SN.TIME_SPLIT[first] / (len(pcm) / rate)
        elif first in SN.TEXT_SPLIT:
            whole = SN.SENTENCES.get(first)
            if whole:
                frac = SN.text_fraction(SN.TEXT_SPLIT[first], whole)
        assert first not in SN.WHOLE_ON_FIRST, \
            'WHOLE_ON_FIRST is expected empty (reverted); honour split_narration as-is'

        gs, ge, lvl = SN.find_gap(pcm, rate, da, db, frac=frac)
        f_end, f_start = gs / len(pcm), ge / len(pcm)
        c1, c2 = int(len(pcm) * f_end), int(len(pcm) * f_start)

        # keep the RAW (pre-internal-trim, pre-soften) master spans for the
        # corr check below -- correlating against `seg` itself (its own
        # processed input) only proves ADPCM round-trip fidelity; the master
        # span independently proves the split/slice landed on the right audio.
        master_span_1, master_span_2 = pcm[:c1], pcm[c2:]
        s1 = SN.I.trim_edges(pcm[:c1])
        s2 = SN.I.trim_edges(pcm[c2:])
        rough_cut = lvl > SN.QUIET_OK
        s1 = SN.soften(s1, rate, head=False, tail=rough_cut)
        s2 = SN.soften(s2, rate, head=rough_cut, tail=False)

        for nm, seg, jp_len, master_span in ((first, s1, da, master_span_1),
                                              (second, s2, db, master_span_2)):
            blob, n, _ = SN.build(nm, seg, rate)
            updates[nm] = (len(blob), n, rate)
            dur = n / rate
            frames = win_new.get(nm[6:11])
            fits = frames is not None and dur <= frames / FPS
            # decode the way the game reads (mca.parse/decode, +0x34) and
            # correlate against the corresponding span of the English MASTER
            # (pre-trim, pre-soften), not against seg (its own input)
            hh = mca.parse_bytes(blob)
            dec = mca.decode(hh)
            c = corr(dec, master_span)
            rows.append((nm, jp_len, dur, rate, frames, fits, c))
            open(os.path.join(WAV_OUT, nm + '.mca'), 'wb').write(blob)

        print('  %-16s split %5.2f-%5.2fs rms %5.0f | %s %.2fs @%d | %s %.2fs @%d'
              % (first[6:], gs / rate, ge / rate, lvl,
                 first[6:11], len(s1) / rate, rate,
                 second[6:11], len(s2) / rate, rate))

    # --- sync go_nrt_voice.stqr -------------------------------------------
    b = bytearray(open(STQR_OUT, 'rb').read())
    names = stqr_names(bytes(b))
    hit = 0
    old_rows = {}
    for i, nm in enumerate(names):
        if nm not in updates:
            continue
        o = 0x1C + i * 36
        old_rows[nm] = struct.unpack_from('<4I', b, o)   # size, samples, channels, rate
        s, n, r = updates[nm]
        struct.pack_into('<II', b, o, s, n)
        struct.pack_into('<I', b, o + 12, r)
        hit += 1
    assert hit == 20, 'expected 20 .stqr rows synced, got %d' % hit
    open(STQR_OUT, 'wb').write(bytes(b))
    print('  go_nrt_voice.stqr: %d records synced' % hit)

    # --- row check: size == FILE length, samples, rate, channels ----------
    b2 = open(STQR_OUT, 'rb').read()
    row_ok = True
    for i, nm in enumerate(names):
        if nm not in updates:
            continue
        o = 0x1C + i * 36
        size, samples, channels, rate_r = struct.unpack_from('<4I', b2, o)
        fsize = os.path.getsize(os.path.join(WAV_OUT, nm + '.mca'))
        s, n, r = updates[nm]
        ok = (size == fsize == s and samples == n and rate_r == r
              and channels == old_rows[nm][2])
        row_ok &= ok
        if not ok:
            print('  ROW MISMATCH', nm, (size, fsize, s), (samples, n), (rate_r, r),
                  (channels, old_rows[nm][2]))
    print('  stqr row check:', 'PASS' if row_ok else 'FAIL')

    # --- replace UI_opdemo01_jpn.arc, after checking the other 22 members -
    sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
    from dgs2tool.arc import parse_arc
    old_blob = open(ARC_OUT, 'rb').read()
    new_blob = open(ARC_SRC, 'rb').read()
    old_arc = parse_arc(old_blob)
    new_arc = parse_arc(new_blob)
    old_e = {e.name: e.data for e in old_arc['entries']}
    new_e = {e.name: e.data for e in new_arc['entries']}
    changed_names = {'UI/2_doc/26_op/1/opMessage01.gui', 'UI/2_doc/26_op/1/opDemo01.4C0DB839'}
    assert set(old_e) == set(new_e), (sorted(set(old_e) ^ set(new_e)))
    mismatched = [n for n in old_e if n not in changed_names and old_e[n] != new_e[n]]
    if mismatched:
        raise SystemExit('STOP: %d members of the -sdl arc are not byte-identical to '
                          'this tree\'s own arc, not built from this tree: %s'
                          % (len(mismatched), mismatched))
    print('  UI_opdemo01_jpn.arc: %d other members byte-identical to this tree\'s own arc'
          % (len(old_e) - len(changed_names)))
    shutil.copy2(ARC_SRC, ARC_OUT)

    # --- report -------------------------------------------------------------
    print('\n%-16s %8s %8s %6s %6s %5s %6s' % ('stream', 'jp_len', 'new_dur', 'rate', 'win_f', 'fits', 'corr'))
    for nm, jp_len, dur, rate, frames, fits, c in rows:
        print('%-16s %8.3f %8.3f %6d %6s %5s %6.4f' % (nm, jp_len, dur, rate, frames, fits, c))
    assert all(r[5] for r in rows), 'not every half fits its new window'
    assert all(r[6] > 0.99 for r in rows), 'a rebuilt half correlates < 0.99 vs its master span'


if __name__ == '__main__':
    main()
