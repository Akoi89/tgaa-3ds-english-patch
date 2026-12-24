#!/usr/bin/env python3
"""emtool: read/write toolkit for the 3DS eManual (CFA -> romfs/Manual.bcma -> LZ10 arcs -> darc -> bclyt/bclim).

Layers
  lz10_decompress / lz10_decompress_ref / lz10_compress   Nintendo LZ10 (type byte 0x10)
  darc_read / darc_write                                  darc archive, rebuilt byte-identical
  txt_list / set_text                                     txt1 panes of a .bclyt layout
  unpack_cfa / pack_cfa                                   whole pipeline (needs 3dstool)

CLI
  emtool.py unpack <cfa> <dir>
  emtool.py pack <dir> <hdr.bin> <out.cfa>
  emtool.py strings <dir>
  emtool.py settext <dir> <layout path under dir\\arcs> <pane index> <text-file>
      (text file UTF-8; CRLF becomes LF; ONE trailing newline is stripped; BOM dropped)

Everything is little-endian in the files measured (BOM ff fe); darc_read/darc_write honour the BOM anyway.
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

TOOL_3DSTOOL = (os.environ.get('EMTOOL_3DSTOOL') or os.environ.get('THREEDSTOOL') or os.path.join(
    os.environ.get('TGAA_ROOT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')), '3dstool', '3dstool.exe'))


def _al(x, a):
    return (x + a - 1) & ~(a - 1)


# =====================================================================================================
# LZ10
# =====================================================================================================
def lz10_decompress(b):
    """Standard LZ10 decoder. Raises ValueError on a non-LZ10 or truncated stream."""
    if not b or b[0] != 0x10:
        raise ValueError('not LZ10 (type byte %r)' % (b[:1],))
    n = b[1] | b[2] << 8 | b[3] << 16
    out = bytearray()
    i = 4
    ln = len(b)
    try:
        while len(out) < n:
            flags = b[i]
            i += 1
            for k in range(8):
                if len(out) >= n:
                    break
                if flags & (0x80 >> k):
                    x = b[i] << 8 | b[i + 1]
                    i += 2
                    length = (x >> 12) + 3
                    disp = (x & 0xFFF) + 1
                    if disp > len(out):
                        raise ValueError('LZ10 back-reference before start of output')
                    s = len(out) - disp
                    if disp >= length:
                        out += out[s:s + length]
                    else:
                        for _ in range(length):
                            out.append(out[-disp])
                else:
                    out.append(b[i])
                    i += 1
    except IndexError:
        raise ValueError('LZ10 stream truncated')
    return bytes(out[:n])


def lz10_decompress_ref(src):
    """Independent decoder written from the GBATEK 'LZ77' description, deliberately in another style
    (bit-level reader over a pre-allocated destination, no slicing tricks, no shared code).

    GBATEK: byte0 = 10h, bytes1-3 = decompressed size (24 bit LE); then repeating a flag byte whose bits 7..0
    describe the next eight blocks (0 = one literal byte, 1 = two bytes 'LN NN': length = (L)+3,
    displacement-1 = (N<<8|NN) low 12 bits) until the destination is full.
    """
    if src[0] != 0x10:
        raise ValueError('type byte')
    size = int.from_bytes(src[1:4], 'little')
    dst = [0] * size
    sp = 4
    dp = 0
    while dp < size:
        flag = src[sp]
        sp += 1
        bit = 7
        while bit >= 0 and dp < size:
            if (flag >> bit) & 1:
                b0 = src[sp]
                b1 = src[sp + 1]
                sp += 2
                count = ((b0 & 0xF0) >> 4) + 3
                back = (((b0 & 0x0F) << 8) | b1) + 1
                for _ in range(count):
                    if dp >= size:
                        break
                    dst[dp] = dst[dp - back]
                    dp += 1
            else:
                dst[dp] = src[sp]
                sp += 1
                dp += 1
            bit -= 1
    return bytes(dst)


def lz10_compress(data, depth=1000):
    """LZ10 encoder: hash-chain match finder (window 4096, length 3..18) + optimal parse for the bit cost
    (literal 9 bits, match 17 bits). Output decodes with any standard LZ10 decoder."""
    data = bytes(data)
    n = len(data)
    if n >= 1 << 24:
        raise ValueError('LZ10 holds at most 16 MiB')
    hdr = bytes([0x10, n & 255, (n >> 8) & 255, n >> 16])
    if n == 0:
        return hdr
    blen = [0] * n
    bdisp = [0] * n
    head = {}
    prev = [-1] * n
    last = n - 2
    for i in range(n):
        if i < last:
            key = data[i:i + 3]
            j = head.get(key, -1)
            prev[i] = j
            head[key] = i
            if j >= 0:
                maxl = 18 if n - i > 18 else n - i
                best = 0
                bd = 0
                lim = i - 4096
                d = depth
                while j >= 0 and j >= lim and d:
                    # quick reject: the byte that would extend the current best must match
                    if best == 0 or data[j + best] == data[i + best]:
                        l = 3
                        while l < maxl and data[j + l] == data[i + l]:
                            l += 1
                        if l > best:
                            best = l
                            bd = i - j
                            if l == maxl:
                                break
                    j = prev[j]
                    d -= 1
                if best >= 3:
                    blen[i] = best
                    bdisp[i] = bd
    INF = 1 << 60
    cost = [INF] * (n + 1)
    how = [0] * (n + 1)          # 0 literal, else match length that ended here
    cost[0] = 0
    for i in range(n):
        c = cost[i]
        if c + 9 < cost[i + 1]:
            cost[i + 1] = c + 9
            how[i + 1] = 0
        L = blen[i]
        if L:
            c17 = c + 17
            for l in range(3, L + 1):
                if c17 <= cost[i + l]:     # <= : prefer the longer, later-starting match on ties
                    cost[i + l] = c17
                    how[i + l] = l
    # reconstruct
    toks = []
    p = n
    while p > 0:
        l = how[p]
        if l:
            p -= l
            toks.append((l, bdisp[p]))
        else:
            p -= 1
            toks.append((0, data[p]))
    toks.reverse()
    out = bytearray(hdr)
    for g in range(0, len(toks), 8):
        grp = toks[g:g + 8]
        flag = 0
        body = bytearray()
        for k, (l, v) in enumerate(grp):
            if l:
                flag |= 0x80 >> k
                x = ((l - 3) << 12) | (v - 1)
                body.append(x >> 8)
                body.append(x & 255)
            else:
                body.append(v)
        out.append(flag)
        out += body
    return bytes(out)


def lz10_compress_3dstool(data):
    """Compress with 3dstool's own LZ10 (cross-check / Nintendo-identical bytes). Not used by default."""
    with tempfile.TemporaryDirectory() as t:
        a, b = os.path.join(t, 'a'), os.path.join(t, 'b')
        with open(a, 'wb') as f:
            f.write(data)
        subprocess.run([TOOL_3DSTOOL, '-zf', a, '--compress-type', 'lz', '--compress-out', b], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(b, 'rb') as f:
            return f.read()


# =====================================================================================================
# darc
# =====================================================================================================
# alignment of a member's data inside a darc, learnt from the 24 darcs of the 4 manuals
def member_align(path):
    p = path.lower()
    if p.endswith('.bclim'):
        return 0x80
    if p.endswith('.arc'):
        return 0x20
    return 4


def data_start_align(first_file_path):
    """Header 'data offset' = end of name table rounded up to this (0x20 when the first member is an .arc, else 4)."""
    if first_file_path is not None and first_file_path.lower().endswith('.arc'):
        return 0x20
    return 4


class Darc:
    """entries: ordered list of (path, data) in node order below the '.' node. Directories are
    (path, None); files (path, bytes). Paths use '/'. Order must be depth-first (as in the file)."""

    def __init__(self, entries, big_endian=False, version=0x01000000):
        self.entries = entries
        self.big_endian = big_endian
        self.version = version

    def files(self):
        return [(p, d) for p, d in self.entries if d is not None]

    def as_dict(self):
        return dict(self.files())


def darc_read(b):
    if b[:4] != b'darc':
        raise ValueError('not a darc')
    bom = b[4:6]
    if bom == b'\xff\xfe':
        E = '<'
    elif bom == b'\xfe\xff':
        E = '>'
    else:
        raise ValueError('bad BOM %r' % bom)
    hs, ver, fs, to, ts, do = struct.unpack_from(E + 'HIIIII', b, 6)
    nodes = []
    total = struct.unpack_from(E + 'III', b, to)[2]
    name_base = to + total * 12

    def name_at(o):
        s = name_base + o
        e = s
        while b[e:e + 2] != b'\x00\x00':
            e += 2
        return b[s:e].decode('utf-16le')

    for i in range(total):
        w0, w1, w2 = struct.unpack_from(E + 'III', b, to + i * 12)
        nodes.append((w0 >> 24, name_at(w0 & 0xFFFFFF), w1, w2))
    if not (nodes[0][0] and nodes[0][1] == '' and nodes[0][3] == total):
        raise ValueError('unexpected root node')
    if not (total > 1 and nodes[1][0] and nodes[1][1] == '.'):
        raise ValueError("expected a '.' directory node at index 1")
    entries = []

    def rec(i, end, prefix):
        while i < end:
            d, nm, w1, w2 = nodes[i]
            path = prefix + nm
            if d:
                entries.append((path, None))
                rec(i + 1, w2, path + '/')
                i = w2
            else:
                entries.append((path, b[w1:w1 + w2]))
                i += 1

    rec(2, nodes[1][3], '')
    return Darc(entries, big_endian=(E == '>'), version=ver)


def darc_write(darc_or_entries, big_endian=None, version=None):
    """Rebuild a darc from an ordered tree. Conventions reproduced from the originals:
    header 0x1C; node 0 = root '', node 1 = '.', then the entries depth-first; names UTF-16, in node order,
    offsets sequential; data start = end of name table aligned 0x20 (first member .arc) or 4; each member
    aligned by extension (.bclim 0x80, .arc 0x20, else 4) with zero padding; no padding after the last member."""
    if isinstance(darc_or_entries, Darc):
        entries = darc_or_entries.entries
        be = darc_or_entries.big_endian if big_endian is None else big_endian
        ver = darc_or_entries.version if version is None else version
    else:
        entries = darc_or_entries
        be = bool(big_endian)
        ver = 0x01000000 if version is None else version
    E = '>' if be else '<'
    # nodes: (isdir, name, parent_index, end_index_or_file_index)
    nodes = [[True, '', 0, 0], [True, '.', 0, 0]]
    stack = [(1, '')]            # (node index, dir path prefix incl. trailing '/')
    fileorder = []               # (node index, path)
    for path, data in entries:
        while len(stack) > 1 and not path.startswith(stack[-1][1]):
            idx, _ = stack.pop()
            nodes[idx][3] = len(nodes)
        parent, prefix = stack[-1]
        if not path.startswith(prefix):
            raise ValueError('entries not in depth-first order at %r' % path)
        name = path[len(prefix):]
        if '/' in name:
            raise ValueError('missing parent directory entry for %r' % path)
        idx = len(nodes)
        if data is None:
            nodes.append([True, name, parent, 0])
            stack.append((idx, path + '/'))
        else:
            nodes.append([False, name, 0, 0])
            fileorder.append((idx, path))
    while len(stack) > 1:
        idx, _ = stack.pop()
        nodes[idx][3] = len(nodes)
    total = len(nodes)
    nodes[0][3] = total
    nodes[1][3] = total
    names = bytearray()
    name_off = []
    for isdir, name, _, _ in nodes:
        name_off.append(len(names))
        names += name.encode('utf-16-be' if be else 'utf-16-le') + b'\0\0'
    to = 0x1C
    ts = total * 12 + len(names)
    first = fileorder[0][1] if fileorder else None
    do = _al(to + ts, data_start_align(first))
    datamap = dict(entries)
    out = bytearray(do)
    pos = {}
    cur = do
    for idx, path in fileorder:
        cur = _al(cur, member_align(path))
        if cur > len(out):
            out += b'\0' * (cur - len(out))
        d = datamap[path]
        pos[idx] = (cur, len(d))
        out += d
        cur += len(d)
    for i, (isdir, name, parent, end) in enumerate(nodes):
        if isdir:
            struct.pack_into(E + 'III', out, to + i * 12, name_off[i] | 0x01000000, parent, end)
        else:
            struct.pack_into(E + 'III', out, to + i * 12, name_off[i], pos[i][0], pos[i][1])
    out[to + total * 12:to + total * 12 + len(names)] = names
    struct.pack_into(E + '4sHHIIIII', out, 0, b'darc', 0xFEFF, 0x1C, ver, len(out), to, ts, do)
    return bytes(out)


# =====================================================================================================
# bclyt / txt1
# =====================================================================================================
def _clyt_hdr(b):
    if b[:4] != b'CLYT' or b[4:6] != b'\xff\xfe':
        raise ValueError('not a little-endian CLYT')
    hs = struct.unpack_from('<H', b, 6)[0]
    fsz = struct.unpack_from('<I', b, 12)[0]
    nsec = struct.unpack_from('<H', b, 16)[0]
    if fsz != len(b):
        raise ValueError('CLYT size field %d != length %d' % (fsz, len(b)))
    return hs, fsz, nsec


def clyt_sections(b):
    """-> list of (magic, offset, size)"""
    hs, fsz, nsec = _clyt_hdr(b)
    p = hs
    out = []
    while p < len(b):
        mg, sz = struct.unpack_from('<4sI', b, p)
        out.append((mg, p, sz))
        p += sz
    if p != len(b) or len(out) != nsec:
        raise ValueError('CLYT section chain inconsistent')
    return out


# txt1 section (offsets from section start): 0 'txt1', 4 size, 8.. pane header (flags/origin/alpha, name[24] at 12,
# translation, rotation, scale, size) up to 0x4C; then
#   0x4C u16 text buffer size in bytes (terminator included, 0 for an empty pane)
#   0x4E u16 text length in bytes (terminator included; measured equal to the buffer size in all 7287 panes)
#   0x50 u16 material index, 0x52 u16 font index, 0x54.. alignment bytes, 0x58 u32 offset of the text from the
#   section start (always 0x74 here), 0x5C.. colours, font size, spacing; text (UTF-16LE, NUL terminated) at 0x74.
# Section size = align4(offset + buffer size).
def txt_list(layout):
    """-> list of dicts: index, name, text, capacity (buffer bytes), length (length field), offset (file offset of
    the text), section (file offset of the txt1 section), size (section size)."""
    res = []
    for mg, p, sz in clyt_sections(layout):
        if mg != b'txt1':
            continue
        bs, ln = struct.unpack_from('<HH', layout, p + 0x4C)
        toff = struct.unpack_from('<I', layout, p + 0x58)[0]
        name = layout[p + 12:p + 36].split(b'\0')[0].decode('latin1')
        raw = layout[p + toff:p + toff + bs]
        e = 0
        while e + 1 < len(raw) and raw[e:e + 2] != b'\0\0':
            e += 2
        text = raw[:e].decode('utf-16le') if raw else ''
        res.append(dict(index=len(res), name=name, text=text, capacity=bs, length=ln,
                        offset=p + toff, section=p, size=sz))
    return res


MAX_TXT1_BYTES = 0xFFFF          # the buffer-size and length fields are u16


def set_text(layout, pane_index, new_text):
    """Return a new layout with the text of txt1 pane #pane_index (counting txt1 sections in file order)
    replaced. The text buffer is ALWAYS resized to exactly the new text (UTF-16LE + NUL terminator, as in every
    original pane): buffer size field = length field = bytes + 2, section size = align4(0x74 + that), CLYT file size
    field updated, everything after the pane shifts. Empty text gives buffer 0 / length 0 / no text bytes (the shape
    of the originally empty panes). Raises ValueError for U+0000 in the text or for a text that does not fit the
    u16 size fields (more than 65,533 bytes of UTF-16LE, 32,766 characters)."""
    if not isinstance(new_text, str):
        raise TypeError('new_text must be str')
    if '\x00' in new_text:
        raise ValueError('text contains U+0000 (NUL); it would end the string early and the length field would lie')
    panes = txt_list(layout)
    if not 0 <= pane_index < len(panes):
        raise IndexError('pane index %d, layout has %d txt1 panes' % (pane_index, len(panes)))
    pn = panes[pane_index]
    enc = new_text.encode('utf-16le')
    need = len(enc) + 2 if enc else 0
    if need > MAX_TXT1_BYTES:
        raise ValueError('text too long for a txt1 pane: %d bytes of UTF-16LE + 2 terminator = %d, the u16 size field '
                         'holds at most %d (max %d characters)' % (len(enc), need, MAX_TXT1_BYTES,
                                                                    (MAX_TXT1_BYTES - 2) // 2))
    p = pn['section']
    toff = pn['offset'] - p
    out = bytearray(layout)
    new_sz = _al(toff + need, 4)
    sec = bytearray(out[p:p + toff])
    if enc:
        sec += enc + b'\0\0'
    sec += b'\0' * (new_sz - len(sec))
    struct.pack_into('<I', sec, 4, new_sz)
    struct.pack_into('<HH', sec, 0x4C, need, need)
    out[p:p + pn['size']] = sec
    struct.pack_into('<I', out, 12, len(out))
    return bytes(out)


# =====================================================================================================
# pipeline
# =====================================================================================================
def _run3ds(*args):
    r = subprocess.run([TOOL_3DSTOOL] + [str(a) for a in args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('3dstool %s failed (%d): %s%s' % (' '.join(map(str, args)), r.returncode, r.stdout, r.stderr))
    return r.stdout


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _arc_name(member):
    return member[:-4] if member.lower().endswith('.arc') else member


def unpack_cfa(cfa, outdir):
    """CFA -> outdir\\romfs (3dstool romfs dir, Manual.bcma original), outdir\\hdr.bin, outdir\\arcs\\<arc>\\<files>
    (decompressed), outdir\\emtool.json (order + hashes so pack can keep unchanged arcs byte-identical)."""
    outdir = os.path.abspath(outdir)
    if os.path.exists(outdir) and os.listdir(outdir):
        raise RuntimeError('outdir %s is not empty' % outdir)
    os.makedirs(outdir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='emtool_', dir=outdir)
    try:
        rb = os.path.join(tmp, 'romfs.bin')
        _run3ds('-xtf', 'cfa', os.path.abspath(cfa), '--romfs', rb, '--header', os.path.join(outdir, 'hdr.bin'))
        _run3ds('-xtf', 'romfs', rb, '--romfs-dir', os.path.join(outdir, 'romfs'))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(outdir, 'romfs', 'Manual.bcma'), 'rb') as f:
        bcma = f.read()
    outer = darc_read(bcma)
    man = {'outer_order': [p for p, _ in outer.entries], 'arcs': {}}
    for member, comp in outer.files():
        dec = lz10_decompress(comp)
        name = _arc_name(member)
        inner = darc_read(dec)
        order = []
        for path, data in inner.entries:
            order.append(path if data is not None else path + '/')
            fp = os.path.join(outdir, 'arcs', name, *path.split('/'))
            if data is None:
                os.makedirs(fp, exist_ok=True)
            else:
                os.makedirs(os.path.dirname(fp), exist_ok=True)
                with open(fp, 'wb') as f:
                    f.write(data)
        man['arcs'][member] = dict(name=name, order=order, comp_sha=_sha(comp), dec_sha=_sha(dec),
                                   rebuilt_identical=(darc_write(inner) == dec))
    with open(os.path.join(outdir, 'emtool.json'), 'w') as f:
        json.dump(man, f, indent=1)
    return man


def _collect_arc(outdir, member, info):
    """Read arcs\\<name> back from disk in manifest order; files not in the manifest force the sort-by-name rule."""
    base = os.path.join(outdir, 'arcs', info['name'])
    disk = set()
    for r, ds, fs in os.walk(base):
        for x in fs:
            disk.add(os.path.relpath(os.path.join(r, x), base).replace(os.sep, '/'))
    order = info['order']
    known = {o for o in order if not o.endswith('/')}
    extra = disk - known
    entries = []
    if not extra:
        for o in order:
            if o.endswith('/'):
                entries.append((o[:-1], None))
            elif o in disk:
                with open(os.path.join(base, *o.split('/')), 'rb') as f:
                    entries.append((o, f.read()))
    else:
        # new files: rebuild order with Nintendo's rule (member order sorted by name.upper(), top-level files then dirs)
        paths = sorted((disk), key=lambda s: s.upper())
        top = [p for p in paths if '/' not in p]
        dirs = sorted({p.split('/')[0] for p in paths if '/' in p}, key=lambda s: s.upper())
        for p in top:
            with open(os.path.join(base, p), 'rb') as f:
                entries.append((p, f.read()))
        for d in dirs:
            entries.append((d, None))
            for p in [q for q in paths if q.startswith(d + '/')]:
                with open(os.path.join(base, *p.split('/')), 'rb') as f:
                    entries.append((p, f.read()))
    return entries


def pack_cfa(outdir, hdr_bin, out_cfa, log=print, force_recompress=False):
    """Rebuild the CFA from an unpacked tree. An arc whose rebuilt darc equals the original decompressed arc keeps
    its original compressed bytes; only changed arcs are LZ10-recompressed. Returns a dict of what happened."""
    outdir = os.path.abspath(outdir)
    with open(os.path.join(outdir, 'emtool.json')) as f:
        man = json.load(f)
    with open(os.path.join(outdir, 'romfs', 'Manual.bcma'), 'rb') as f:
        outer = darc_read(f.read())
    members = []
    report = {}
    for path, comp in outer.entries:
        if comp is None:
            members.append((path, None))
            continue
        info = man['arcs'][path]
        entries = _collect_arc(outdir, path, info)
        dec = darc_write(Darc(entries))
        if _sha(dec) == info['dec_sha'] and not force_recompress:
            members.append((path, comp))
            report[path] = dict(changed=False, comp=len(comp))
        else:
            c = lz10_compress(dec)
            if lz10_decompress(c) != dec:
                raise RuntimeError('LZ10 self-check failed for ' + path)
            members.append((path, c))
            report[path] = dict(changed=True, comp=len(c), was=len(comp), dec=len(dec))
            log('  %s: changed, %d -> %d compressed bytes' % (path, len(comp), len(c)))
    new_bcma = darc_write(Darc(members, outer.big_endian, outer.version))
    work = tempfile.mkdtemp(prefix='emtool_pack_', dir=os.path.dirname(os.path.abspath(out_cfa)) or '.')
    try:
        rd = os.path.join(work, 'romfs')
        shutil.copytree(os.path.join(outdir, 'romfs'), rd)
        with open(os.path.join(rd, 'Manual.bcma'), 'wb') as f:
            f.write(new_bcma)
        rb = os.path.join(work, 'romfs.bin')
        _run3ds('-ctf', 'romfs', rb, '--romfs-dir', rd)
        _run3ds('-ctf', 'cfa', os.path.abspath(out_cfa), '--header', os.path.abspath(hdr_bin), '--romfs', rb,
                '--not-encrypt')
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return report


def ncch_fields(cfa_bytes):
    """Size fields of the NCCH header (media units of 0x200)."""
    h = cfa_bytes
    return dict(magic=h[0x100:0x104], content_size_mu=struct.unpack_from('<I', h, 0x104)[0],
                romfs_off_mu=struct.unpack_from('<I', h, 0x1B0)[0], romfs_size_mu=struct.unpack_from('<I', h, 0x1B4)[0],
                romfs_hash_size_mu=struct.unpack_from('<I', h, 0x1B8)[0], romfs_hash=h[0x1E0:0x200].hex(),
                romfs_hash_ok=(hashlib.sha256(h[struct.unpack_from('<I', h, 0x1B0)[0] * 0x200:struct.unpack_from('<I', h, 0x1B0)[0] * 0x200 + struct.unpack_from('<I', h, 0x1B8)[0] * 0x200]).hexdigest() == h[0x1E0:0x200].hex()),
                flags=h[0x188:0x190].hex(), file_size=len(h))


# =====================================================================================================
# strings / settext
# =====================================================================================================
def _page_of(layout_name):
    import re
    m = re.match(r'Page_(\d+)', layout_name)
    return m.group(1) if m else '-'


def iter_strings(outdir):
    """yield (arc, page, layout path relative to arcs, pane index, pane name, text)"""
    with open(os.path.join(outdir, 'emtool.json')) as f:
        man = json.load(f)
    for member, info in man['arcs'].items():
        for o in info['order']:
            if o.endswith('/') or not o.lower().endswith('.bclyt'):
                continue
            rel = info['name'] + '/' + o
            with open(os.path.join(outdir, 'arcs', *rel.split('/')), 'rb') as f:
                lay = f.read()
            for p in txt_list(lay):
                yield info['name'], _page_of(os.path.basename(o)), rel, p['index'], p['name'], p['text']


def cmd_strings(outdir):
    for arc, page, rel, idx, name, text in iter_strings(outdir):
        print('\t'.join([page, rel, str(idx), name, json.dumps(text, ensure_ascii=False)]))


def cmd_settext(outdir, rel, idx, textfile):
    """Replace one pane's text from a UTF-8 file. Every failure is a plain 'ERROR: ...' line with rc 1 and nothing written."""
    fp = os.path.join(outdir, 'arcs', *rel.replace('\\', '/').split('/'))
    try:
        with open(fp, 'rb') as f:
            lay = f.read()
        with open(textfile, 'rb') as f:
            raw = f.read()
        if raw.startswith(b'\xef\xbb\xbf'):
            raw = raw[3:]
        text = raw.decode('utf-8').replace('\r\n', '\n')
        if text.endswith('\n'):                      # an editor adds one final newline; it is not part of the text
            text = text[:-1]
        new = set_text(lay, int(idx), text)
        with open(fp, 'wb') as f:
            f.write(new)
    except (ValueError, IndexError, OSError, struct.error) as e:      # UnicodeDecodeError and bad pane index are ValueErrors
        print('ERROR: %s (nothing changed)' % e)
        return 1
    print('%s pane %s: layout %d -> %d bytes' % (rel, idx, len(lay), len(new)))
    return 0


def main(argv):
    if len(argv) >= 2 and argv[1] == 'unpack' and len(argv) == 4:
        man = unpack_cfa(argv[2], argv[3])
        for m, i in man['arcs'].items():
            print('%s: %d entries, darc rebuild identical: %s' % (m, len(i['order']), i['rebuilt_identical']))
    elif len(argv) >= 2 and argv[1] == 'pack' and len(argv) == 5:
        rep = pack_cfa(argv[2], argv[3], argv[4])
        print('packed %s (%d bytes); changed arcs: %s' % (argv[4], os.path.getsize(argv[4]),
                                                          [k for k, v in rep.items() if v['changed']] or 'none'))
    elif len(argv) >= 2 and argv[1] == 'strings' and len(argv) == 3:
        cmd_strings(argv[2])
    elif len(argv) >= 2 and argv[1] == 'settext' and len(argv) == 6:
        return cmd_settext(argv[2], argv[3], argv[4], argv[5])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
