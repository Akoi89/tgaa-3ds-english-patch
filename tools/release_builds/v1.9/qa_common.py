# -*- coding: utf-8 -*-
"""Shared helpers for the audio quality audit (read-only on every project tree).

Decoding follows the game: audio starts at the u32 at header +0x34, stereo is
256-byte blocks alternating ch0/ch1, ch0 coefs at 0x38, ch1 coefs at 0x68.
The fast decoder is a float approximation (lfilter per predictor run); it is
checked against the exact integer decoder in selftest().
"""
import hashlib
import os
import re
import struct
import subprocess
import sys

import numpy as np
from scipy.signal import lfilter

sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
from dgs2tool.arc import parse_arc  # noqa: E402

FF = (os.environ['TGAA_ROOT'] + r'\_ffmpeg\ffmpeg.exe')
PC = (os.environ['TGAA_ROOT'] + r'\TGAAC Steam\nativeDX11x64')
SPECIAL = os.path.join(PC, 'sound', 'stream', 'special')
BS = chr(92)

X = (os.environ['TGAA_WORK'] + '/model_tests' + r'\_current_extract')
TREES = {
    'TGAA2-base': ((os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA2-base-1.0.17-tree'),
                   [(os.environ['TGAA_ROOT'] + r'\dlc_story_audit\dgs2_base_romfs'),
                    X + r'\TGAA2-base-1.0.16-jpvoice\content0'], True),
    'TGAA1-base': ((os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-base-3.3.2-glyph'),
                   [(os.environ['TGAA_ROOT'] + r'\dlc_story_audit\basegame\rom'),
                    X + r'\TGAA1-base-3.2.4-jpvoice\content0'], True),
    'TGAA1-DLC': ((os.environ['TGAA_WORK'] + '/model_tests' + r'\_merge\TGAA1-DLC-1.0.16-glyph'),
                  [X + r'\TGAA1-DLC-1.0.12-jpvoice'], False),
    'TGAA2-DLC': ((os.environ['TGAA_WORK'] + '/model_tests' + r'\_realigned\TGAA2-EN-DLC-v1.8a'),
                  [X + r'\TGAA2-DLC-1.0.10-jpvoice'], False),
}

sha = lambda b: hashlib.sha256(b).hexdigest()


def header(d):
    h = {'ch': d[8]}
    h['samples'], h['rate'] = struct.unpack_from('<II', d, 0x0C)
    h['hdr_end'], h['size'] = struct.unpack_from('<II', d, 0x1C)
    h['o3'] = struct.unpack_from('<I', d, 0x34)[0]
    h['len'] = len(d)
    return h


def streams(root):
    """{key: bytes}; key = relpath (loose) or relpath::entryname (arc member)."""
    out = {}
    for dp, _, fs in os.walk(root):
        for f in sorted(fs):
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace(BS, '/')
            if f.endswith('.mca'):
                b = open(p, 'rb').read()
                if b[:4] == b'MADP':
                    out[rel] = b
            elif f.endswith('.arc'):
                try:
                    ents = parse_arc(open(p, 'rb').read())['entries']
                except Exception:
                    continue
                for e in ents:
                    if e.data[:4] == b'MADP':
                        out[rel + '::' + e.name.replace(BS, '/')] = e.data
    return out


def stqr_rows(root):
    """{basename: [(stqr relpath, size, samples, ch, rate)]} for every .stqr."""
    out = {}
    for dp, _, fs in os.walk(root):
        for f in fs:
            if not f.endswith('.stqr'):
                continue
            p = os.path.join(dp, f)
            b = open(p, 'rb').read()
            if b[:4] != b'STQR':
                continue
            count = struct.unpack_from('<I', b, 8)[0]
            table = struct.unpack_from('<I', b, 0x10)[0]
            rel = os.path.relpath(p, root).replace(BS, '/')
            for i in range(count):
                o = table + i * 36
                noff, size, samples, ch, rate = struct.unpack_from('<5I', b, o)
                end = b.index(b'\x00', noff)
                name = b[noff:end].decode('ascii', 'replace').replace(BS, '/').split('/')[-1]
                out.setdefault(name, []).append((rel, size, samples, ch, rate))
    return out


# ---------------------------------------------------------------- decoding

def _dec_channel(adpcm, coef, n, h1=0, h2=0):
    nfr = len(adpcm) // 8
    if nfr == 0 or n == 0:
        return np.zeros(n)
    a = np.frombuffer(adpcm[:nfr * 8], np.uint8).reshape(nfr, 8)
    ps = a[:, 0].astype(np.int64)
    scale = (1 << (ps & 0x0F)).astype(np.float64)
    pidx = (ps >> 4) & 7
    nb = a[:, 1:]
    hi = (nb >> 4).astype(np.int16)
    lo = (nb & 0x0F).astype(np.int16)
    nib = np.empty((nfr, 14), np.int16)
    nib[:, 0::2] = hi
    nib[:, 1::2] = lo
    nib[nib >= 8] -= 16
    x = (nib * scale[:, None]).reshape(-1)
    out = np.empty(nfr * 14)
    # runs of equal predictor
    ch = np.nonzero(np.diff(pidx))[0] + 1
    starts = np.concatenate([[0], ch])
    ends = np.concatenate([ch, [nfr]])
    y1, y2 = float(h1), float(h2)
    for s, e in zip(starts, ends):
        p = pidx[s]
        c1, c2 = coef[2 * p] / 2048.0, coef[2 * p + 1] / 2048.0
        seg = x[s * 14:e * 14]
        zi = np.array([c1 * y1 + c2 * y2, c2 * y1])
        y, _ = lfilter([1.0], [1.0, -c1, -c2], seg, zi=zi)
        if np.abs(y).max() > 32767:
            # exact integer path where the game clamps
            ic1, ic2 = coef[2 * p], coef[2 * p + 1]
            a1, a2 = int(round(y1)), int(round(y2))
            y = np.empty(len(seg))
            for k in range(len(seg)):
                v = (int(seg[k]) * 2048 + ic1 * a1 + ic2 * a2 + 1024) >> 11
                v = -32768 if v < -32768 else (32767 if v > 32767 else v)
                y[k] = v
                a2, a1 = a1, v
        out[s * 14:e * 14] = y
        y1 = y[-1]
        y2 = y[-2] if len(y) > 1 else y1
    out = np.clip(out, -32768, 32767)
    return out[:n] if len(out) >= n else np.concatenate([out, np.zeros(n - len(out))])


def decode(d):
    """-> (header, [channel float arrays]) decoded the way the game reads it."""
    h = header(d)
    o3, size, ch, n = h['o3'], h['size'], h['ch'], h['samples']
    data = d[o3:o3 + size]
    if ch == 1:
        coef = struct.unpack_from('<16h', d, 0x38)
        g, p, h1, h2 = struct.unpack_from('<4h', d, 0x58)
        return h, [_dec_channel(data, coef, n, h1, h2)]
    chans = []
    unit, step = 256, 256 * ch
    for c in range(ch):
        parts = [data[i + c * unit:i + (c + 1) * unit] for i in range(0, len(data) - step + 1, step)]
        rem = len(data) % step
        if rem:
            tail = data[len(data) - rem:]
            q = rem // ch
            parts.append(tail[c * q:(c + 1) * q])
        chans.append(b''.join(parts))
    out = []
    for c in range(ch):
        coef = struct.unpack_from('<16h', d, 0x38 + 0x30 * c)
        g, p, h1, h2 = struct.unpack_from('<4h', d, 0x58 + 0x30 * c)
        out.append(_dec_channel(chans[c], coef, n, h1, h2))
    return h, out


def ffload(path, rate=None, mono=True, filt=None, inputs=None):
    args = [FF, '-v', 'error']
    for p in (inputs or [path]):
        args += ['-i', p]
    if filt:
        args += ['-filter_complex', filt]
    if mono:
        args += ['-ac', '1']
    if rate:
        args += ['-ar', str(rate)]
    args += ['-f', 'f32le', '-acodec', 'pcm_f32le', '-']
    r = subprocess.run(args, capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode('utf-8', 'replace')[:300])
    x = np.frombuffer(r.stdout, np.float32).astype(np.float64) * 32768.0
    if not mono:
        return x.reshape(-1, 2)
    return x


def ffprobe_rate(path):
    r = subprocess.run([FF, '-hide_banner', '-i', path], capture_output=True)
    m = re.search(rb'Audio: [^,]+, (\d+) Hz, ([^,]+),', r.stderr)
    return (int(m.group(1)), m.group(2).decode()) if m else (None, None)


def selftest():
    sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\public_repo\tools\audio_tools'))
    import mca
    root = (os.environ['TGAA_ROOT'] + r'\dlc_story_audit\dgs2_base_romfs\sound\stream\voice\wav')
    fs = sorted(os.listdir(root))[:3]
    for f in fs:
        d = open(os.path.join(root, f), 'rb').read()
        ex = mca.decode(mca.parse_bytes(d)).astype(np.float64)
        h, (fa,) = decode(d)
        print('selftest', f, 'n', len(ex), 'maxdiff', float(np.abs(ex - fa).max()),
              'rms', float(np.sqrt((ex ** 2).mean())))


if __name__ == '__main__':
    selftest()
