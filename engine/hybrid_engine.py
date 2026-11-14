import cv2, numpy as np
from .image_analyzer import importance_map,symmetry_analysis
from .segmentation import segment_carpet_regions
from .geometry import target_intermediate_size
from .seam_carving import resize_by_seams
from .symmetry import mirror_blend
from .validation import validate_result
def hybrid_resize(image,output_size,source_physical,target_physical,preserve_symmetry=True,
                  max_change=0.25):
    h,w=image.shape[:2]; sym=symmetry_analysis(image); regions=segment_carpet_regions(image)
    imp=importance_map(image,True)
    mid,gw=target_intermediate_size((w,h),source_physical,target_physical,max_change)
    carved=resize_by_seams(image,mid,imp)
    if preserve_symmetry and sym["detected"]: carved=mirror_blend(carved,sym["axis"],.08)
    final=cv2.resize(carved,output_size,interpolation=cv2.INTER_LANCZOS4)
    val=validate_result(image,final,output_size)
    source_density = {"x_px_per_m": w / source_physical[0], "y_px_per_m": h / source_physical[1]}
    target_density = {"x_px_per_m": output_size[0] / target_physical[0],
                      "y_px_per_m": output_size[1] / target_physical[1]}
    density_ratio = {"x": target_density["x_px_per_m"] / source_density["x_px_per_m"],
                     "y": target_density["y_px_per_m"] / source_density["y_px_per_m"]}
    requested_ratio = output_size[0] / output_size[1]
    physical_ratio = target_physical[0] / target_physical[1]
    ratio_error = abs(requested_ratio / physical_ratio - 1.0)
    ratio_warnings = []
    source_image_ratio = w / h
    source_physical_ratio = source_physical[0] / source_physical[1]
    source_ratio_error = abs(source_image_ratio / source_physical_ratio - 1.0)
    if source_ratio_error > 0.03:
        ratio_warnings.append(
            f"هشدار: نسبت تصویر ورودی ({source_image_ratio:.4f}) با نسبت ابعاد فیزیکی ورودی ({source_physical_ratio:.4f}) بیش از ۳٪ اختلاف دارد؛ جهت یا ابعاد فیزیکی ورودی را بررسی کنید."
        )
    if ratio_error > 0.01:
        ratio_warnings.append(
            f"هشدار: نسبت پیکسلی خروجی ({requested_ratio:.4f}) با نسبت فیزیکی مقصد ({physical_ratio:.4f}) یکسان نیست؛ ابعاد خروجی را متناسب با مقصد تنظیم کنید."
        )
    warnings = list(gw) + ratio_warnings + val["warnings"] + [regions["note"],
        "بازسازی Texture به‌صورت خودکار روی نقوش اصلی اعمال نشده است.",
        "تراکم پیکسل بر متر گزارش شده و معادل تراکم گره دستگاه بافندگی نیست."]
    return {"image": final, "importance": imp, "regions": regions, "symmetry": sym,
            "intermediate_size": mid, "geometric_limit_percent": max_change * 100,
            "validation": val, "warnings": warnings,
            "geometry_check": {"source_image_aspect_ratio": source_image_ratio, "source_physical_aspect_ratio": source_physical_ratio, "source_aspect_ratio_error_percent": source_ratio_error * 100, "requested_aspect_ratio": requested_ratio, "target_physical_aspect_ratio": physical_ratio, "aspect_ratio_error_percent": ratio_error * 100, "matches_target": ratio_error <= 0.01},
            "physical_density": {"source": source_density, "target": target_density,
                                 "target_to_source_ratio": density_ratio}}
