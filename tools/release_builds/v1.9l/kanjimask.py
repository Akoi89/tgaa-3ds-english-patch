# Component-based glyph mask: dark components (vs local paper) whose bbox lies inside one of the given boxes.
import numpy as np, cv2


def comp_mask(J, boxes, thr=40, bgk=21, slack=1):
    Jf = J.astype(np.float32)
    L = Jf.mean(-1); bg = cv2.medianBlur(J, bgk).astype(np.float32).mean(-1)
    dark = ((bg - L) > thr).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(dark, 8)
    m = np.zeros(L.shape, bool); kept = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        for (bx0, by0, bx1, by1) in boxes:
            if x >= bx0 - slack and y >= by0 - slack and x + w <= bx1 + slack and y + h <= by1 + slack:
                m |= lab == i; kept.append((int(x), int(y), int(w), int(h), int(a))); break
    return m, kept


def overlay(J, m, path, box, s=4):
    from PIL import Image
    o = J.copy(); o[m] = (0.5 * o[m] + [0, 127, 127]).astype(np.uint8)
    x0, y0, x1, y1 = box
    Image.fromarray(o[y0:y1, x0:x1]).resize(((x1 - x0) * s, (y1 - y0) * s), Image.NEAREST).save(path)
