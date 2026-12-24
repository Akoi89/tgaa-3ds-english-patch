# -*- coding: utf-8 -*-
"""Rebuild a CIA from a modified romfs tree.

    python build.py <shell.cia> <out.cia> <maj.min.mic> <index>=<tree> ...

Two different methods, and using the wrong one ships a broken title:

  NoCrypto NCCH (flag 0x18F bit 2 set -- the base-game update CXIs)
      splice the new romfs in place and repair the header. NEVER
      `3dstool -c -t cxi`: it does not reproduce Nintendo's layout and the
      result does not boot.

  Encrypted CFA (every DLC content here)
      the romfs on disk is ciphertext, so an in-place splice writes plaintext
      into an encrypted region -- the DLC then shows a PADLOCK and "Returning
      to title screen". Rebuild through 3dstool instead, which re-encrypts:
          3dstool -xtf cfa old.ncch --header h.bin --romfs plain.romfs
          3dstool -ctf cfa new.cfa  --header h.bin --romfs new.romfs
      Both halves of that round-trip are null-tested below before use.

Which one applies is decided by measurement, not by file name: if the stored
superblock hash reproduces from the romfs bytes present, it is plaintext.

The CIA is written to <out.cia>.part and renamed to <out.cia> only once it has
verified; a failed run leaves an existing <out.cia> alone.
"""
import filecmp
import os
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from cia import Cia
from ncch import splice, verify

TOOL = os.environ.get('THREEDSTOOL', '3dstool.exe')

# idx -> (mode, romfs file, source tree); read back by check_rebuilt()
BUILT = {}


def run(*args):
    r = subprocess.run([TOOL] + list(args), capture_output=True, text=True)
    return r


def make_romfs(tree, out):
    run('-ctf', 'romfs', out, '--romfs-dir', tree)
    if not (os.path.exists(out) and os.path.getsize(out)):
        raise SystemExit('romfs build failed for %s' % tree)
    return out


def rebuild_content(blob, tree, tmp, idx):
    """Return the new NCCH for one content, by whichever method it needs."""
    old = os.path.join(tmp, 'c%02d.ncch' % idx)
    open(old, 'wb').write(blob)
    ok, f = verify(blob)
    new_romfs = make_romfs(tree, os.path.join(tmp, 'new%02d.romfs' % idx))

    if ok:
        out = splice(blob, open(new_romfs, 'rb').read())
        BUILT[idx] = ('plain', new_romfs, tree)
        print('    content %-2d  plaintext splice   %.1f -> %.1f MB'
              % (idx, len(blob) / 1048576, len(out) / 1048576))
        return out

    hdr = os.path.join(tmp, 'h%02d.bin' % idx)
    plain = os.path.join(tmp, 'p%02d.romfs' % idx)
    run('-xtf', 'cfa', old, '--header', hdr, '--romfs', plain)
    if not os.path.exists(hdr):
        raise SystemExit('could not take the header off content %d' % idx)

    # null-test: header + the ORIGINAL romfs must reproduce this content byte
    # for byte, or the rebuild is not faithful and must not be trusted
    probe = os.path.join(tmp, 'probe%02d.cfa' % idx)
    run('-ctf', 'cfa', probe, '--header', hdr, '--romfs', plain)
    if open(probe, 'rb').read() != blob:
        raise SystemExit('content %d fails its null round-trip' % idx)

    out_p = os.path.join(tmp, 'new%02d.cfa' % idx)
    run('-ctf', 'cfa', out_p, '--header', hdr, '--romfs', new_romfs)
    out = open(out_p, 'rb').read()
    BUILT[idx] = ('encrypted', new_romfs, tree)
    print('    content %-2d  encrypted rebuild  %.1f -> %.1f MB  (null test passed)'
          % (idx, len(blob) / 1048576, len(out) / 1048576))
    return out


