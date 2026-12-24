# -*- coding: utf-8 -*-
"""Shared helpers for the realign_20260922 rebuild scripts (SPEC_rebuild_realigned.md).

Not a project script -- lives under model_tests/_rebuild/ (a work tree location,
per the spec), imported by the new build scripts in testimony_pipeline/ and
dlc_story_audit/. Nothing here touches Final/_CURRENT or any existing script.
"""
import filecmp
import hashlib
import os
import struct
import subprocess
import sys

ROOT = os.environ['TGAA_ROOT']
sys.path.insert(0, os.path.join(ROOT, 'testimony_pipeline'))
sys.path.insert(0, os.environ.get('DGS2TOOL', os.path.join(ROOT, 'dlc_icons', 'tgaa2-en-patch')))
from cia import Cia  # noqa: E402

TOOL = os.path.join(ROOT, '3dstool', '3dstool.exe')


def run3ds(*args):
    return subprocess.run([TOOL] + list(args), capture_output=True, text=True)


def title_id(c):
    """8-byte big-endian title id from the TMD header (header starts tmd+0x140,
    title id at header+0x4C -> tmd+0x18C). Verified against Cia's own offsets:
    header+0x9C (tmd+0x1DC) is the version field Cia.version() reads."""
    return struct.unpack('>Q', bytes(c.raw[c.tmd + 0x18C:c.tmd + 0x194]))[0]


def content_indexes(c):
    """(index, id) for each chunk record, in the order stored (== c.contents order)."""
    out = []
    for i in range(c.count):
        rec = c.chunks + i * 0x30
        cidx = struct.unpack('>H', bytes(c.raw[rec:rec + 2]))[0]
        cid = struct.unpack('>I', bytes(c.raw[rec + 4:rec + 8]))[0]
        out.append((cidx, cid))
    return out


def sha256_file(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def extract_cia(cia_path, dest):
    """Extract every content's romfs into dest/content<i>/, extract_shipped.py's method."""
    if os.path.isdir(dest):
        import shutil
        shutil.rmtree(dest)
    os.makedirs(dest)
    c = Cia(cia_path)
    report = []
    for i, blob in enumerate(c.contents):
        tmp = os.path.join(dest, '_tmp_%d.ncch' % i)
        romfs = os.path.join(dest, '_tmp_%d.romfs' % i)
        hdr = os.path.join(dest, '_tmp_%d.hdr' % i)
        open(tmp, 'wb').write(blob)
        tree = os.path.join(dest, 'content%d' % i)
        ok = False
        for kind in ('cfa', 'cxi'):
            run3ds('-xtf', kind, tmp, '--header', hdr, '--romfs', romfs)
            if os.path.exists(romfs) and os.path.getsize(romfs):
                ok = True
                break
        if not ok:
            report.append((i, 0, None))
            for p in (tmp, romfs, hdr):
                if os.path.exists(p):
                    os.remove(p)
            continue
        os.makedirs(tree, exist_ok=True)
        run3ds('-xtf', 'romfs', romfs, '--romfs-dir', tree)
        n = sum(len(f) for _, _, f in os.walk(tree))
        report.append((i, n, tree))
        for p in (tmp, romfs, hdr):
            if os.path.exists(p):
                os.remove(p)
    return c, report


def tree_files(t):
    out = {}
    for dp, _, fn in os.walk(t):
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, t).replace(os.sep, '/')] = p
    return out


def diff_ranges(a, b):
    """Contiguous byte ranges where a and b differ (both same length)."""
    assert len(a) == len(b)
    ranges = []
    i = 0
    n = len(a)
    while i < n:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            ranges.append((i, j))
            i = j
        else:
            i += 1
    return ranges


