# -*- coding: utf-8 -*-
"""List the shipped text and every valid split / rewrap for the 8 target pages."""
import os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, (os.environ['TGAA_WORK'] + '/model_tests' + r'\_bubble'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\dlc_icons\tgaa2-en-patch'))
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\testimony_pipeline'))
import bubble
import bubble_fix as bf
import pxwidth
from dgs2tool.gmd import parse_gmd_bytes

J = (os.environ['TGAA_WORK'] + r'\v19n\text')
T = os.path.join(J, 'trees')
TARGETS = [
    ('TGAA1', '_sce02_c107_0001', 'L_EVI_START'),
    ('TGAA1', '_sce02_c107_0005', 'L_EVI_START'),
    ('TGAA1', '_sce04_c307_0010', 'L_TF_START_B'),
    ('TGAA2', '_sce00_c006_0050', 'L_THRUST_3D_START'),
    ('TGAA2', '_sce01_c104_0030', 'L_THRUST_3D_START'),
    ('TGAA2', '_sce01_c104_0040', 'L_THRUST_3D_START'),
    ('TGAA2', '_sce04_c102_0030', 'L_POINT_START'),
]


def advs():
    out = {}
    for g in ('TGAA1', 'TGAA2'):
        gfd = pxwidth.font_from_arc(os.path.join(T, g, 'c00', 'archive', 'UI_cmn_jpn.arc'),
                                    os.path.join(J, 'tmp', g + '_font00.gfd'))
        out[g] = pxwidth.advances(gfd)
    return out


def path(g, f):
    return os.path.join(T, g, 'c00', 'script', '_output', f + '_jpn.gmd')


def wl(text, adv):
    return [bubble.px(l, adv) for l in bubble.page_lines(text)]


if __name__ == '__main__':
    A = advs()
    for g, f, lab in TARGETS:
        adv = A[g]
        d = parse_gmd_bytes(open(path(g, f), 'rb').read())
        e = [x for x in d['entries'] if x['label'] == lab][0]
        p0 = e['text'].split('<PAGE>')[0]
        lead = bf.LEAD.match(p0).group(0)
        tail = bf.TAIL.search(p0).group(0)
        body = p0[len(lead):len(p0) - len(tail)]
        toks = bf.tokens(body)
        print(g, f, lab, 'widths', wl(p0, adv), 'total one-line', bf.width(toks, adv))
        if bf.best_lines(toks, adv) is not None:
            print('   rewrap:', repr(bf.join(toks, bf.best_lines(toks, adv))))
            continue
        for i in range(1, len(toks)):
            a, b = toks[:i], toks[i:]
            ba, bb = bf.best_lines(a, adv), bf.best_lines(b, adv)
            if ba is None or bb is None:
                continue
            print('   split@%2d  A[%s] %s | B[%s] %s' % (
                i, bf.width(a, adv), repr(bf.join(a, ba)), bf.width(b, adv), repr(bf.join(b, bb))))
