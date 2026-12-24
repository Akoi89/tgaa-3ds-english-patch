# -*- coding: utf-8 -*-
"""v1.9m round 2: stage the fixed British Objection atlas into fix_t1upd / fix_t2upd content0.
Asserts: both fresh extractions of the SHIPPED v1.9l update CIAs hold the atlas with sha256 ff8844d5..., the
new file is 4ba67fe8... and the same length and 20-byte header as the shipped one. Then copies."""
import hashlib, os, shutil, sys

W = (os.environ['TGAA_ROOT'] + r'\Final\_new\v1.9m_work')
REL = 'UI/1_ig/12_cutin/tex/bigfont_uk_default_GSM_NOMIP.tex'
NEW = (os.environ['TGAA_ROOT'] + r'\_gaps\v19m\bigfont\bigfont_uk_default_GSM_NOMIP.tex')
OLD_PREFIX, NEW_PREFIX = 'ff8844d5', '4ba67fe8'


def sha(b):
    return hashlib.sha256(b).hexdigest()


new = open(NEW, 'rb').read()
assert sha(new).startswith(NEW_PREFIX), sha(new)
for fresh, fix in (('fresh_t1upd', 'fix_t1upd'), ('fresh_t2upd', 'fix_t2upd')):
    src = os.path.join(W, fresh, 'content0', *REL.split('/'))
    old = open(src, 'rb').read()
    assert sha(old).startswith(OLD_PREFIX), (fresh, sha(old))
    assert len(old) == len(new) and old[:20] == new[:20] and old != new, (len(old), len(new))
    dst = os.path.join(W, fix, 'content0', *REL.split('/'))
    assert not os.path.exists(dst), 'already staged: ' + dst
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(NEW, dst)
    assert open(dst, 'rb').read() == new
    print(fresh, 'shipped', sha(old), 'len', len(old), '-> staged', dst, sha(new))
print('STAGED OK')
