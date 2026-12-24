# -*- coding: utf-8 -*-
"""Restore full takes for the 27 TGAA2 base voice lines that had an internal
pause cut out of the middle (quality_audit_all.tsv, flags PAUSES_CUT_*), plus
full rate on 3 more streams confirmed NOT pause-cut.

    python -B restore_pauses.py            (build the 27 + the 3, verify, report --
                                             one run from -quality reproduces the
                                             shipped -pauses tree byte for byte)
    python -B restore_pauses.py --check3   (only run the confirmation check on
                                             the 3 streams quality_fixes.py's
                                             fix3a stopped on; makes no changes)

    RESTORE_PAUSES_OUT=<dir> python -B restore_pauses.py   (build into a
        scratch tree instead of the real -pauses tree, e.g. to prove
        reproducibility by hash-comparing the result against it)

Reads:  <TGAA_WORK>/model_tests\\_quality\\quality_audit_all.tsv (target list)
Input:  <TGAA_WORK>/model_tests\\_merge\\TGAA2-base-1.0.17-quality (copied once
        into the output tree below, then only the target streams + their
        .stqr rows are rewritten in place)
Output: <TGAA_WORK>/model_tests\\_merge\\TGAA2-base-1.0.17-pauses (or
        $RESTORE_PAUSES_OUT)

Reuses quality_fixes.py's build_grow()/sync_stqr_row() unchanged: the fix for
a cut-mid-pause line is identical to the fix for a rate-reduced line (encode
the COMPLETE trimmed-edges master at 32728 Hz from the self-donor header,
sized to fit, at +0x34) -- the only difference is which set of streams it is
applied to and what the new duration is checked against (the trimmed master,
not the old file, since the old file is exactly what is being replaced).

The 3 streams quality_fixes.py's fix3a stopped on (00000_0130_sst,
DEMO_05080_1060_nhd, DEMO_05080_1230_irs) are confirmed NOT pause-cut by both
measures the project already has: audit TSV pauses_cut_n == 0, and a fresh
250 ms chunk-correlation map (segments.chunk_map/summarize, the same method
used to verify the 27) shows every voiced chunk of ours already matching the
master 1:1 at a constant offset (cuts == 0). Their fix3a "duration mismatch"
has some other cause (fix3a's ~0.4 ms frame-exact tolerance, not a real
defect) -- see confirm_extra_candidates(). Since 2026-09-23
they ARE rebuilt too, by restore_extra_full_rate(): complete takes
from their masters with the standard importer edge trim, same build_grow/
sync_stqr_row layout as the 27, but checked against the CURRENT stream's
duration with a 50 ms allowance (not the frame-exact one fix3a used) since
there is no pause to restore, just a rate to restore.
"""
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge'))
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_quality'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import quality_fixes as QF        # noqa: E402  (ffdecode, trim_edges, corr,
                                   # build_grow, sync_stqr_row, find_stqr,
                                   # read_audit_rows, FFMPEG, PC_VOICE)
import mca                        # noqa: E402
import analyze as A               # noqa: E402  (AR=16000, to_ar)
import segments as SEG            # noqa: E402  (chunk_map, summarize)

