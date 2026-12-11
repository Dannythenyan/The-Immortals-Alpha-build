"""Build segment S1 (Heartland east + Sovern north + volcano) as a UE landscape heightmap,
blending into the existing land (which stays on top inside its footprint)."""
import numpy as np, cv2, json, os
M=43.0; RES=20.0; Q=5.0                     # m/px, m/sample of gen grid, m/quad
SEA=204760.0; ZS=400.0; ZOFF=600.0          # cm, landscape z-scale, actor offset (m) above sea
A=json.load(open('anchor.json'))
h=np.load('height_m.npy')                   # padded map grid, (row=map y+60, col=map x+60)*M/RES
EX0,EY0,EX1,EY1=-652730,-380960,831780,616100
def map_from_ue(X,Y):  # -> map px (unpadded)
    return 585+(Y-(-380960))/(M*100), 400-(X-350000)/(M*100)
# existing land heights (m) on 200 m grid: rows from X1 down, cols from Y0
E=np.load('existing_grid.npy')
E=np.where(E>330,np.nan,E)
mask=~np.isnan(E); Ef=E.copy()
# fill holes by nearest valid
from scipy import ndimage
idx=ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True)
Ef=E[tuple(idx)]
Ef=ndimage.median_filter(Ef,size=3)
def existing(X,Y):
    r=(831780-X)/20000.0; c=(Y-EY0)/20000.0
    return cv2.remap(Ef.astype(np.float32), c.astype(np.float32), r.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
seg=dict(name='S1_Heartland_Sovern', map_rect=[560,250,1000,660])
mx0,my0,mx1,my1=seg['map_rect']
X0=350000-(my1-400)*M*100; X1=350000-(my0-400)*M*100
Y0=-380960+(mx0-585)*M*100; Y1=-380960+(mx1-585)*M*100
nxq=(X1-X0)/(Q*100); nyq=(Y1-Y0)/(Q*100)
cx=int(np.ceil(nxq/255)); cy=int(np.ceil(nyq/255)); NX=cx*255+1; NY=cy*255+1
print('S1 comps',cx,cy,'res',NX,NY, 'km',NX*Q/1000,NY*Q/1000)
# image: col -> X, row -> Y
Xs=X0+np.arange(NX)*Q*100; Ys=Y0+np.arange(NY)*Q*100
XX,YY=np.meshgrid(Xs,Ys)               # shape (NY,NX)
mpx,mpy=map_from_ue(XX,YY)
gx=((mpx+60)*M/RES).astype(np.float32); gy=((mpy+60)*M/RES).astype(np.float32)
hg=cv2.remap(h,gx,gy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
inside=(XX>=EX0)&(XX<=EX1)&(YY>=EY0)&(YY<=EY1)
Ex=existing(XX,YY)
# distance (m) outside the footprint
dx=np.maximum(np.maximum(EX0-XX,XX-EX1),0); dy=np.maximum(np.maximum(EY0-YY,YY-EY1),0)
dout=np.hypot(dx,dy)/100.0
# nearest edge height of existing land
Xc=np.clip(XX,EX0,EX1); Yc=np.clip(YY,EY0,EY1); Eedge=existing(Xc,Yc)
t=np.clip(dout/1500.0,0,1); t=t*t*(3-2*t)
out=np.where(inside,0,Eedge*(1-t)+hg*t)
# inside: stay 30 m under the existing surface, except where existing is open sea and new land rises above it
under=Ex-30.0
newland_over_sea=(Ex<-5)&(hg>Ex+2)
out=np.where(inside, np.where(newland_over_sea, hg, under), out)
os.makedirs('tiles',exist_ok=True)
v=np.clip(np.round((out-ZOFF)*100.0/ZS*128.0+32768),0,65535).astype(np.uint16)
cv2.imwrite('tiles/S1_Heartland_Sovern.png', v)
info=dict(name=seg['name'],resolution=[NX,NY],components=[cx,cy],location_cm=[float(X0),float(Y0),SEA+ZOFF*100],scale=[Q*100,Q*100,ZS],
          section_size=255, sections_per_component=1, h_range_m=[float(out.min()),float(out.max())])
json.dump(info,open('tiles/S1_Heartland_Sovern.json','w'),indent=1); print(info)
# preview (north up): transpose so X runs up
pv=np.clip((out+60)/260,0,1); land=out>0
img=np.dstack([np.where(land,0.25+0.5*pv,0.45),np.where(land,0.45+0.4*pv,0.30),np.where(land,0.25+0.4*pv,0.12)])
img=np.ascontiguousarray(np.flipud(np.transpose((img*255).astype(np.uint8),(1,0,2))))  # rows X desc, cols Y asc
cv2.rectangle(img,(int((EY0-Y0)/500),int((X1-EX1)/500)),(int((EY1-Y0)/500),int((X1-EX0)/500)),(0,0,255),6)
cv2.imwrite('tiles/S1_preview.jpg', cv2.resize(img,(900,int(900*img.shape[0]/img.shape[1]))))
