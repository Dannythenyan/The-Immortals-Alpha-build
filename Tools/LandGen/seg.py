"""Build one landscape segment heightmap + weightmaps from the global world height grid.
usage: python3 seg.py NAME X0 Y0 COMPS_X COMPS_Y   (X0/Y0 = UE cm of the min corner, must sit on the 500 cm grid of S1)"""
import numpy as np, cv2, json, os, sys
from scipy import ndimage
M=43.0; RES=20.0; Q=5.0; SEA=204760.0; ZS=400.0; ZOFF=600.0
name=sys.argv[1]; X0=float(sys.argv[2]); Y0=float(sys.argv[3]); cx=int(sys.argv[4]); cy=int(sys.argv[5])
NX=cx*255+1; NY=cy*255+1
h=np.load('height_m.npy')
EX0,EY0,EX1,EY1=-652730,-380960,831780,616100
E=np.load('existing_grid.npy'); E=np.where(E>330,np.nan,E)
idx=ndimage.distance_transform_edt(np.isnan(E),return_distances=False,return_indices=True)
Ef=ndimage.median_filter(E[tuple(idx)],size=3).astype(np.float32)
def existing(X,Y):
    return cv2.remap(Ef,((Y-EY0)/20000.0).astype(np.float32),((831780-X)/20000.0).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
Xs=X0+np.arange(NX)*Q*100; Ys=Y0+np.arange(NY)*Q*100
XX,YY=np.meshgrid(Xs,Ys)
mpx=585+(YY+380960)/(M*100); mpy=400-(XX-350000)/(M*100)
hg=cv2.remap(h,((mpx+60)*M/RES).astype(np.float32),((mpy+60)*M/RES).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
inside=(XX>=EX0)&(XX<=EX1)&(YY>=EY0)&(YY<=EY1)
dx=np.maximum(np.maximum(EX0-XX,XX-EX1),0); dy=np.maximum(np.maximum(EY0-YY,YY-EY1),0); dout=np.hypot(dx,dy)/100.0
t=np.clip(dout/1500.0,0,1); t=t*t*(3-2*t)
out=hg.copy()
near=t<1
if near.any():
    Eedge=existing(np.clip(XX,EX0,EX1),np.clip(YY,EY0,EY1)); Ex=existing(XX,YY)
    out=np.where(near, Eedge*(1-t)+hg*t, out)
    out=np.where(inside, np.where((Ex<-5)&(hg>Ex+2), hg, Ex-30.0), out)
v=np.clip(np.round((out-ZOFF)*100.0/ZS*128.0+32768),0,65535).astype(np.uint16)
os.makedirs('tiles',exist_ok=True); cv2.imwrite(f'tiles/{name}.png',v)
gyy,gxx=np.gradient(out,Q,Q); slope=np.hypot(gxx,gyy)
def ss(a,b,x): q=np.clip((x-a)/(b-a),0,1); return q*q*(3-2*q)
rock=np.maximum(ss(0.45,0.85,slope),ss(650,950,out))
dv=np.hypot(mpx-700,mpy-265); dr=np.hypot(mpx-640,mpy-390)
rocktwo=np.maximum(np.clip(1-dv/120,0,1)**0.7,np.clip(1-dr/45,0,1))*(out>3)
dirt=(out<5).astype(np.float32)
RJ=json.load(open('regions.json'))
for fl in RJ.get('flats',[]):
    if 'Fungal' in fl['name']: continue
    dfl=np.hypot(mpx-(fl['x']-60),mpy-(fl['y']-60)); dirt=np.maximum(dirt,np.clip(1-dfl/(fl['r']*0.9),0,1)*0.8)
grass=np.clip(1-rock-rocktwo-dirt,0,1)
desert=np.clip((520-mpx)/40,0,1)*(out>0)   # Azara: sandy desert ground
dirt=dirt+grass*desert; grass=grass*(1-desert)
W=np.stack([dirt,grass,rock,rocktwo])
if inside.any(): W=np.where(inside[None],np.stack([np.ones_like(out),0*out,0*out,0*out]),W)
W=W/np.maximum(W.sum(0),1e-6)
for n,wm in zip(['Dirt','Grass','Rock','rocktwo'],W): cv2.imwrite(f'tiles/{name}_w_{n}.png',np.round(wm*255).astype(np.uint8))
size=np.array([(NX-1)*Q*100,(NY-1)*Q*100])
info=dict(name=name,resolution=[NX,NY],components=[cx,cy],corner_cm=[X0,Y0],center_cm=[X0+size[0]/2,Y0+size[1]/2,SEA+ZOFF*100],
          scale=[Q*100,Q*100,ZS],h_range_m=[float(out.min()),float(out.max())],land_frac=float((out>0).mean()))
json.dump(info,open(f'tiles/{name}.json','w'),indent=1); print(json.dumps(info))
img=np.dstack([np.where(out>0,0.3+0.5*np.clip(out/1500,0,1),0.45),np.where(out>0,0.5-0.2*np.clip(out/1500,0,1),0.3),np.where(out>0,0.25,0.12)])
img=np.ascontiguousarray(np.flipud(np.transpose((img*255).astype(np.uint8),(1,0,2))))
cv2.imwrite(f'tiles/{name}_preview.jpg',cv2.resize(img,(900,max(1,int(900*img.shape[0]/img.shape[1])))))
