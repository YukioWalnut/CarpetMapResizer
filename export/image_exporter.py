from pathlib import Path
from PIL import Image
from datetime import datetime
import json, numpy as np
def export_image(path,image,quality=95):
    p=Path(path); im=Image.fromarray(image)
    if p.suffix.lower() in (".jpg",".jpeg"): im.save(p,"JPEG",quality=quality,optimize=True,subsampling=0)
    else: im.save(p,"PNG",optimize=False)
def export_report(path,report):
    data={k:v for k,v in report.items() if k not in ("image","importance")}
    data["created_at"]=datetime.now().isoformat(timespec="seconds")
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
