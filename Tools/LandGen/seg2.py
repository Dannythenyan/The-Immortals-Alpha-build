import numpy as np, cv2, sys
im = cv2.imread('/mnt/user-data/uploads/47cbd0bd-image.png')
h,w = im.shape[:2]
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
H,S,V = [hsv[:,:,i].astype(np.int16) for i in range(3)]
water = ((H>=80)&(H<=135)&(S>40)) | ((H>=110)&(H<=165)&(V<120))
snow = (V>150)&(S<90)
land = (~water) | snow
# fungal grove + stillmire glow: purple/pink bright = land
glow = (H>=125)&(H<=175)&(V>=120)&(S>=60)
land |= glow
land = land.astype(np.uint8)*255
land = cv2.medianBlur(land, 9)
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))
land = cv2.morphologyEx(land, cv2.MORPH_CLOSE, k)
land = cv2.morphologyEx(land, cv2.MORPH_OPEN, k)
# frame/title/compass cleanup
land[:18,:]=0; land[-18:,:]=0; land[:,:18]=0; land[:,-18:]=0
cv2.rectangle(land,(700,5),(1240,62),0,-1)          # title banner
cv2.circle(land,(1822,706),85,0,-1)                 # compass
cv2.circle(land,(935,395),78,0,-1)                  # Loom of Light -> open ocean (floating isles later)
# drop tiny specks (ice floes/ships) < 120 px
n,lab,st,_ = cv2.connectedComponentsWithStats(land,8)
for i in range(1,n):
    if st[i,cv2.CC_STAT_AREA] < 120: land[lab==i]=0
cv2.imwrite('land_mask.png', land)
over = im.copy(); m=land>0
over[m] = (over[m]*0.45 + np.array([0,0,255])*0.55).astype(np.uint8)
cv2.imwrite('overlay2.jpg', cv2.resize(over,(w//2,h//2)))
n,lab,st,_ = cv2.connectedComponentsWithStats(land,8)
big = sorted([(st[i,cv2.CC_STAT_AREA],i,st[i,:4].tolist()) for i in range(1,n)], reverse=True)[:12]
for a,i,bb in big: print(a,bb)
