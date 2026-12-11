"""World of the Realms heightmap generator (blockout).
Map pixels (1955x830 'World Map of the Realms') -> world heights in metres relative to sea level.
"""
import numpy as np, cv2, json, sys, os
rng = np.random.default_rng(1337)
M_PER_PX = float(os.environ.get('M_PER_PX', 32.0))   # metres per map pixel (fit to the existing cape)
RES = float(os.environ.get('RES', 20.0))              # metres per output sample
mask_px = cv2.imread('land_mask_padded.png', 0)
OFF = 60  # padding offset in map px
R = json.load(open('regions.json'))
for f in R.get('fills',[]):
    cv2.fillPoly(mask_px, [np.array(f['pts'],np.int32)], 255)
PH, PW = mask_px.shape
W = int(PW*M_PER_PX/RES); H = int(PH*M_PER_PX/RES)
s = M_PER_PX/RES  # samples per map px
print('grid', W, H, 'world km', PW*M_PER_PX/1000, PH*M_PER_PX/1000)

def up(a): return cv2.resize(a, (W,H), interpolation=cv2.INTER_LINEAR)
def fbm(cell_m, octaves=5, gain=0.5, ridged=False):
    out = np.zeros((H,W), np.float32); amp=1.0; tot=0; c=cell_m
    for o in range(octaves):
        gw, gh = max(2,int(W*RES/c)+2), max(2,int(H*RES/c)+2)
        g = rng.standard_normal((gh,gw)).astype(np.float32)
        n = cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC)
        if ridged: n = 1.0-np.abs(n)
        out += amp*n; tot+=amp; amp*=gain; c/=2.0
    return out/tot

# --- signed distance to coast in metres (smooth the mask edge with low-freq noise so coasts are not pixel-traced)
m = up(mask_px.astype(np.float32)/255.0)
m = cv2.GaussianBlur(m, (0,0), max(1.0, 1.2*s))
m += fbm(1200, 4)*0.18
land = (m>0.5).astype(np.uint8)
din  = cv2.distanceTransform(land, cv2.DIST_L2, 5)*RES
dout = cv2.distanceTransform(1-land, cv2.DIST_L2, 5)*RES
sd = din - dout                     # +inland, -offshore (metres)

def blob(px, py, r_px, falloff=2.0):
    """smooth 0..1 region weight centred on a map pixel"""
    yy, xx = np.mgrid[0:H,0:W].astype(np.float32)
    d = np.hypot(xx/s - px, yy/s - py)/r_px
    return np.clip(1.0 - d, 0, 1)**falloff

# --- base terrain
hills = fbm(2500, 6)                     # -1..1 ish
ridge = fbm(6000, 6, 0.55, ridged=True)  # 0..1 ish ridges
coast = 1.0 - np.exp(-np.clip(sd,0,None)/900.0)
h = 3.0 + 55.0*coast + 45.0*hills*coast

# --- regions (map px centres, radius px, mountain height m)
R = json.load(open('regions.json'))
for r in R['mountains']:
    w = blob(r['x'], r['y'], r['r'], r.get('fall',1.5))
    h += w*coast*(r['h']*(0.35+0.65*ridge) + r.get('base',0))
for r in R['flats']:          # swamps / lowlands: pull toward a target height
    w = blob(r['x'], r['y'], r['r'], 1.0)
    h = h*(1-w) + w*(r['h'] + 4*hills)
for r in R['peaks']:          # volcanoes / singular peaks (cone + crater)
    yy, xx = np.mgrid[0:H,0:W].astype(np.float32)
    d = np.hypot(xx/s - r['x'], yy/s - r['y'])*M_PER_PX
    cone = np.clip(1 - d/(r['r']*M_PER_PX), 0, 1)**1.6 * r['h']
    crater = np.clip(1 - d/(r['r']*M_PER_PX*0.08),0,1)*r['h']*0.12
    h = np.maximum(h, np.where(land>0, cone - crater + 3, h))

for r in R.get('rings',[]):    # crater rims
    yy, xx = np.mgrid[0:H,0:W].astype(np.float32)
    d = np.abs(np.hypot(xx/s - r['x'], yy/s - r['y']) - r['r'])/r['w']
    rim = np.clip(1-d,0,1)**1.5 * r['h'] * (0.7+0.3*ridge)
    h = np.where(land>0, np.maximum(h, h*0.4 + rim), h)
for r in R.get('terraces',[]): # Azara mesas
    w = blob(r['x'], r['y'], r['r'], 1.0)
    step = r['step']; t = np.floor(h/step)*step + np.clip((h % step)/step*4-3,0,1)*step
    h = h*(1-w) + t*w


# --- carves (fjords / rifts): polyline channels forced below sea level, steep cliff walls
for c in R.get('carves',[]):
    cm = np.zeros((H,W),np.uint8)
    pts = (np.array(c['pts'],np.float32)*s).astype(np.int32)
    cv2.polylines(cm,[pts],False,255,thickness=max(2,int(c['w']*s)))
    dc = cv2.distanceTransform(255-cm, cv2.DIST_L2,5)*RES
    wall = np.clip(dc/ (c['w']*M_PER_PX*0.6),0,1)
    h = np.where(dc<=0, c['depth'], h*(wall**0.5) + c['depth']*(1-wall**0.5))
    land[dc<=0]=0
    sd = np.where(dc<=0, -50.0, sd)

# --- ocean floor
depth = 25.0 + 260.0*(1-np.exp(-np.clip(-sd,0,None)/4000.0)) + 20*hills
h = np.where(sd>0, h, -depth*np.clip(-sd/150.0,0,1) + 1.5*np.clip(1+sd/150.0,0,1))
np.save('height_m.npy', h.astype(np.float32))
print('h range', float(h.min()), float(h.max()), 'land frac', float((h>0).mean()))
# preview: hillshade + colour
gy, gx = np.gradient(h, RES)
shade = np.clip(0.55 + (-gx*0.7 - gy*0.7)/ (np.hypot(gx,gy)+1)*0.6, 0, 1)
col = np.zeros((H,W,3), np.float32)
lo = h<=0
col[lo] = np.array([0.45,0.30,0.12]) + (np.clip(h[lo]/-300,0,1)[:,None])*np.array([-0.25,-0.18,-0.05])
hl = np.clip(h/1500,0,1)
col[~lo] = (np.array([0.25,0.55,0.30])*(1-hl[~lo,None]) + np.array([0.85,0.85,0.85])*hl[~lo,None])
col[~lo] *= shade[~lo,None]
cv2.imwrite('preview.jpg', cv2.resize((col*255).astype(np.uint8), (min(W,1955), int(H*min(W,1955)/W))))
