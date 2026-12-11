"""Cut the generated world heightmap into per-segment UE landscape heightmaps (16-bit PNG).
Run after gen.py with the same M_PER_PX.  Writes tiles/<name>.png + tiles/manifest.json
UE encoding: height_cm = (v - 32768) / 128 * ZSCALE ; actor Z = SEA_Z_CM + Z_OFFSET_CM.
"""
import numpy as np, cv2, json, os
M_PER_PX = float(os.environ.get('M_PER_PX', 32.0))
RES      = float(os.environ.get('RES', 20.0))        # resolution gen.py used (m / sample)
QUAD_M   = float(os.environ.get('QUAD_M', 5.0))      # landscape quad size (current world uses 5 m)
SEA_Z_CM = 204760.0                                   # sea level in the current level
ZSCALE   = 400.0                                      # landscape Z scale -> +/-1024 m range
Z_OFF_M  = 700.0                                      # landscape actor sits 700 m above sea
# anchor: map pixel of a known point <-> its UE world position (cm). Defaults are placeholders until measured.
A = json.load(open('anchor.json')) if os.path.exists('anchor.json') else {"map_px":[660,635],"ue_cm":[-562891,-367892],"rot_deg":0}
h = np.load('height_m.npy'); H,W = h.shape
segs = json.load(open('segments.json'))
os.makedirs('tiles', exist_ok=True)
man = {"m_per_px":M_PER_PX,"quad_m":QUAD_M,"zscale":ZSCALE,"anchor":A,"tiles":[]}
def comp_size(n_quads):     # snap to 255-quad components (1 section of 255 quads per component)
    c = max(1, int(np.ceil(n_quads/255.0))); return c, c*255+1
for sg in segs:
    x0,y0,x1,y1 = sg['rect_px']             # padded map px (gen.py works in padded space)
    wq = (x1-x0)*M_PER_PX/QUAD_M; hq = (y1-y0)*M_PER_PX/QUAD_M
    cx, nx = comp_size(wq); cy, ny = comp_size(hq)
    # sample the world height grid (RES m) at QUAD_M spacing, origin at rect top-left
    xs = (x0*M_PER_PX + np.arange(nx)*QUAD_M)/RES; ys = (y0*M_PER_PX + np.arange(ny)*QUAD_M)/RES
    mx, my = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
    t = cv2.remap(h, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    v = np.clip(np.round((t - Z_OFF_M)*100.0/ZSCALE*128.0 + 32768), 0, 65535).astype(np.uint16)
    cv2.imwrite(f"tiles/{sg['name']}.png", v)
    # world placement of the tile's top-left corner (map +x -> UE +Y east, map +y -> UE -X south) relative to anchor
    ax, ay = A['map_px'][0]+60, A['map_px'][1]+60
    ue_x = A['ue_cm'][0] - (y0-ay)*M_PER_PX*100.0
    ue_y = A['ue_cm'][1] + (x0-ax)*M_PER_PX*100.0
    man['tiles'].append({"name":sg['name'],"desc":sg.get('desc',''),"size":[nx,ny],"components":[cx,cy],
        "ue_top_left_cm":[ue_x,ue_y],"actor_z_cm":SEA_Z_CM+Z_OFF_M*100,"scale":[QUAD_M*100,QUAD_M*100,ZSCALE],
        "land_frac":float((t>0).mean()),"max_m":float(t.max())})
    print(sg['name'], nx, ny, f"{nx*QUAD_M/1000:.1f}x{ny*QUAD_M/1000:.1f} km", 'land', round(float((t>0).mean()),2), os.path.getsize(f"tiles/{sg['name']}.png")//1024,'KB')
json.dump(man, open('tiles/manifest.json','w'), indent=1)
