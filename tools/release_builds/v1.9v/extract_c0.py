import os, sys, subprocess
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
from cia import Cia
TOOL = (os.environ['TGAA_ROOT'] + r'\3dstool\3dstool.exe')
cia_path, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
c = Cia(cia_path)
blob = c.contents[0]
assert blob[0x100:0x104] == b'NCCH'
typ = 'cxi' if blob[0x18D] & 2 else 'cfa'
p = os.path.join(work, 'c00.ncch')
open(p, 'wb').write(blob)
rom = os.path.join(work, 'c00.romfs')
d = os.path.join(work, 'tree')
r = subprocess.run([TOOL, '-xtf', typ, p, '--romfs', rom], capture_output=True, text=True)
print(typ, r.returncode, r.stdout[-200:], r.stderr[-200:])
r = subprocess.run([TOOL, '-xtf', 'romfs', rom, '--romfs-dir', d], capture_output=True, text=True)
print('romfs', r.returncode, r.stderr[-200:])
os.remove(p); os.remove(rom)
