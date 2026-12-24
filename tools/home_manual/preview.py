#!/usr/bin/env python3
"""preview: rough PNG of an eManual content layout, for eyeballing overflow (NOT font-faithful).

  preview.py <treedir> <layout> <out.png> [--scale 2] [--table widths.json]
  preview.py --all <treedir> <outdir> [--scale 2] [--table widths.json] [--size large|small]

The page is 320 px wide x the lyt1 height (2x by default) under a header strip. Each non-empty txt1 pane is drawn at its
absolute position, one glyph at a time at the advance the fitted width table gives (Arial is only the stand-in shape,
sized so its average glyph width matches the table).  Thin blue rectangles = pane boxes; RED rectangle = the text
(table width + character spacing + the one-em padding the panes carry) is wider than its pane; red also when the text
runs past the right edge of the page.  Grey squares = pic1 bullets, light bars = full width pic1 (header/footer).
A solid blue line is the layout bottom, an orange dashed line is the lowest y the filler allows text to end at
(footer bar, or the start of the next layout of the same page). Text in PURPLE contains a character whose width is only an
estimate (not in the fitted table): check those lines by eye.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filler as F  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

FONT_DIR = os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts')
FONT_PATHS = [os.path.join(FONT_DIR, n) for n in ('arial.ttf', 'segoeui.ttf', 'verdana.ttf')]
TOL = 3.0          # px of slack before a pane is flagged (the width fit has up to 2.7 px error on the 1,163 kept rows)
HEADER = 28


def _font_path():
    for p in FONT_PATHS:
        if os.path.isfile(p):
            return p
    raise SystemExit('no TrueType font found in ' + ', '.join(FONT_PATHS))


_cache = {}


def _font(size):
    k = round(size, 1)
    if k not in _cache:
        _cache[k] = ImageFont.truetype(_font_path(), k)
    return _cache[k]


def render(layout_bytes, table, scale=2.0, title='', sibling=None):
    L = F.read_layout(layout_bytes)
    W, H = L['W'], L['H']
    sc = float(scale)
    img = Image.new('RGB', (int(W * sc), int(H * sc) + HEADER), (255, 255, 255))
    d = ImageDraw.Draw(img)
    oy = HEADER
    d.rectangle([0, oy, int(W * sc) - 1, oy + int(H * sc) - 1], fill=(240, 234, 220))

    def X(v):
        return v * sc

    def Y(v):
        return oy + v * sc

    # pictures
    for q in L['pics']:
        box = [X(q['ax']), Y(q['dy']), X(q['ax'] + q['w']), Y(q['dy'] + q['h'])]
        if q['kind'] == 'wnd1':
            d.rectangle(box, outline=(205, 150, 90))
        elif q['w'] >= 0.9 * W:
            d.rectangle(box, fill=(222, 214, 196), outline=(190, 180, 160))
        else:
            d.rectangle(box, fill=(165, 165, 165), outline=(110, 110, 110))
    # font size: Arial average glyph width matched to the table, over this layout's own text
    f1000 = ImageFont.truetype(_font_path(), 1000)
    tw = aw = 0.0
    for p in L['panes']:
        t = p['text'].replace('\n', '')
        if t:
            tw += table.width(t, p['fsx'])
            aw += f1000.getlength(t) / 1000.0
    px_size = tw / aw if aw else 14.0
    ncol = None
    if L['panes']:
        import collections
        ncol = collections.Counter(p['color'] for p in L['panes'] if p['text']).most_common(1)[0][0] if any(p['text'] for p in L['panes']) else None
    overflow = 0
    n_unfit = 0
    for p in L['panes']:
        t = p['text']
        if not t:
            continue
        # pane box
        d.rectangle([X(p['ax']), Y(p['dy']), X(p['ax'] + p['w']), Y(p['dy'] + min(p['h'], p['fsy']))], outline=(150, 175, 215))
        unfit = table.unfitted(t)
        col = (40, 40, 40) if p['color'] == ncol else (200, 70, 0)
        if unfit:
            col = (140, 0, 200)           # purple: a character whose width is only an estimate
            n_unfit += 1
        x = p['ax']
        yy = p['dy']
        font = _font(px_size * (p['fsx'] / F.REF_FS) * sc * 1.0)
        est_w = 0.0
        for line_i, ln in enumerate(t.split('\n')):
            x = p['ax']
            for c in ln:
                if c != ' ':
                    d.text((X(x), Y(yy + line_i * p['fsy'])), c, fill=col, font=font)
                a = table.adv(c) * p['fsx'] + p['cs']
                x += a
            if line_i == 0:
                est_w = x - p['ax']
            if ln == '' and line_i:
                break
        too_wide = est_w + p['fsx'] > p['w'] + TOL
        past_edge = p['ax'] + est_w > W + 0.5
        if too_wide or past_edge:
            overflow += 1
            d.rectangle([X(p['ax']) - 1, Y(p['dy']) - 1, X(p['ax'] + max(p['w'], est_w)) + 1, Y(p['dy'] + p['fsy']) + 1],
                        outline=(230, 0, 0), width=max(1, int(sc)))
    # bottom markers
    lim, _ = F.bottom_limit(L, 24.0, sibling)
    d.line([0, Y(H) - 1, int(W * sc), Y(H) - 1], fill=(0, 60, 220), width=max(1, int(sc)))
    x = 0
    while x < W * sc:
        d.line([x, Y(lim), min(x + 6 * sc, W * sc), Y(lim)], fill=(240, 130, 0), width=max(1, int(sc / 2)))
        x += 10 * sc
    d.rectangle([0, 0, int(W * sc), HEADER - 1], fill=(30, 30, 30))
    hf = ImageFont.truetype(_font_path(), 11)
    d.text((4, 2), 'ROUGH PREVIEW, not font-faithful (Arial stand-in at table widths): checks overflow only', fill=(255, 255, 255), font=hf)
    d.text((4, 15), '%s  %gx%g  red=wider than pane  purple=estimated-width chars (%d)  blue=layout bottom  orange=text limit  overflow: %d' % (title, W, H, n_unfit, overflow),
           fill=(255, 220, 120), font=hf)
    return img, overflow


def render_file(tree, rel, out, scale=2.0, table_path=F.DEFAULT_TABLE):
    path = F.resolve_layout(tree, rel)
    with open(path, 'rb') as f:
        b = f.read()
    img, ov = render(b, F.WidthTable.load(table_path), scale, os.path.basename(path), F.sibling_top(path))
    img.save(out)
    return ov


def render_all(tree, outdir, scale=2.0, table_path=F.DEFAULT_TABLE, size='large'):
    os.makedirs(outdir, exist_ok=True)
    table = F.WidthTable.load(table_path)
    n = 0
    for arc in sorted(os.listdir(os.path.join(tree, 'arcs'))):
        if not arc.endswith('_' + size):
            continue
        bd = os.path.join(tree, 'arcs', arc, 'blyt')
        for fn in sorted(os.listdir(bd)):
            if not fn.endswith('.bclyt') or '_bg' in fn or '_info' in fn:
                continue
            with open(os.path.join(bd, fn), 'rb') as f:
                img, ov = render(f.read(), table, scale, fn, F.sibling_top(os.path.join(bd, fn)))
            img.save(os.path.join(outdir, fn[:-6] + '.png'))
            n += 1
            print('%s -> %d overflow panes' % (fn, ov))
    print('%d previews in %s' % (n, outdir))


def main(argv):
    a = argv[1:]

    def opt(name, default, conv=str):
        if name in a:
            i = a.index(name)
            v = a[i + 1]
            del a[i:i + 2]
            return conv(v)
        return default

    scale = opt('--scale', 2.0, float)
    size = opt('--size', 'large')
    table = opt('--table', F.DEFAULT_TABLE)
    if a and a[0] == '--all' and len(a) == 3:
        render_all(a[1], a[2], scale, table, size)
        return 0
    if len(a) == 3:
        ov = render_file(a[0], a[1], a[2], scale, table)
        print('wrote %s (%d overflow panes)' % (a[2], ov))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
