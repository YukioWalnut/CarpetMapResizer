import numpy as np
from .image_analyzer import analyze_structure
def segment_carpet_regions(image):
    s=analyze_structure(image); border=s["border_mask"]>0; center=s["center_mask"]>0
    motif=(s["local_detail"]>np.percentile(s["local_detail"],58))&(~border)
    background=(~border)&(~center)&(~motif)
    return {"border":border.astype(np.uint8),"center_candidate":center.astype(np.uint8),
            "motif_candidate":motif.astype(np.uint8),"background_candidate":background.astype(np.uint8),
            "confidence":.35,"note":"تقسیم‌بندی هندسی/لبه‌محور و تقریبی است؛ برچسب معنایی ترنج تضمین نمی‌شود."}
