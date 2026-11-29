#!/usr/bin/env python3
"""Recolor the Uncle's khaki jacket to EARTH-BROWN (#7A5230) in generated sheets (the klein references keep pulling the jacket back to tan).
    python3 recolor_uncle.py in.png out.png
Mask: olive/tan hue (HSV hue 18-32 deg*2 in OpenCV 15-32), moderate saturation, not skin (skin is lighter/pinker), above the knees (sandals excluded),
not the orange sash (hue < 15 and saturated) and not the towel (low saturation). Luminance is kept so folds and linen texture survive."""
import sys, numpy as np, cv2
def recolor(src, dst, target=(0x30, 0x52, 0x7A)):
    bgr = cv2.imread(src); h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    H, S, V = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    m = ((H >= 14) & (H <= 36) & (S >= 0.10) & (S <= 0.8) & (V >= 0.3) & (V <= 0.95) & ((V <= 0.80) | (H >= 19)) & ((S >= 0.18) | (H >= 19))).astype(np.uint8)
    yy = np.arange(h)[:, None] / h
    tall = h > w * 1.2
    if tall:
        m[(yy > 0.80).repeat(w, 1)] = 0            # sandals / feet
    if tall:
        m[(yy < 0.22).repeat(w, 1)] = 0             # head region: never recolor (bald head, face)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    # fill pale patches: inside the (closed) jacket body, pixels that are not white (towel), not orange (sash), not dark and not pink skin
    big = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))
    big = cv2.erode(big, np.ones((9, 9), np.uint8))
    if tall:
        big[(yy > 0.70).repeat(w, 1)] = 0
        big[(yy < 0.24).repeat(w, 1)] = 0
    pale = (S >= 0.08) & (S <= 0.5) & (V >= 0.6) & (H >= 15) & (H <= 40)          # pale tan linen (skin is pinker: hue below 15 or very high value)
    m = np.maximum(m, (big.astype(bool) & pale).astype(np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    mf = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
    th, ts, tv = cv2.cvtColor(np.uint8([[target]]), cv2.COLOR_BGR2HSV)[0, 0].astype(np.float32)
    lum = V[..., None]; ref_v = max(float(np.median(V[m > 0])), 0.01) if m.sum() else 0.6
    nv = np.clip(lum / ref_v * (tv / 255), 0, 1)
    out = np.stack([np.full_like(H, th), np.full_like(H, ts) * np.clip(0.9 + 0.2 * (S - 0.4), 0.8, 1.1), nv[..., 0] * 255], -1)
    rec = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    res = bgr.astype(np.float32) * (1 - mf) + rec * mf
    cv2.imwrite(dst, np.clip(res, 0, 255).astype(np.uint8)); return float(m.mean())
if __name__ == "__main__":
    print(recolor(sys.argv[1], sys.argv[2]))
