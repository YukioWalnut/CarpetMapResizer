"""Conservative exemplar-based texture repair helpers.

These routines are optional/manual tools. They must not be applied automatically to
large or semantically important carpet motifs because repeated patterns can be
copied incorrectly.
"""
import cv2
import numpy as np


def patch_texture_repair(image, mask, radius=5):
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("تصویر باید RGB سه‌کاناله باشد.")
    if mask.shape[:2] != image.shape[:2]:
        raise ValueError("ابعاد ماسک و تصویر برابر نیست.")
    m = (mask > 0).astype(np.uint8) * 255
    if np.count_nonzero(m) > image.shape[0] * image.shape[1] * .03:
        raise ValueError("تعمیر بیش از ۳٪ تصویر برای جلوگیری از بافت مصنوعی مجاز نیست.")
    return cv2.cvtColor(cv2.inpaint(cv2.cvtColor(image, cv2.COLOR_RGB2BGR), m,
                                    radius, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)


def exemplar_texture_repair(image, mask, patch_size=9):
    """Fill a small mask from the closest matching known patch in the same image.

    A confidence-weighted frontier is grown inward. Candidate source patches are
    required to be entirely outside the repair mask. This is classical exemplar
    synthesis, not a learned semantic model.
    """
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("تصویر باید RGB سه‌کاناله باشد.")
    if mask.shape[:2] != image.shape[:2]:
        raise ValueError("ابعاد ماسک و تصویر برابر نیست.")
    if patch_size < 3 or patch_size % 2 == 0:
        raise ValueError("اندازه patch باید عدد فرد و حداقل ۳ باشد.")
    h, w = image.shape[:2]
    unknown = (mask > 0).astype(np.uint8)
    count = int(unknown.sum())
    if count == 0:
        return image.copy(), {"repaired_pixels": 0, "method": "exemplar"}
    if count > h * w * .03:
        raise ValueError("تعمیر بیش از ۳٪ تصویر مجاز نیست؛ از ابزار تخصصی‌تر استفاده کنید.")
    if h < patch_size + 2 or w < patch_size + 2:
        raise ValueError("تصویر برای اندازه patch انتخاب‌شده کوچک است.")

    out = image.copy()
    original_valid = (unknown == 0).astype(np.uint8)
    radius = patch_size // 2
    # A candidate patch is valid only if every source pixel is known.
    valid = cv2.erode(original_valid, np.ones((patch_size, patch_size), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0)
    if not np.any(valid):
        raise ValueError("برای بازسازی، patch سالم کافی در تصویر وجود ندارد.")

    remaining = unknown.copy()
    repaired = 0
    iterations = 0
    while np.any(remaining):
        iterations += 1
        if iterations > count + 2:
            raise RuntimeError("فرایند بازسازی در تعداد مراحل ایمن متوقف شد.")
        known = (remaining == 0).astype(np.uint8)
        frontier = cv2.dilate(known, np.ones((3, 3), np.uint8)) - known
        frontier = (frontier > 0).astype(np.uint8) * remaining
        ys, xs = np.where(frontier > 0)
        if len(xs) == 0:
            raise RuntimeError("مرز قابل دسترسی برای ادامه بازسازی پیدا نشد.")
        # Work from the most supported frontier pixel first.
        best = None
        for y, x in zip(ys, xs):
            y0, y1 = max(0, y-radius), min(h, y+radius+1)
            x0, x1 = max(0, x-radius), min(w, x+radius+1)
            known_patch = known[y0:y1, x0:x1]
            support = int(known_patch.sum())
            if best is None or support > best[0]:
                best = (support, int(y), int(x), y0, y1, x0, x1)
        _, y, x, y0, y1, x0, x1 = best
        # Use a fixed-size patch, shifting it inward at image boundaries.
        py0 = min(max(0, y-radius), h-patch_size); px0 = min(max(0, x-radius), w-patch_size)
        template = out[py0:py0+patch_size, px0:px0+patch_size]
        tmask = (remaining[py0:py0+patch_size, px0:px0+patch_size] == 0).astype(np.uint8) * 255
        if int(tmask.sum()) < 255 * 3:
            raise ValueError("اطلاعات پیرامونی برای تطبیق patch کافی نیست؛ ماسک را کوچک‌تر کنید.")
        scores = cv2.matchTemplate(image, template, cv2.TM_SQDIFF, mask=tmask)
        # Exclude patches touching the original unknown area.
        candidate_valid = valid[:scores.shape[0], :scores.shape[1]] > 0
        scores[~candidate_valid] = np.inf
        if not np.isfinite(scores).any():
            raise ValueError("هیچ patch سالمی برای تطبیق پیدا نشد.")
        sy, sx = np.unravel_index(np.argmin(scores), scores.shape)
        source_patch = image[sy:sy+patch_size, sx:sx+patch_size]
        target = out[py0:py0+patch_size, px0:px0+patch_size]
        local_unknown = remaining[py0:py0+patch_size, px0:px0+patch_size] > 0
        target[local_unknown] = source_patch[local_unknown]
        remaining[py0:py0+patch_size, px0:px0+patch_size][local_unknown] = 0
        repaired += int(local_unknown.sum())
    return out, {"repaired_pixels": repaired, "method": "exemplar", "patch_size": patch_size,
                 "note": "بازسازی نمونه‌محور کلاسیک است و باید بصری بازبینی شود."}
