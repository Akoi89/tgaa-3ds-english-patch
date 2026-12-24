import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, (os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work'))
import numpy as np, cv2
from PIL import Image
import icon as I
D = (os.environ['TGAA_WORK'] + r'\pics\redraw\gemini_fit\medical')
rt = np.array(Image.open(os.path.join(D, 'RT_G2d.png')).convert('RGB')).astype(np.float32)
old = np.array(Image.open((os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work\erased.png')).convert('RGB')).astype(np.float32)
Wn = np.dstack([I.warp_to_icon(rt[:, :, c]) for c in range(3)])
Wo = np.dstack([I.warp_to_icon(old[:, :, c]) for c in range(3)])
ratio = np.clip(Wn / np.maximum(Wo, 1), 0.3, 3.0)
rect = np.zeros((512, 512), np.float32); rect[6:346, 262:506] = 1
covc = I.warp_to_icon(rect)
face = cv2.erode((covc > 0.999).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
out = I.erased.copy()
out[face] = out[face] * ratio[face]
out = np.clip(np.round(out), 0, 255).astype(np.uint8)
Image.fromarray(out).save(os.path.join(D, 'icon128_G2d.png'))
ji = I.icon.astype(np.uint8)
diff = (out != ji).any(-1)
shadow = cv2.dilate((covc > 0.001).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
print('icon: %d px differ from JP icon, all inside card: %s' % (diff.sum(), bool((diff & ~shadow).sum() == 0)))
old_i = np.array(Image.open(os.path.join(D, 'icon128_G.png')).convert('RGB')).astype(int)
print('differs from icon128_G (G2c): %d px, max %d' % ((np.abs(old_i - out.astype(int)).sum(-1) > 0).sum(), np.abs(old_i - out.astype(int)).max()))
a = Image.open(os.path.join(D, 'icon128_G.png')).convert('RGB'); b = Image.fromarray(out)
s = Image.new('RGB', (128 * 2 * 2 + 6, 256), (255, 255, 255))
s.paste(a.resize((256, 256), Image.NEAREST), (0, 0)); s.paste(b.resize((256, 256), Image.NEAREST), (262, 0))
s.save(os.path.join(D, 'SBS2x_icon_G2c_vs_G2d.png'))