SRC = QF.T2_QUALITY
OUT = os.environ.get('RESTORE_PAUSES_OUT') or (os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.17-pauses')
FULL_RATE = 32728

EXTRA_CANDIDATES = ['00000_0130_sst', 'DEMO_05080_1060_nhd', 'DEMO_05080_1230_irs']


def targets_27():
    rows = QF.read_audit_rows()
    t2 = [r for r in rows if r['tree'] == 'TGAA2-base']
    targets = [r for r in t2 if 'PAUSES_CUT' in r['flags']]
    assert len(targets) == 27, len(targets)
    rate_reduced = sum(1 for r in targets if 'RATE_REDUCED' in r['flags'])
    assert rate_reduced == 15, rate_reduced
    return sorted(targets, key=lambda r: r['key'])


def ensure_tree():
    if os.path.isdir(OUT):
        print('output tree already exists, reusing:', OUT)
        return
    print('copying %s -> %s ...' % (SRC, OUT))
    shutil.copytree(SRC, OUT)
    print('copy done')


# ------------------------------------------------------------- chunk check

def chunk_check(pcm_written, master_full_pcm, label):
    """250 ms chunk cross-correlation of the written stream against the FULL
    (untrimmed) master, same method as segments.py. Confirms no voiced
    segment of the master is missing from the written stream."""
    o = A.to_ar(pcm_written.astype(np.float64), FULL_RATE)
    m = A.to_ar(master_full_pcm.astype(np.float64), FULL_RATE)
    rows = SEG.chunk_map(o, m)
    s = SEG.summarize(rows, len(o) / A.AR, len(m) / A.AR)
    # The signal for "a voiced segment of the master is missing" is a LAG JUMP
    # (summarize()'s 'cuts': consecutive high-confidence (>=0.9) chunks whose
    # offset into the master steps by >0.04s -- exactly what pause removal or
    # a truncation looks like). Individual chunks with lower ADPCM-noise corr
    # (a weak vowel, a near-silent chunk) still map to the SAME running offset
    # as their neighbours; counting those as "unmatched" produced false
    # failures on 00000_0080_sst (12/13, one chunk 0.775) and
    # DEMO_05080_1050_hms (15/18, three chunks 0.80-0.85), both confirmed by
    # hand to have a constant +offset across the whole take. The robust test
    # is offset CONSISTENCY across every chunk that mapped at all, not a
    # per-chunk correlation cutoff.
    good = [r for r in rows if r[1] is not None]
    lags = [r[1] - r[0] for r in good]
    lag_range = (max(lags) - min(lags)) if lags else 0.0
    ok = not s['cuts'] and lag_range <= 0.06 and s['med_corr'] >= 0.85
    print('  chunk check %-24s voiced %d matched %d cuts %s med_corr %.3f lag_range %.3fs -> %s'
          % (label, s['voiced'], s['matched'], s['cuts'], s['med_corr'], lag_range,
             'OK' if ok else 'FAIL'))
    return ok, s


# ------------------------------------------------------------- main rebuild

def rebuild_27():
    ensure_tree()
    targets = targets_27()
    rows = []
    changed_paths = set()
    for r in targets:
        rel = r['key']
        rel_os = rel.replace('/', os.sep)
        p = os.path.join(OUT, rel_os)
        name = os.path.basename(p)[:-4]
        h_old = mca.parse(p)
        old_dur = h_old['samples'] / h_old['rate']
        old_rate = h_old['rate']
        master = os.path.join(QF.PC_VOICE, name + '_eng.sngw')
        assert os.path.exists(master), 'no English master at %s' % master

        master_full = QF.ffdecode(master, FULL_RATE)   # untrimmed, for the chunk check
        pcm = QF.trim_edges(master_full)                # trimmed, this is what gets encoded
        trimmed_master_dur = len(pcm) / float(FULL_RATE)

        donor = open(p, 'rb').read()
        old_size, old_samples = os.path.getsize(p), h_old['samples']
        out, n, size = QF.build_grow(donor, h_old['data_off'], h_old['gain'], h_old['ps'],
                                     pcm, FULL_RATE)
        new_dur = n / float(FULL_RATE)
        frame_s = 14 / float(FULL_RATE)
        dur_ok = abs(new_dur - trimmed_master_dur) <= frame_s
        assert dur_ok, ('%s duration != trimmed master: %.5f vs %.5f'
                        % (name, new_dur, trimmed_master_dur))

        open(p, 'wb').write(out)
        changed_paths.add(rel)

        # independent re-decode of what is now on disk
        h_new = mca.parse(p)
        pcm_written = mca.decode(h_new)
        c = QF.corr(pcm_written, pcm)
        assert c > 0.99, '%s corr %.4f <= 0.99' % (name, c)
        chunk_ok, chunk_s = chunk_check(pcm_written, master_full, name)
        assert chunk_ok, '%s: chunk check found a missing/cut segment: %s' % (name, chunk_s)

        voice_dir = os.path.dirname(os.path.dirname(p))
        stqr_path = QF.find_stqr(voice_dir, name)
        synced = False
        if stqr_path:
            new_file_size = os.path.getsize(p)
            synced = QF.sync_stqr_row(stqr_path, name, old_size, old_samples, old_rate,
                                      new_file_size, n, FULL_RATE)
            changed_paths.add(os.path.relpath(stqr_path, OUT).replace(os.sep, '/'))
        assert synced, '%s: .stqr row not synced' % name

        removed_s = r['pauses_cut_s']
        rows.append(dict(name=name, removed_s=removed_s, old_dur=old_dur, new_dur=new_dur,
                         old_rate=old_rate, new_rate=FULL_RATE, corr=c, stqr=stqr_path))
        print('%-24s removed %6ss  dur %.4fs -> %.4fs  rate %5d -> %5d  corr %.4f  %s'
              % (name, removed_s, old_dur, new_dur, old_rate, FULL_RATE, c,
                 os.path.basename(stqr_path) if stqr_path else '(no stqr)'))

    return rows, changed_paths


def tree_diff_check(changed_paths):
    """Walk both trees, confirm the only byte differences are the expected
    changed paths."""
    diffs = []
    na = nb = 0
    a_files = set()
    for base, _, files in os.walk(SRC):
        for f in files:
            fp = os.path.join(base, f)
            rel = os.path.relpath(fp, SRC).replace(os.sep, '/')
            a_files.add(rel)
    na = len(a_files)
    b_files = set()
    for base, _, files in os.walk(OUT):
        for f in files:
            fp = os.path.join(base, f)
            rel = os.path.relpath(fp, OUT).replace(os.sep, '/')
            b_files.add(rel)
    nb = len(b_files)
    missing_a = sorted(b_files - a_files)
    missing_b = sorted(a_files - b_files)
    common = a_files & b_files
    for rel in common:
        pa = os.path.join(SRC, rel.replace('/', os.sep))
        pb = os.path.join(OUT, rel.replace('/', os.sep))
        if os.path.getsize(pa) != os.path.getsize(pb) or open(pa, 'rb').read() != open(pb, 'rb').read():
            diffs.append(rel)
    print('\ntree diff: %s (input, %d files) vs %s (output, %d files): %d differ, '
          '%d missing-in-input, %d missing-in-output'
          % (SRC, na, OUT, nb, len(diffs), len(missing_a), len(missing_b)))
    print('  differing:', sorted(diffs))
    ok = (sorted(diffs) == sorted(changed_paths) and not missing_a and not missing_b)
    print('  matches expected changed-path set exactly:', ok)
    assert ok, (sorted(diffs), sorted(changed_paths))
    return diffs


# ------------------------------------------------------------- confirmation
# for the 3 streams fix3a stopped on

def trim_bounds(pcm, quiet=None):
    """Same rule as QF.trim_edges (edge-silence trim), but returns the sample
    indices instead of the sliced array, so the leading vs trailing cut point
    can be reported separately."""
    q = QF.QUIET if quiet is None else quiet
    nz = np.nonzero(np.abs(np.asarray(pcm)) > q)[0]
    if not len(nz):
        return 0, len(pcm)
    return int(nz[0]), int(nz[-1]) + 1


def restore_extra_full_rate():
    """Restore full rate on the 3 streams
    that were confirmed NOT pause-cut, as complete takes from their masters
    with the standard importer edge trim (QF.trim_edges), same build_grow/
    sync_stqr_row layout as the 27. Allow up to 50 ms duration difference
    from the CURRENT stream (not the frame-exact tolerance fix3a used, which
    is what actually made fix3a stop on these three -- 14/32728s = ~0.4 ms,
    not a real defect). Stops on any stream over 50 ms."""
    print('\n== EXTRA: full-rate rebuild of the 3 non-pause-cut streams ==')
    rows = []
    for name in EXTRA_CANDIDATES:
        p = None
        wav_root = os.path.join(OUT, 'content0', 'sound', 'stream', 'voice', 'wav')
        for base, _, files in os.walk(wav_root):
            if name + '.mca' in files:
                p = os.path.join(base, name + '.mca')
                break
        assert p, 'not found in tree: %s' % name
        h_old = mca.parse(p)
        old_dur = h_old['samples'] / float(h_old['rate'])
        old_rate = h_old['rate']
        master = os.path.join(QF.PC_VOICE, name + '_eng.sngw')
        assert os.path.exists(master), 'no English master at %s' % master

        master_full = QF.ffdecode(master, FULL_RATE)
        s_idx, e_idx = trim_bounds(master_full)
        pcm = master_full[s_idx:e_idx]
        new_dur = len(pcm) / float(FULL_RATE)
        new_start_t, new_end_t = s_idx / float(FULL_RATE), e_idx / float(FULL_RATE)

        # locate the current stream's own start/end within the master's
        # timeline via the 250 ms chunk map, to attribute the duration delta
        # to the leading or trailing edge.
        pcm_old = mca.decode(h_old)
        o = A.to_ar(pcm_old.astype(np.float64), old_rate)
        m = A.to_ar(master_full.astype(np.float64), FULL_RATE)
        rows_map = SEG.chunk_map(o, m)
        good = [r for r in rows_map if r[1] is not None and r[2] > 0.9]
        lag = float(np.median([r[1] - r[0] for r in good]))
        old_start_t, old_end_t = lag, lag + old_dur
        lead_diff = new_start_t - old_start_t   # negative = new take starts earlier (adds lead-in audio)
        trail_diff = new_end_t - old_end_t      # positive = new take ends later (adds trailing audio)
        delta = new_dur - old_dur

        stopped = abs(delta) > 0.050
        print('  %-22s old %.4fs -> new %.4fs  delta %+.1f ms  lead %+.1f ms  trail %+.1f ms  %s'
              % (name, old_dur, new_dur, delta * 1000, lead_diff * 1000, trail_diff * 1000,
                 'STOP: over 50ms' if stopped else 'OK'))
        if stopped:
            rows.append(dict(name=name, status='STOP: over 50ms', delta_ms=delta * 1000))
            continue

        donor = open(p, 'rb').read()
        old_size, old_samples = os.path.getsize(p), h_old['samples']
        out, n, size = QF.build_grow(donor, h_old['data_off'], h_old['gain'], h_old['ps'],
                                     pcm, FULL_RATE)
        open(p, 'wb').write(out)

        h_new = mca.parse(p)
        pcm_written = mca.decode(h_new)
        c = QF.corr(pcm_written, pcm)
        assert c > 0.99, '%s corr %.4f <= 0.99' % (name, c)
        chunk_ok, chunk_s = chunk_check(pcm_written, master_full, name)
        assert chunk_ok, '%s: chunk check found a missing/cut segment: %s' % (name, chunk_s)

        voice_dir = os.path.dirname(os.path.dirname(p))
        stqr_path = QF.find_stqr(voice_dir, name)
        synced = False
        if stqr_path:
            new_file_size = os.path.getsize(p)
            synced = QF.sync_stqr_row(stqr_path, name, old_size, old_samples, old_rate,
                                      new_file_size, n, FULL_RATE)
        assert synced, '%s: .stqr row not synced' % name
        rel = os.path.relpath(p, OUT).replace(os.sep, '/')
        stqr_rel = os.path.relpath(stqr_path, OUT).replace(os.sep, '/')
        rows.append(dict(name=name, status='OK', old_dur=old_dur, new_dur=new_dur,
                         delta_ms=delta * 1000, lead_ms=lead_diff * 1000, trail_ms=trail_diff * 1000,
                         old_rate=old_rate, new_rate=FULL_RATE, corr=c, rel=rel, stqr_rel=stqr_rel))
    return rows


def confirm_extra_candidates():
    print('\n== CONFIRMATION: are the 3 fix3a STOP streams pause-cut? ==')
    rows = QF.read_audit_rows()
    by_name = {os.path.basename(r['key'])[:-4]: r for r in rows if r['tree'] == 'TGAA2-base'}
    verdicts = []
    for name in EXTRA_CANDIDATES:
        r = by_name[name]
        audit_pauses_n = r['pauses_cut_n']
        p = os.path.join(SRC, r['key'].replace('/', os.sep))
        h = mca.parse(p)
        pcm_ours = mca.decode(h)
        master = os.path.join(QF.PC_VOICE, name + '_eng.sngw')
        master_full = QF.ffdecode(master, h['rate'])
        o = A.to_ar(pcm_ours.astype(np.float64), h['rate'])
        m = A.to_ar(master_full.astype(np.float64), h['rate'])
        rows_map = SEG.chunk_map(o, m)
        s = SEG.summarize(rows_map, len(o) / A.AR, len(m) / A.AR)
        is_cut = s['voiced'] != s['matched'] or bool(s['cuts'])
        print('  %-22s audit pauses_cut_n=%s  chunk-check voiced=%d matched=%d cuts=%s  -> %s'
              % (name, audit_pauses_n, s['voiced'], s['matched'], s['cuts'],
                 'PAUSE-CUT' if is_cut else 'NOT pause-cut (full take at reduced rate)'))
        verdicts.append((name, is_cut, s))
    any_cut = any(v[1] for v in verdicts)
    print('  -> %s: none of the 3 show a cut by either measure; rebuilt at full rate '
          'ONLY (restore_extra_full_rate()), not as a pause restoration.'
          % ('UNEXPECTED' if any_cut else 'CONFIRMED'))
    return verdicts


def main():
    if '--check3' in sys.argv:
        confirm_extra_candidates()
        return
    rows, changed = rebuild_27()
    confirm_extra_candidates()
    extra_rows = restore_extra_full_rate()
    for r in extra_rows:
        if r.get('status') == 'OK':
            changed.add(r['rel'])
            changed.add(r['stqr_rel'])
    tree_diff_check(changed)
    print('\n== REPORT (stream, removed s before, new duration, rate before/after, corr) ==')
    for r in rows:
        print('%-24s %6ss  %.4fs  %5d -> %5d  %.4f'
              % (r['name'], r['removed_s'], r['new_dur'], r['old_rate'], r['new_rate'], r['corr']))
    for r in extra_rows:
        if r.get('status') == 'OK':
            print('%-24s (rate-only) %.4fs  %5d -> %5d  %.4f'
                  % (r['name'], r['new_dur'], r['old_rate'], r['new_rate'], r['corr']))
        else:
            print('%-24s %s' % (r['name'], r.get('status')))
    total_ok = len(rows) + sum(1 for r in extra_rows if r.get('status') == 'OK')
    print('\n%d streams rebuilt OK.' % total_ok)


if __name__ == '__main__':
    main()
