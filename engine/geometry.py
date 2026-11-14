import math

MAX_GEOMETRIC_CHANGE = 0.25

def target_intermediate_size(input_size, source_physical, target_physical,
                             max_change=MAX_GEOMETRIC_CHANGE):
    """Calculate target geometry with a configurable per-axis change limit.

    max_change is a fraction: 0.25 means +/-25% relative to input pixels.
    """
    w, h = input_size
    sw, sh = source_physical
    tw, th = target_physical
    if min(w, h, sw, sh, tw, th) <= 0:
        raise ValueError("ابعاد باید مثبت باشند.")
    if not math.isfinite(max_change) or not 0.0 <= max_change <= 1.0:
        raise ValueError("حد تغییر هندسی باید بین صفر تا ۱۰۰ درصد باشد.")
    area = w * h
    aspect = (tw / th)
    desired_w = math.sqrt(area * aspect)
    desired_h = math.sqrt(area / aspect)
    min_w, max_w = w * (1 - max_change), w * (1 + max_change)
    min_h, max_h = h * (1 - max_change), h * (1 + max_change)
    iw = min(max(desired_w, min_w), max_w)
    ih = min(max(desired_h, min_h), max_h)
    warnings = []
    if abs(iw - desired_w) > 1 or abs(ih - desired_h) > 1:
        warnings.append(
            f"تغییر هندسی به محدودیت ±{max_change * 100:g}% در هر محور رسید؛ نسبت پیکسلی میانی ممکن است دقیقاً با نسبت فیزیکی مقصد منطبق نباشد."
        )
    return (max(2, round(iw)), max(2, round(ih))), warnings
