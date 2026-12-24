import sys, os, re, glob
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/testimony_pipeline'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'/dlc_icons/tgaa2-en-patch'))
sys.stdout.reconfigure(encoding='utf-8')
import pxwidth
from dgs2tool.arc import parse_arc
H = (os.environ['TGAA_ROOT'] + r'/_gaps/issue1_20261007/')
T = H + '_trees/'
_cache = {}

def fonts_in(tree):
    """{name: gfd bytes} for every gfd in the tree (loose or in arcs)."""
    out = {}
    for p in glob.glob(T + tree + '/**/*.gfd', recursive=True):
        out[os.path.relpath(p, T + tree).replace(os.sep, '/')] = open(p, 'rb').read()
    for p in glob.glob(T + tree + '/**/*.arc', recursive=True):
        try:
            a = parse_arc(open(p, 'rb').read())
        except Exception:
            continue
        for e in a['entries']:
            if e.name.endswith('.gfd'):
                out[os.path.relpath(p, T + tree).replace(os.sep, '/') + '::' + e.name] = e.data
    return out

def adv(tree, fontname='font00'):
    key = (tree, fontname)
    if key in _cache: return _cache[key]
    for n, b in fonts_in(tree).items():
        if fontname + '_jpn.gfd' in n or n.endswith(fontname + '_jpn.gfd'):
            tmp = H + '_font_%s_%s.gfd' % (tree, fontname)
            open(tmp, 'wb').write(b)
            a = pxwidth.advances(tmp)
            _cache[key] = a
            return a
    raise KeyError((tree, fontname))

TAG = re.compile(r'<[^>]*>')
def px(s, a):
    return sum(a.get(ord(c), 0) for c in s)

if __name__ == '__main__':
    for t in ['T1base', 'T2base', 'T2dlc', 'T1dlc']:
        fs = fonts_in(t)
        print(t, [(n, len(b)) for n, b in fs.items()])
