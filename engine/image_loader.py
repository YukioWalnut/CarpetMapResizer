from pathlib import Path
import io, numpy as np
from PIL import Image, ImageOps, ImageCms
SUPPORTED={".png",".jpg",".jpeg",".bmp",".tif",".tiff"}
def load_image(path):
    p=Path(path)
    if p.suffix.lower() not in SUPPORTED: raise ValueError(f"فرمت پشتیبانی نمی‌شود: {p.suffix}")
    with Image.open(p) as im:
        im=ImageOps.exif_transpose(im)
        meta={"format":im.format or p.suffix.upper(),"mode":im.mode,"icc":bool(im.info.get("icc_profile")),"dpi":im.info.get("dpi"),"alpha":"A" in im.getbands(),"size":im.size}
        icc=im.info.get("icc_profile")
        if icc:
            try:
                src=ImageCms.ImageCmsProfile(io.BytesIO(icc)); dst=ImageCms.createProfile("sRGB")
                alpha=im.getchannel("A") if im.mode=="RGBA" else None
                im=ImageCms.profileToProfile(im.convert("RGB"),src,dst,outputMode="RGB")
                if alpha: im.putalpha(alpha)
            except Exception: pass
        if "A" in im.getbands():
            a=np.asarray(im.convert("RGBA"),np.float32); alpha=a[...,3:4]/255
            arr=(a[...,:3]*alpha+255*(1-alpha)).clip(0,255).astype(np.uint8)
        else: arr=np.asarray(im.convert("RGB"),np.uint8)
    return np.ascontiguousarray(arr),meta
