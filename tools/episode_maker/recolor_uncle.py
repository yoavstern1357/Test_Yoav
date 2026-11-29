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


def recolor_still(src, dst, target=(0x30, 0x52, 0x7A)):
    """Scene stills: khaki / olive / light-brown linen (OpenCV hue 21-42) -> earth-brown #7A5230, no geometric exclusions (skin, sash, sandals and trousers sit at other hues)."""
    bgr = cv2.imread(src); hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    H, S, V = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    m = ((H >= 14) & (H <= 42) & (S >= 0.20) & (S <= 0.62) & (V >= 0.25) & (V <= 0.90)).astype(np.uint8)
    sash = ((H >= 9) & (H <= 20) & (S > 0.42) & (V > 0.80)).astype(np.uint8)
    m[cv2.dilate(sash, np.ones((5, 5), np.uint8)) > 0] = 0                   # keep the orange sash orange
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)                  # only the jacket: the biggest blob (+ big neighbours), not walls / floor / trees
    if n > 1:
        big = st[1:, cv2.CC_STAT_AREA].max(); keep = [i + 1 for i in range(n - 1) if st[i + 1, cv2.CC_STAT_AREA] >= 0.5 * big]
        core = np.isin(lab, keep).astype(np.uint8)
        hull = cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (221, 221)))     # bridges the sash: pieces of the same jacket above and below it
        m = (m.astype(bool) & hull.astype(bool)).astype(np.uint8)
        n2, lab2, st2, _ = cv2.connectedComponentsWithStats(m, 8)
        m = np.isin(lab2, [i for i in range(1, n2) if st2[i, cv2.CC_STAT_AREA] > 0.004 * m.size]).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
    mf = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)[..., None]
    th, ts, tv = cv2.cvtColor(np.uint8([[target]]), cv2.COLOR_BGR2HSV)[0, 0].astype(np.float32)
    ref_v = max(float(np.median(V[m > 0])), 0.01) if m.sum() else 0.6
    nv = np.clip(tv / 255 * np.clip(1 + 0.45 * (V / ref_v - 1), 0.55, 1.12), 0, 1)
    out = np.stack([np.full_like(H, th), np.full_like(H, ts), nv * 255], -1)
    rec = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    cv2.imwrite(dst, np.clip(bgr.astype(np.float32) * (1 - mf) + rec * mf, 0, 255).astype(np.uint8)); return float(m.mean())
