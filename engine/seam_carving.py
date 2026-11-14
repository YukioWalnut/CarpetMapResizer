"""Fast importance-guided retargeting.

The previous one-seam-at-a-time dynamic program had O(k*H*W) work and
repeated Python loops. This compatibility API now uses smooth weighted maps
and OpenCV remapping, avoiding the apparent GUI freeze on large images.
"""
import cv2
import numpy as np


def _axis_map(profile: np.ndarray, out_len: int, strength: float = 0.65) -> np.ndarray:
    in_len = int(profile.size)
    if out_len < 1 or in_len < 1:
        raise ValueError("ابعاد تصویر باید مثبت باشند.")
    if out_len == in_len:
        return np.arange(in_len, dtype=np.float32)
    p = np.asarray(profile, dtype=np.float64)
    p = np.nan_to_num(p, nan=0.0, posinf=1.0, neginf=0.0)
    lo, hi = np.percentile(p, 5), np.percentile(p, 95)
    p = np.clip((p - lo) / (hi - lo), 0.0, 1.0) if hi > lo else np.zeros_like(p)
    density = 1.0 + float(np.clip(strength, 0.0, 1.5)) * p
    density = cv2.GaussianBlur(density.astype(np.float32).reshape(-1, 1),
                               (1, 0), sigmaX=0, sigmaY=max(1.0, in_len / 500)).ravel()
    cdf = np.concatenate(([0.0], np.cumsum(density, dtype=np.float64)))
    cdf /= cdf[-1]
    q = (np.arange(out_len, dtype=np.float64) + 0.5) / out_len
    coords = np.interp(q, cdf[1:], np.arange(in_len, dtype=np.float64))
    return np.clip(coords, 0, in_len - 1).astype(np.float32)


def resize_by_seams(image, target_size, importance=None):
    """Fast content-aware approximation; this is not literal seam carving."""
    tw, th = map(int, target_size)
    h, w = image.shape[:2]
    if tw < 1 or th < 1:
        raise ValueError("ابعاد مقصد باید مثبت باشند.")
    if importance is None:
        importance = np.zeros((h, w), np.float32)
    if importance.shape[:2] != (h, w):
        importance = cv2.resize(importance.astype(np.float32), (w, h))
    x_profile = np.mean(importance, axis=0)
    y_profile = np.mean(importance, axis=1)
    xs = _axis_map(x_profile, tw)
    ys = _axis_map(y_profile, th)
    map_x, map_y = np.meshgrid(xs, ys)
    out = cv2.remap(image, map_x, map_y, cv2.INTER_LANCZOS4,
                    borderMode=cv2.BORDER_REFLECT101)
    return out
