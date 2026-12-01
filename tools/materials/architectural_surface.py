"""S01 authored periodic masonry PBR candidate; no baked lighting."""
import math
from PIL import Image, ImageFilter

PROFILES = {
    "fired_brick_v1": dict(columns=8, courses=12, joint_m=.009, relief_m=.0025,
                          face=(112, 78, 64), mortar=(105, 99, 89), roughness=.78),
    "cut_ashlar_v1": dict(columns=4, courses=4, joint_m=.006, relief_m=.0015,
                        face=(158, 151, 139), mortar=(111, 108, 99), roughness=.68),
}
PROFILES["fired_brick_v2"] = dict(PROFILES["fired_brick_v1"], wear_seed=23,
                                  weathering_strength=14, edge_wear_m=.0008,
                                  face_wear_m=.00016)
PROFILES["cut_ashlar_v2"] = dict(PROFILES["cut_ashlar_v1"], wear_seed=41,
                                weathering_strength=12, edge_wear_m=.0005,
                                face_wear_m=.00012)
BINDINGS = {"brick": "fired_brick_v2", "stone": "cut_ashlar_v2"}
TILE_M = (2.0, 1.0)

def clamp(value, lo=0, hi=1):
    return min(hi, max(lo, value))

def byte(value):
    return round(clamp(value, 0, 255))

def periodic_noise(u, v, nx, ny, seed):
    """Deterministic smooth value noise with a wrapping lattice, in normalized UV."""
    def sample(i, j):
        n = ((i % nx)*73856093 ^ (j % ny)*19349663 ^ seed*83492791) & 0xffffffff
        n = ((n ^ (n >> 16))*0x45d9f3b) & 0xffffffff
        n = ((n ^ (n >> 16))*0x45d9f3b) & 0xffffffff
        return ((n ^ (n >> 16))/0xffffffff)*2-1
    x, y = u*nx, v*ny
    i, j = math.floor(x), math.floor(y)
    a, b = x-i, y-j
    a, b = a*a*(3-2*a), b*b*(3-2*b)
    return ((1-a)*sample(i,j)+a*sample(i+1,j))*(1-b) + ((1-a)*sample(i,j+1)+a*sample(i+1,j+1))*b

def tile(source, profile):
    """Locked source contributes fine residual only; authored joints control relief."""
    p = PROFILES[profile]
    w, h = source.size
    nx, ny = p["columns"], p["courses"]
    if ny % 2 or w < nx * 8 or h < ny * 8:
        raise ValueError("insufficient sampling for running bond")
    dx, dy = TILE_M[0]/w, TILE_M[1]/h
    cell_w, cell_h = TILE_M[0]/nx, TILE_M[1]/ny
    gray = source.convert("L")
    raw = gray.tobytes()
    smooth = gray.filter(ImageFilter.GaussianBlur(radius=2)).tobytes()
    height, colors, rough = [], [], []
    wear = p.get("weathering_strength", 0)
    for y in range(h):
        v = (y+.5)*dy/cell_h
        row = int(v)
        fy = v-row
        for x in range(w):
            u = (x+.5)*dx/cell_w + .5*(row%2)
            col, fx = int(u)%nx, u%1
            dist = min(fx*cell_w,(1-fx)*cell_w,fy*cell_h,(1-fy)*cell_h)
            patch = grain = deposit = 0
            if wear:
                # Small-scale, periodic material variation, never directional lighting.
                a, b = (x+.5)/w, (y+.5)/h
                seed = p["wear_seed"]
                patch = periodic_noise(a,b,13,7,seed)
                grain = periodic_noise(a,b,61,31,seed+1)
                dist += grain*p["edge_wear_m"]
                near_joint = 1-clamp((dist-p["joint_m"]/2)/.012)
                deposit = near_joint*clamp(.45+.55*patch+.2*grain)
            t = clamp((dist-p["joint_m"]/2)/.003)
            t = t*t*(3-2*t)
            k = y*w+x
            fade = clamp(min(x,w-1-x,y,h-1-y)/8)
            micro = clamp((raw[k]-smooth[k])/32,-1,1)*fade
            tone = (((col*73+row*151+col*row*37)%29)-14)*.65
            face = p["face"]
            mortar = p["mortar"]
            stain = wear*(.55*patch+.35*grain-.65*deposit)
            colors.append(tuple(byte(a*(1-t)+(b+tone)*t+micro*9+stain) for a,b in zip(mortar,face)))
            rough.append(byte(255*(.91*(1-t)+p["roughness"]*t)+micro*6+wear*(.35*grain+.5*deposit)))
            height.append(p["relief_m"]*t+micro*.00008+(grain*t)*p.get("face_wear_m",0))
    normals = []
    for y in range(h):
        for x in range(w):
            sx = (height[y*w+(x+1)%w]-height[y*w+(x-1)%w])/(2*dx)
            sy = (height[((y+1)%h)*w+x]-height[((y-1)%h)*w+x])/(2*dy)
            length = math.sqrt(1+sx*sx+sy*sy)
            normals.append(tuple(byte(127.5*(1+n/length)) for n in (-sx,sy,1)))
    result = {}
    for role, mode, pixels in (("albedo","RGB",colors),("normal_gl","RGB",normals),("roughness","L",rough)):
        im = Image.new(mode, (w,h))
        im.putdata(pixels)
        result[role] = im
    return result
