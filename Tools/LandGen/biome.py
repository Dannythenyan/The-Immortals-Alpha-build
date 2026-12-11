"""Biome macro-colour map from the painted World Map of the Realms (labels/icons smoothed away)."""
import cv2, numpy as np
src = cv2.imread('/mnt/user-data/uploads/47cbd0bd-image.png')          # 1955x830 BGR
mask = cv2.imread('land_mask.png', 0) > 127
# 1) kill thin strokes (text, outlines, ships) with a strong median, twice
a = cv2.medianBlur(src, 9); a = cv2.medianBlur(a, 15); a = cv2.medianBlur(a, 15)
# 2) land-only normalised blur so the sea colour never bleeds into the coasts
m = mask.astype(np.float32)
def nblur(img, s):
    num = cv2.GaussianBlur(img.astype(np.float32)*m[...,None], (0,0), s)
    den = cv2.GaussianBlur(m, (0,0), s)[...,None]
    return num/np.maximum(den,1e-4), den[...,0]
b, den = nblur(a, 6)
# 3) fill the sea with the nearest land colour (terrain coasts wander a little from the painted ones)
inv = (~mask).astype(np.uint8)
_, lab = cv2.distanceTransformWithLabels(inv, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
ys, xs = np.nonzero(mask); 
idx = np.zeros(lab.max()+1, np.int64)
zero = np.argwhere(inv==0)
idx[lab[zero[:,0],zero[:,1]]] = np.arange(len(zero))
near = zero[idx[lab]]
c = b.copy(); c[~mask] = b[near[~mask][:,0], near[~mask][:,1]]
c = cv2.GaussianBlur(c, (0,0), 1.5)
# 4) gentle saturation boost so the painted look survives the terrain textures
hsv = cv2.cvtColor(np.clip(c,0,255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
hsv[...,1] = np.clip(hsv[...,1]*1.15, 0, 255)
out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
cv2.imwrite('biome_color_full.png', out)
cv2.imwrite('T_BiomeColor_Realms.png', cv2.resize(out, (2048,1024), interpolation=cv2.INTER_CUBIC))
prev = out.copy(); prev[~mask] = (prev[~mask]*0.35 + np.array([120,70,20])*0.65).astype(np.uint8)
cv2.imwrite('biome_preview.jpg', prev, [cv2.IMWRITE_JPEG_QUALITY, 88])
print('ok', out.shape)
