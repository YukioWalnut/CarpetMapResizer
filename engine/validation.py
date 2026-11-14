import numpy as np
from PIL import Image
from .image_analyzer import symmetry_analysis


def validate_result(source, output, expected_size):
    h, w = output.shape[:2]
    before = symmetry_analysis(source)
    after = symmetry_analysis(output)
    warnings = []
    dimensions_ok = (w, h) == tuple(expected_size)
    if not dimensions_ok:
        warnings.append("ابعاد خروجی با رزولوشن درخواستی برابر نیست.")
    if output.dtype != np.uint8:
        warnings.append("نوع داده خروجی uint8 نیست؛ ذخیره نهایی باید بررسی شود.")
    if not np.isfinite(output).all():
        warnings.append("مقادیر غیرمعتبر در تصویر خروجی وجود دارد.")
    symmetry_drop = before["detected"] and after["score"] < before["score"] - .08
    if symmetry_drop:
        warnings.append("امتیاز تقارن پس از تبدیل کاهش محسوسی داشته است.")
    accepted = dimensions_ok and output.dtype == np.uint8 and np.isfinite(output).all() and not symmetry_drop
    return {
        "dimensions_ok": dimensions_ok,
        "pixel_count": int(w * h),
        "source_pixel_count": int(source.shape[1] * source.shape[0]),
        "symmetry_before": before,
        "symmetry_after": after,
        "symmetry_drop": bool(symmetry_drop),
        "warnings": warnings,
        "accepted": bool(accepted),
        "status": "قابل بررسی" if accepted else "تأییدنشده"
    }


def validate_saved_file(path, expected_size):
    with Image.open(path) as im:
        size = im.size
        fmt = im.format
        mode = im.mode
        im.verify()
    return {"size": size, "format": fmt, "mode": mode,
            "valid": size == tuple(expected_size), "lossless": fmt == "PNG"}
