# -*- coding: utf-8 -*-
"""TGAA1-base-3.2.5, a TEST build: released 3.2.4 with the cutscene audio rebuilt.

    python testimony_pipeline/build_tgaa1_325_anime_test.py

Why it exists: the seven `sound/stream/anime/wav/go_anime_*.mca` in every build
up to 3.2.4 are hard clipped, because `import_anime.py` took ffmpeg's stem sum
back as s16 and ffmpeg chopped everything past full scale before the script
could see it. It was audible on hardware over the opening narration. The fix is
in `import_anime.py` (float sum, limiter); this puts the result in a CIA so it
can be heard in the game. PLAYTEST_20260919/CRACKLE_FOUND_20260920.md has the
measurements.

Input : Final/_CURRENT/TGAA1-base-3.2.4.cia, the released build, as the shell;
        dlc_ai_voice/_shipped/TGAA1-base-3.2.4-staged/content0 as the romfs;
        Capcom's Japanese donors via ANIME_JP, and the Chronicles stems.
Change: those seven .mca, and the title-screen stamp "ENG 3.2.4" -> "ENG 3.2.5".
        THE STAMP IS THE POINT OF THE VERSION BUMP: an install that silently
        did not take looks exactly like a fix that did not work, and the title
        screen is the only way to tell them apart from the sofa.
Checks: .code differs from the released build in the stamp bytes and nothing
        else; every other content byte-identical; the built CIA is re-extracted
        and exactly the seven .mca differ from the staged tree; each one is the
        size of Capcom's slot; TMD reads 3.2.5.

NOT A RELEASE. Nothing is promoted, no xdelta, no jpvoice, no docs.
"""
import hashlib
import os
import shutil
import struct
import subprocess
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'testimony_pipeline'))
sys.path.insert(0, os.path.join(R, 'dlc_ai_voice'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia                                        # noqa: E402
from patch_code_string import exefs_files, MU              # noqa: E402
from build_tgaa1_324_bounce import code_of                 # noqa: E402

SHELL = os.path.join(R, 'Final', '_CURRENT', 'TGAA1-base-3.2.4.cia')
SRC = os.path.join(R, 'dlc_ai_voice', '_shipped', 'TGAA1-base-3.2.4-staged', 'content0')
JPDIR = os.path.join(R, 'dlc_story_audit', 'basegame', 'rom', 'sound', 'stream', 'anime')
WORKROOT = os.path.join(R, 'PLAYTEST_20260919', '_testbuild')
WORK = os.path.join(WORKROOT, '_tree325')
STAMPED = os.path.join(WORKROOT, 'TGAA1-base-3.2.5-shell.cia')
OUT = os.path.join(WORKROOT, 'TGAA1-base-3.2.5-TEST.cia')
REL = 'sound/stream/anime/wav'
STAMP_OLD, STAMP_NEW = b'ENG 3.2.4', b'ENG 3.2.5'
OLD_V, NEW_V = (3, 2, 4), (3, 2, 5)


def stamp_ncch(ncch):
    """Only the title-screen version literal, and the two hashes it invalidates."""
    d = bytearray(ncch)
    assert d[0x100:0x104] == b'NCCH' and d[0x18F] & 4, 'content 0 is not NoCrypto'
    exo, files = exefs_files(d)
    hreg = struct.unpack_from('<I', d, 0x1A8)[0] * MU
    for i, name, start, size in files:
        if name != b'.code':
            continue
        code = bytearray(d[start:start + size])
        assert bytes(code).count(STAMP_OLD) == 1, 'stamp %r not found exactly once' % STAMP_OLD
        code = bytearray(bytes(code).replace(STAMP_OLD, STAMP_NEW))
        d[start:start + size] = code
        d[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20] = hashlib.sha256(bytes(code)).digest()
        break
    else:
        raise SystemExit('no .code in ExeFS')
    d[0x1C0:0x1E0] = hashlib.sha256(bytes(d[exo:exo + hreg])).digest()
    return bytes(d)


def check_stamp_only(src, out):
    a, b = Cia(src), Cia(out)
    assert b.version() == NEW_V, b.version()
    assert len(a.contents) == len(b.contents)
    for k in range(1, len(a.contents)):
        assert a.contents[k] == b.contents[k], 'content %d changed' % k
    na, nb = a.contents[0], b.contents[0]
    exo, files = exefs_files(nb)
    hreg = struct.unpack_from('<I', nb, 0x1A8)[0] * MU
    assert hashlib.sha256(nb[exo:exo + hreg]).digest() == nb[0x1C0:0x1E0], 'ExeFS superblock hash bad'
    for i, name, start, size in files:
        assert hashlib.sha256(nb[start:start + size]).digest() == \
            nb[exo + 0x200 - (i + 1) * 0x20:exo + 0x200 - i * 0x20], name
    ca, cb = code_of(na), code_of(nb)
    diff = [i for i in range(len(ca)) if ca[i] != cb[i]]
    s = ca.find(STAMP_OLD)
    want = {s + j for j in range(len(STAMP_OLD)) if STAMP_OLD[j] != STAMP_NEW[j]}
    assert set(diff) == want, 'unexpected .code diff: %d bytes vs %d intended' % (len(diff), len(want))
    code_start = [st for i, n, st, sz in files if n == b'.code'][0]
    other = [i for i in range(len(na)) if na[i] != nb[i]
             and not (code_start <= i < code_start + len(ca))
             and not (exo <= i < exo + 0x200) and not (0x1C0 <= i < 0x1E0)]
    assert not other, 'content 0 differs outside .code and its hashes at %d places' % len(other)
    return len(diff)


def main():
    assert Cia(SHELL).version() == OLD_V, 'shell is not the released 3.2.4'
    os.makedirs(WORKROOT, exist_ok=True)

    c = Cia(SHELL)
    c.write(STAMPED, replace={0: stamp_ncch(c.contents[0])}, version=NEW_V)
    n = check_stamp_only(SHELL, STAMPED)
    print('stamped shell: %d .code bytes changed (the version literal only), '
          'every other content identical' % n)

    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(SRC, WORK)
    env = dict(os.environ, ANIME_JP=JPDIR,
               FFMPEG=os.environ.get('FFMPEG') or os.path.join(R, '_ffmpeg', 'ffmpeg.exe'))
    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'import_anime.py'),
                        '--apply', WORK], capture_output=True, text=True, env=env)
    print(r.stdout, r.stderr[-600:])
    if r.returncode:
        raise SystemExit('import_anime.py failed')

    built = {}
    for fn in sorted(os.listdir(os.path.join(WORK, *REL.split('/')))):
        if not fn.endswith('.mca'):
            continue
        p = os.path.join(WORK, *REL.split('/'), fn)
        slot = os.path.getsize(os.path.join(JPDIR, 'wav', fn))
        assert os.path.getsize(p) == slot, '%s is %d bytes, Capcom\'s slot is %d' % (fn, os.path.getsize(p), slot)
        built[REL + '/' + fn] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    assert len(built) == 7, built

    r = subprocess.run([sys.executable, os.path.join(R, 'testimony_pipeline', 'build.py'),
                        STAMPED, OUT, '3.2.5', '0=%s' % WORK], capture_output=True, text=True)
    print(r.stdout[-1200:], r.stderr[-1200:])
    if r.returncode:
        raise SystemExit('build.py failed')

    import extract_shipped as es
    name = 'TGAA1-base-3.2.5-TEST'
    dest = os.path.join(es.OUT, name)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    es.extract(name, OUT)
    dest0 = os.path.join(dest, 'content0')
    diff, missing = [], []
    for dp, _, fs in os.walk(SRC):
        for fn in fs:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, SRC).replace(os.sep, '/')
            q = os.path.join(dest0, *rel.split('/'))
            if not os.path.exists(q):
                missing.append(rel)
            elif open(p, 'rb').read() != open(q, 'rb').read():
                diff.append(rel)
    n_src = sum(len(fs) for _, _, fs in os.walk(SRC))
    n_dst = sum(len(fs) for _, _, fs in os.walk(dest0))
    print('re-extracted %d files (staged %d), %d differ, %d missing' %
          (n_dst, n_src, len(diff), len(missing)))
    assert sorted(diff) == sorted(built), 'unexpected romfs difference: %s' % sorted(diff)
    assert not missing and n_dst == n_src
    for rel, want in built.items():
        got = hashlib.sha256(open(os.path.join(dest0, *rel.split('/')), 'rb').read()).hexdigest()
        assert got == want, rel
    o = Cia(OUT)
    assert o.version() == NEW_V, o.version()
    assert code_of(Cia(STAMPED).contents[0]) == code_of(o.contents[0]), '.code changed in the splice'
    h = hashlib.sha256(open(OUT, 'rb').read()).hexdigest()
    print('\nOK %s' % OUT)
    print('   version 3.2.5, title screen will read ENG 3.2.5')
    print('   7 romfs files changed, all cutscene audio, each exactly Capcom\'s slot size')
    print('   sha256 %s' % h)
    print('   %d bytes' % os.path.getsize(OUT))


if __name__ == '__main__':
    main()
