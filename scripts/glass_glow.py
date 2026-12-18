# Adds a soft luminous halo (white with a lilac-pink tint) behind a straight-alpha RGBA render.
import numpy as np, cv2, sys
def saturate(rgba, k=2.0):
    rgb = rgba[..., :3].copy(); hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1]*k, 0, 255); out = rgba.copy(); out[..., :3] = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB); return out
def glow(rgba, strength=1.6, sigma=None):
    rgba = saturate(rgba, 1.25)
    h, w = rgba.shape[:2]; sigma = sigma or max(h, w)*.045
    a = rgba[..., 3].astype(np.float32)/255
    halo = cv2.GaussianBlur(a, (0, 0), sigma)*strength
    halo2 = cv2.GaussianBlur(a, (0, 0), sigma*2.5)*strength*.6
    col_in = np.array([1.0, .96, .87]); col_out = np.array([1.0, .905, .76])   # white core, lilac outer
    ga = np.clip(halo + halo2, 0, 1)
    gc = (col_in*halo[..., None] + col_out*halo2[..., None])/np.maximum(ga[..., None], 1e-4)
    oc = rgba[..., :3].astype(np.float32)/255
    inside = cv2.GaussianBlur((a > .02).astype(np.float32), (0, 0), 3)
    ga = ga*(1 - .62*inside)          # keep the yellow halo outside, so the pastel colours stay clean
    lum = (oc @ np.array([.3, .5, .2]))*a
    bloom = cv2.GaussianBlur(np.clip(lum - .55, 0, 1), (0, 0), sigma*.5)[..., None]*.9
    oc = np.clip(oc + bloom*np.array([1.0, .97, .9]), 0, 1)
    ga = np.clip(ga + bloom[..., 0]*.6, 0, 1)
    A = a + ga*(1 - a)
    C = (oc*a[..., None] + gc*ga[..., None]*(1 - a[..., None]))/np.maximum(A[..., None], 1e-4)
    return np.dstack([np.clip(C, 0, 1)*255, np.clip(A, 0, 1)*255]).astype(np.uint8)
