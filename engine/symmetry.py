import numpy as np
def symmetric_energy(energy,axis):
    return .5*(energy+ (energy[:,::-1] if axis=="vertical" else energy[::-1,:]))
def mirror_blend(image,axis,amount=.08):
    mirrored=image[:,::-1] if axis=="vertical" else image[::-1,:]
    return np.clip(image.astype(np.float32)*(1-amount)+mirrored.astype(np.float32)*amount,0,255).astype(np.uint8)
