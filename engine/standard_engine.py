import cv2
def standard_resize(image,output_size): return cv2.resize(image,output_size,interpolation=cv2.INTER_LANCZOS4)
