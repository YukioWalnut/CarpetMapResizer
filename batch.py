"""Command-line batch entry point for reproducible carpet-map conversions."""
import argparse
import json
from pathlib import Path

from engine.image_loader import load_image
from engine.hybrid_engine import hybrid_resize
from engine.standard_engine import standard_resize
from engine.image_analyzer import importance_map
from engine.validation import validate_result, validate_saved_file
from export.image_exporter import export_image, export_report


def pair(value):
    try:
        a, b = value.lower().replace("×", "x").split("x", 1)
        result = (float(a), float(b))
        if min(result) <= 0:
            raise ValueError
        return result
    except Exception as exc:
        raise argparse.ArgumentTypeError("فرمت ابعاد باید مانند 4x3 باشد.") from exc


def main():
    parser = argparse.ArgumentParser(description="Carpet Map Resizer batch processor")
    parser.add_argument("input", help="مسیر تصویر ورودی")
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--source", type=pair, default=(4.0, 3.0), help="ابعاد فیزیکی منبع، مانند 4x3")
    parser.add_argument("--target", type=pair, default=(3.6, 2.5), help="ابعاد فیزیکی مقصد، مانند 3.6x2.5")
    parser.add_argument("--size", type=pair, help="رزولوشن سفارشی به صورت عرضxارتفاع پیکسل؛ پیش‌فرض برابر ورودی")
    parser.add_argument("--method", choices=("standard", "hybrid", "both"), default="hybrid")
    parser.add_argument("--max-change", type=float, default=25.0, help="حد تغییر هر محور، درصد؛ 0 تا 25")
    parser.add_argument("--no-symmetry", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.max_change <= 25:
        parser.error("--max-change باید بین 0 و 25 باشد.")

    image, meta = load_image(args.input)
    h, w = image.shape[:2]
    out_size = (int(args.size[0]), int(args.size[1])) if args.size else (w, h)
    if min(out_size) < 1:
        parser.error("رزولوشن خروجی باید مثبت باشد.")
    dest = Path(args.output_dir)
    dest.mkdir(parents=True, exist_ok=True)
    methods = ("standard", "hybrid") if args.method == "both" else (args.method,)
    summary = {"input": str(Path(args.input).resolve()), "input_size": [w, h],
               "output_size": list(out_size), "source_physical_m": args.source,
               "target_physical_m": args.target, "input_metadata": meta, "results": {}}
    for method in methods:
        if method == "standard":
            output = standard_resize(image, out_size)
            result = {"image": output, "importance": importance_map(image),
                      "validation": validate_result(image, output, out_size), "warnings": []}
        else:
            result = hybrid_resize(image, out_size, args.source, args.target,
                                   not args.no_symmetry, args.max_change / 100.0)
        stem = Path(args.input).stem + "_" + method
        image_path = dest / (stem + ".png")
        report_path = dest / (stem + ".json")
        export_image(image_path, result["image"])
        saved = validate_saved_file(image_path, out_size)
        if not saved["valid"]:
            raise RuntimeError(f"فایل ذخیره‌شده معتبر نیست: {image_path}")
        report = {k: v for k, v in result.items() if k not in ("image", "importance")}
        report.update({"method": method, "input": str(Path(args.input).resolve()),
                       "input_metadata": meta, "output_file": str(image_path.resolve()),
                       "saved_file_validation": saved})
        export_report(report_path, report)
        summary["results"][method] = {"image": str(image_path), "report": str(report_path),
                                      "validation": result["validation"], "warnings": result.get("warnings", [])}
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