def check_rebuilt(idx, content, tmp):
    """Prove the rebuilt content really carries the romfs it was built from,
    and that this romfs holds the same files as the tree.
    Returns an empty string if it does, else the reason it does not.

    plaintext: the stored superblock hash must match the romfs bytes present.
    encrypted: that hash covers ciphertext, so instead read the rebuilt content
    back through 3dstool (which decrypts) and compare with the romfs we fed in.
    """
    mode, romfs, tree = BUILT[idx]
    if mode == 'plain':
        res = verify(content)
        if not res or not res[0]:
            return 'stored romfs hash does not match the romfs in the content'
        off = struct.unpack_from('<I', content, 0x1B0)[0] * 0x200
        size = struct.unpack_from('<I', content, 0x1B4)[0] * 0x200
        want, got = open(romfs, 'rb').read(), content[off:off + size]
        if got[:len(want)] != want or got[len(want):].strip(b'\0'):
            return 'the romfs in the rebuilt content differs from the one fed in'
        return check_tree(idx, romfs, tree, tmp)
    cfa = os.path.join(tmp, 'chk%02d.cfa' % idx)
    back = os.path.join(tmp, 'chk%02d.romfs' % idx)
    open(cfa, 'wb').write(content)
    run('-xtf', 'cfa', cfa, '--romfs', back)
    if not (os.path.exists(back) and os.path.getsize(back)):
        return '3dstool could not read the romfs back out of the rebuilt content'
    want, got = open(romfs, 'rb').read(), open(back, 'rb').read()
    if got[:len(want)] != want or got[len(want):].strip(b'\0'):
        return 'the romfs read back from the rebuilt content differs from the one fed in'
    return check_tree(idx, romfs, tree, tmp)


def file_list(root):
    return {os.path.relpath(os.path.join(dp, f), root)
            for dp, _, fs in os.walk(root) for f in fs}


def check_tree(idx, romfs, tree, tmp):
    """Extract the newly built romfs and compare it with the tree: same relative
    file names, same bytes. Returns '' or the reason they differ."""
    back = os.path.join(tmp, 'tree%02d' % idx)
    try:
        run('-xtf', 'romfs', romfs, '--romfs-dir', back)
        want, got = file_list(tree), file_list(back)
        if want != got:
            return ('the built romfs does not hold the tree\'s files: %d missing, %d extra, e.g. %s'
                    % (len(want - got), len(got - want), sorted(want ^ got)[:3]))
        for rel in sorted(want):
            if not filecmp.cmp(os.path.join(tree, rel), os.path.join(back, rel), shallow=False):
                return 'the built romfs differs from the tree in %s' % rel
        return ''
    finally:
        shutil.rmtree(back, ignore_errors=True)


def same_path(a, b):
    if os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b):
        return True
    na, nb = (os.path.normcase(os.path.realpath(os.path.abspath(x))) for x in (a, b))
    return na == nb


def main():
    shell, out_path, ver = sys.argv[1], sys.argv[2], sys.argv[3]
    trees = {}
    for a in sys.argv[4:]:
        i, t = a.split('=', 1)
        trees[int(i)] = t
    version = tuple(int(x) for x in ver.split('.'))
    if len(version) != 3 or not all(0 <= v <= m for v, m in zip(version, (63, 63, 15))):
        raise SystemExit('version %s does not fit a CIA: it needs three numbers, at most 63.63.15' % ver)
    if not trees:
        raise SystemExit('nothing to build: give at least one idx=tree')

    if same_path(shell, out_path):
        raise SystemExit('refusing: out.cia is the shell CIA itself (%s)' % out_path)
    for i, t in sorted(trees.items()):
        if not any(fs for _, _, fs in os.walk(t)):
            raise SystemExit('content %d: %s is not a folder with files in it' % (i, t))
    part = out_path + '.part'
    if os.path.lexists(part):
        raise SystemExit('refusing: %s already exists; remove it first' % part)

    try:
        c = Cia(shell)
        print('  %s : %d contents, version %d.%d.%d'
              % (os.path.basename(shell), c.count, *c.version()))
        # claim the name: from here on the .part is ours to delete
        open(part, 'xb').close()
        try:
            tmp = tempfile.mkdtemp(prefix='ciabuild')
            try:
                replace = {i: rebuild_content(c.contents[i], t, tmp, i)
                           for i, t in sorted(trees.items())}
                chk = c.write(part, replace=replace, version=version)
                failed = []
                for i in sorted(replace):
                    why = check_rebuilt(i, chk.contents[i], tmp)
                    if why:
                        failed.append((i, why))
                    else:
                        print('     content %-2d verified in the rebuilt CIA' % i)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            for i, why in failed:
                print('     content %-2d NOT VERIFIED: %s' % (i, why))
            if failed:
                raise SystemExit('verification failed')
            os.replace(part, out_path)
        finally:
            if os.path.lexists(part):       # still there only if something failed
                os.remove(part)
    except BaseException as e:
        print('  NOT VERIFIED: %s: %s' % (type(e).__name__, e))
        print('  FAIL: %s was not written' % out_path)
        sys.exit(1)
    print('  -> %s : %d contents, version %d.%d.%d, %.1f MB'
          % (os.path.basename(out_path), chk.count, *chk.version(),
             os.path.getsize(out_path) / 1048576))

if __name__ == '__main__':
    main()