def _madp_walk(root):
    """{'<relpath>' or '<arc-relpath>::<entry>' : blob} for every MADP stream
    (loose or inside a .arc) under root. Needs dgs2tool.arc on sys.path."""
    from dgs2tool.arc import parse_arc
    out = {}
    if not os.path.isdir(root):
        return out
    for dp, dn, fs in os.walk(root):
        for fn in sorted(fs):
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            try:
                b = open(p, 'rb').read()
            except OSError:
                continue
            if b[:4] == b'MADP':
                out[rel] = b
            elif fn.lower().endswith('.arc'):
                try:
                    a = parse_arc(b)
                except Exception:
                    continue
                for e in a['entries']:
                    if e.data[:4] == b'MADP':
                        out['%s::%s' % (rel, e.name)] = e.data
    return out


def _madp_header_ok(d):
    if len(d) < 0x38:
        return False
    o1 = struct.unpack_from('<I', d, 0x1C)[0]
    size = struct.unpack_from('<I', d, 0x20)[0]
    o3 = struct.unpack_from('<I', d, 0x34)[0]
    if o3 <= o1 or len(d) < o3 + size:
        return False
    if any(d[o1:o3]):
        return False
    pad = len(d) - (o3 + size)
    if not (0 <= pad < 32):
        return False
    if pad and any(d[o3 + size:len(d)]):
        return False
    return len(d) % 32 == 0


def _capcom_ref_hashes(dirs):
    from dgs2tool.arc import parse_arc
    idx = set()
    for root in dirs:
        if not os.path.isdir(root):
            continue
        for dp, dn, fs in os.walk(root):
            for fn in sorted(fs):
                p = os.path.join(dp, fn)
                try:
                    b = open(p, 'rb').read()
                except OSError:
                    continue
                if b[:4] == b'MADP':
                    idx.add(hashlib.sha256(b).hexdigest())
                elif fn.lower().endswith('.arc'):
                    try:
                        a = parse_arc(b)
                    except Exception:
                        continue
                    for e in a['entries']:
                        if e.data[:4] == b'MADP':
                            idx.add(hashlib.sha256(e.data).hexdigest())
    return idx


def madp_compare(new_root, ref_root):
    """Every MADP stream (loose or .arc entry) under new_root vs the same key
    under ref_root. Returns (total_in_new, diffs, missing_in_ref) where diffs
    is a list of keys whose bytes differ and missing_in_ref is keys present in
    new_root but absent from ref_root."""
    new_streams = _madp_walk(new_root)
    ref_streams = _madp_walk(ref_root)
    diffs, missing = [], []
    for k, b in new_streams.items():
        if k not in ref_streams:
            missing.append(k)
        elif ref_streams[k] != b:
            diffs.append(k)
    return len(new_streams), diffs, missing


def stream_strict_check(new_root, old_root, capcom_dirs):
    """verify_stream_strict.py-style check for one extract: every MADP stream
    (loose or .arc entry) under new_root must satisfy the header rule (zero
    gap, len==o3+size+pad with 0<=pad<32 and zero pad bytes, len%32==0) and
    EITHER be unchanged from old_root and match a Capcom reference hash, OR
    differ from old_root (attributed to the merge/realign). Returns
    (total, header_bad_list, provenance_bad_list)."""
    new_streams = _madp_walk(new_root)
    old_streams = _madp_walk(old_root)
    capcom_hashes = _capcom_ref_hashes(capcom_dirs)
    header_bad, prov_bad = [], []
    for key, blob in new_streams.items():
        if not _madp_header_ok(blob):
            header_bad.append(key)
            continue
        old_blob = old_streams.get(key)
        if old_blob is not None and old_blob == blob:
            if hashlib.sha256(blob).hexdigest() not in capcom_hashes:
                prov_bad.append(key)
    return len(new_streams), header_bad, prov_bad


def tree_diff(a, b):
    """Files that differ or are missing on either side."""
    fa, fb = tree_files(a), tree_files(b)
    diffs, missing_a, missing_b = [], [], []
    for k in sorted(set(fa) | set(fb)):
        if k not in fa:
            missing_a.append(k)
        elif k not in fb:
            missing_b.append(k)
        elif not filecmp.cmp(fa[k], fb[k], shallow=False):
            diffs.append(k)
    return diffs, missing_a, missing_b, len(fa), len(fb)
