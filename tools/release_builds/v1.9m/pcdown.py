# -*- coding: utf-8 -*-
"""Downscale helpers for Capcom PC art (premultiplied-alpha area average, exact integer factor)."""
import numpy as np


def down(a, f):
    """RGBA uint8 (H,W,4) -> (H/f, W/f, 4) by premultiplied box average (what a 4:1 mip would do)."""
    a = a.astype(np.float64)
    H, W = a.shape[:2]
    al = a[..., 3:4] / 255.0
    pm = np.concatenate([a[..., :3] * al, al], -1)
    pm = pm.reshape(H // f, f, W // f, f, 4).mean((1, 3))
    alpha = pm[..., 3:4]
    rgb = np.where(alpha > 1e-6, pm[..., :3] / np.maximum(alpha, 1e-6), 0)
    return np.concatenate([rgb, alpha * 255], -1).round().clip(0, 255).astype(np.uint8)
