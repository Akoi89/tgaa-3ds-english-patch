# -*- coding: utf-8 -*-
"""TGAA2-Base-enbanner.cia (v1.9l) came out of makerom declaring 0.0.0 in TMD and ticket although
cci_to_cia.py passed -ver 32. The shipped banner CIA (banner_tools/_out, fa936215...) declares 0.2.0 (32) in both.
Rewrite the version only, with cia.py Cia.write(version=(0, 2, 0)) (TMD +0x1DC and ticket +0x1E6, hashes redone);
contents are passed through unchanged and asserted byte-identical.
    python -B fix_banner_cia_version.py"""
import hashlib, os, sys
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
from cia import Cia   # noqa: E402
N = (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9l')
SRC = os.path.join(N, 'TGAA2-Base-enbanner.cia')
TMP = os.path.join(N, 'TGAA2-Base-enbanner.cia.tmp')
a = Cia(SRC)
print('before: version %s, contents %d' % (a.version(), a.count))
b = a.write(TMP, version=(0, 2, 0))
assert b.version() == (0, 2, 0)
assert b.count == a.count and all(bytes(x) == bytes(y) for x, y in zip(a.contents, b.contents)), 'contents changed'
print('after: version %s; all %d contents byte-identical to the makerom output' % (b.version(), b.count))
os.replace(TMP, SRC)
h = hashlib.sha256(open(SRC, 'rb').read()).hexdigest()
print('wrote %s, %d bytes, sha256 %s' % (SRC, os.path.getsize(SRC), h))
