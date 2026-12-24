# Parse the animated-parameter keyframes of an MT Framework 3DS GUI file (TGAA1).
# Layout found empirically on opMessage01.gui:
#   header 0x130 bytes; u32 counts at 0x3c (animated params) and 0x40 (keys);
#   u32 offsets table at 0xa4: [8]=animated params (24 B each), [12]=keys (8 B each)
#   sequence table at offsets[1]: {u32 id, u32 frameCount, u32 nameoff, u32 pad}
#   object table at offsets[2]: 36 B each: {u32 nameoff/id, u32 type, u32 id, i32 -1,
#       u32 nameoff, u32 classhash, u32 firstInitParam, u32 idx, i32 -1}
#   animated param: {u8 type, u8 nkeys, u16 0, u32 0, u32 objId, u32 nameoff, u32 keyStart, u32 valueOff}
#   key: {u24 frame, u8 interp, u32 value}
# Usage: python gui_parse.py <file.gui> [--json out.json]
import struct, sys, json

def strtab(d):
    offs = struct.unpack_from('<38I', d, 0xa4)
    return offs

def parse(d):
    assert d[:4] == b'GUI\0'
    size = struct.unpack_from('<I', d, 8)[0]
    assert size == len(d), (size, len(d))
    counts = struct.unpack_from('<11I', d, 0x18)
    n_anim, n_cls, n_seq0, _, n_seq, n_obj0, n_obj, n_obj2, n_init, n_aparam, n_keys = counts
    offs = struct.unpack_from('<38I', d, 0xa4)
    str_off = offs[24]
    # sanity: find the string table by locating the animation name at offset 0
    def nm(o):
        e = d.find(b'\0', str_off + o)
        return d[str_off + o:e].decode('latin1')
    out = {'file_size': size, 'counts': counts, 'offsets': [hex(o) for o in offs], 'str_off': str_off}
    seq_off = offs[1]
    seqs = []
    for i in range(n_seq):
        sid, frames, no, pad = struct.unpack_from('<4I', d, seq_off + 16 * i)
        seqs.append({'id': sid, 'frames': frames, 'name': nm(no), 'off': seq_off + 16 * i})
    out['sequences'] = seqs
    obj_off = offs[2]
    objs = {}
    for i in range(n_obj):
        f = struct.unpack_from('<9I', d, obj_off + 36 * i)
        objs[f[2]] = {'name': nm(f[4]), 'type': hex(f[1]), 'off': obj_off + 36 * i}
    out['objects'] = objs
    ap_off = offs[5]
    key_off = offs[18]
    params = []
    for i in range(n_aparam):
        b = ap_off + 24 * i
        t, nk, z, z2, obj, no, ks, vo = struct.unpack_from('<BBHIIIII', d, b)
        keys = []
        for k in range(nk):
            kb = key_off + 8 * (ks + k)
            raw = struct.unpack_from('<I', d, kb)[0]
            frame, interp = raw & 0xffffff, raw >> 24
            val = struct.unpack_from('<I', d, kb + 4)[0]
            keys.append({'off': kb, 'frame': frame, 'interp': interp, 'val': val})
        params.append({'off': b, 'type': t, 'obj': obj, 'obj_name': objs.get(obj, {}).get('name', '?'),
                       'name': nm(no), 'key_start': ks, 'value_off': vo, 'keys': keys})
    out['params'] = params
    return out

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    o = parse(d)
    print('counts', o['counts'])
    print('offsets', o['offsets'])
    for s in o['sequences']:
        print('sequence', s)
    for k, v in o['objects'].items():
        print('object', k, v)
    for p in o['params']:
        print('\nparam @%04x type=%d obj=%d(%s) %s keys=%d key_start=%d value_off=0x%x' % (
            p['off'], p['type'], p['obj'], p['obj_name'], p['name'], len(p['keys']), p['key_start'], p['value_off']))
        for k in p['keys']:
            print('   @%04x frame %5d interp %d val 0x%x' % (k['off'], k['frame'], k['interp'], k['val']))
    if '--json' in sys.argv:
        json.dump(o, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
