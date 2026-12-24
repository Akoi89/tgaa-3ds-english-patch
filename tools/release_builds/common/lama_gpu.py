# -*- coding: utf-8 -*-
"""LaMa inpainting (big-lama TorchScript, <MODELS_ROOT>/big-lama.pt) that uses the GPU when torch can.

    out = lama_gpu.inpaint(rgb, mask, box, scale=2, clip=None)
rgb uint8 HxWx3, mask HxW (nonzero = fill), box (x0,y0,x1,y1) = region of interest. Crops the box plus
CONTEXT px, optional upscale, pads to a multiple of 8, runs the model, scales back and pastes ONLY the masked
pixels into a copy of rgb. clip (x0,y0,x1,y1) limits what the model sees (a panel or plate), so art outside
it is not copied in. Same call as picturebook/lama_inpaint.py, which runs on the CPU only.
"""
import os

import cv2
import numpy as np
import torch

MODEL = os.path.join(os.environ['MODELS_ROOT'], 'big-lama.pt')
CONTEXT = 48
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
_model = None


def model():
    global _model
    if _model is None:
        _model = torch.jit.load(MODEL, map_location=DEVICE)
        _model.eval()
    return _model


def inpaint(rgb, mask, box, scale=2, clip=None):
    H, W = mask.shape
    x0, y0, x1, y1 = box
    cx0, cy0 = max(0, x0 - CONTEXT), max(0, y0 - CONTEXT)
    cx1, cy1 = min(W, x1 + CONTEXT), min(H, y1 + CONTEXT)
    if clip is not None:
        cx0, cy0, cx1, cy1 = max(cx0, clip[0]), max(cy0, clip[1]), min(cx1, clip[2]), min(cy1, clip[3])
    crop = rgb[cy0:cy1, cx0:cx1]
    m = (mask[cy0:cy1, cx0:cx1] > 0).astype(np.uint8)
    h, w = m.shape
    if scale != 1:
        crop_s = cv2.resize(crop, (w * scale, h * scale), interpolation=cv2.INTER_CUBIC)
        m_s = cv2.resize(m, (w * scale, h * scale), interpolation=cv2.INTER_NEAREST)
    else:
        crop_s, m_s = crop, m
    hs, ws = m_s.shape
    ph, pw = (-hs) % 8, (-ws) % 8
    img = np.pad(crop_s, ((0, ph), (0, pw), (0, 0)), mode='reflect')
    mm = np.pad(m_s, ((0, ph), (0, pw)), mode='constant')
    t_img = (torch.from_numpy(np.ascontiguousarray(img)).permute(2, 0, 1)[None].float() / 255.0).to(DEVICE)
    t_m = torch.from_numpy(mm)[None, None].float().to(DEVICE)
    with torch.inference_mode():
        out = model()(t_img, t_m)
    res = (out[0].permute(1, 2, 0).float().cpu().numpy() * 255.0).clip(0, 255).astype(np.uint8)[:hs, :ws]
    if scale != 1:
        res = cv2.resize(res, (w, h), interpolation=cv2.INTER_AREA)
    outimg = rgb.copy()
    sel = m.astype(bool)
    outimg[cy0:cy1, cx0:cx1][sel] = res[sel]
    return outimg
