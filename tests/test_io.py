import numpy as np
from PIL import Image
from engine.image_loader import load_image
from engine.validation import validate_saved_file
from export.image_exporter import export_image


def test_png_alpha_is_composited_and_dimensions_are_dynamic(tmp_path):
    rgba = np.zeros((23, 37, 4), dtype=np.uint8)
    rgba[..., 0] = 200
    rgba[..., 3] = 128
    path = tmp_path / "alpha.png"
    Image.fromarray(rgba, "RGBA").save(path)
    image, meta = load_image(path)
    assert image.shape == (23, 37, 3)
    assert image.dtype == np.uint8
    assert meta["size"] == (37, 23)
    assert image[0, 0, 0] in range(225, 230)
    assert image[0, 0, 1] in range(125, 130)


def test_png_export_roundtrip(tmp_path):
    image = np.full((17, 29, 3), 123, dtype=np.uint8)
    path = tmp_path / "result.png"
    export_image(path, image)
    report = validate_saved_file(path, (29, 17))
    assert report["valid"]
    assert report["lossless"]
    assert report["format"] == "PNG"
