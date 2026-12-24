# -*- coding: utf-8 -*-
"""Dump shipped (CUR) and JP credit tiles to work/cur, work/jp as RGBA PNG + the gui bytes; print header facts."""
import os, struct, hashlib
from cn import *

for tag, root in (('cur', CUR), ('jp', JP)):
    d = os.path.join(WORK, tag); os.makedirs(d, exist_ok=True)
    for which in 'fs':
        for short, (full, data, e) in sorted(members(root, which).items()):
            if short.endswith('.tex'):
                a = decode(data)
                Image.fromarray(a, 'RGBA').save(os.path.join(d, short[:-4] + '.png'))
                if tag == 'cur':
                    print(tag, full, len(data), 'fmt', data[13], 'hdr', data[:20].hex())
            else:
                open(os.path.join(d, short), 'wb').write(data)
                print(tag, 'OTHER', full, len(data), hashlib.sha256(data).hexdigest()[:16])
