import cv2, numpy as np
def symmetry_analysis(image):
    h,w=image.shape[:2]; scale=min(1.,640/max(h,w))
    a=cv2.resize(image,(max(2,int(w*scale)),max(2,int(h*scale))))
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY).astype(np.float32)
    sx=1-float(np.mean(np.abs(g-g[:,::-1]))/255)
    sy=1-float(np.mean(np.abs(g-g[::-1,:]))/255)
    return {"score":max(sx,sy),"axis":"vertical" if sx>=sy else "horizontal","detected":max(sx,sy)>=.82,"vertical_axis_score":sx,"horizontal_axis_score":sy}
def analyze_structure(image):
    h,w=image.shape[:2]; gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    blur=cv2.GaussianBlur(gray,(0,0),max(1,min(h,w)/250))
    edge=cv2.Canny(blur,45,130).astype(np.float32)/255
    band=max(2,int(min(h,w)*.075)); border=np.zeros((h,w),np.float32)
    border[:band]=1;border[-band:]=1;border[:,:band]=1;border[:,-band:]=1
    yy,xx=np.mgrid[0:h,0:w]; center=((((xx-(w-1)/2)/(w*.24))**2+((yy-(h-1)/2)/(h*.24))**2)<=1).astype(np.float32)
    detail=cv2.GaussianBlur(edge,(0,0),max(2,min(h,w)/80))
    return {"gray":gray,"edge":edge,"border_mask":border,"center_mask":center,"local_detail":detail,"band_px":band}
def importance_map(image,protect_border=True):
    s=analyze_structure(image); imp=.70*s["local_detail"]+.18*s["edge"]+.12*s["center_mask"]
    if protect_border: imp=np.maximum(imp,.88*s["border_mask"])
    lo,hi=np.percentile(imp,2),np.percentile(imp,99)
    return np.clip((imp-lo)/(hi-lo+1e-8),0,1).astype(np.float32)
