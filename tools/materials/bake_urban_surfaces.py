"""Offline shared surface maps and original lettering; no geometry/runtime generation."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageColor

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,a):Image.fromarray(np.uint8(np.clip(a,0,255))).save(p)
def periodic_noise(rng, n, cells):
 grid=rng.random((cells,cells)); axis=np.arange(n)*cells/n
 i=np.floor(axis).astype(int); f=axis-i; f=f*f*(3-2*f); j=(i+1)%cells
 return ((1-f[:,None])*((1-f[None,:])*grid[i[:,None],i[None,:]]+f[None,:]*grid[i[:,None],j[None,:]])
         +f[:,None]*((1-f[None,:])*grid[j[:,None],i[None,:]]+f[None,:]*grid[j[:,None],j[None,:]]))

def asphalt_maps(rng,n,color):
 # Offline aggregate and irregular repairs; no artificial grid of cobbles.
 large=periodic_noise(rng,n,4); medium=periodic_noise(rng,n,17); fine=periodic_noise(rng,n,96)
 grain=rng.normal(0,1,(n,n)); patches=np.clip((large+.18*medium-.49)*7,0,1)
 tone=1+.10*(large-.5)+.11*(medium-.5)+.18*(fine-.5)+.055*grain-.035*patches
 a=color[None,None,:]*tone[:,:,None]
 height=.055*(fine-.5)+.024*grain+.022*(medium-.5)
 dx=(np.roll(height,1,1)-np.roll(height,-1,1))*2.2;dy=(np.roll(height,1,0)-np.roll(height,-1,0))*2.2
 l=np.sqrt(dx*dx+dy*dy+1);normal=np.stack([dx/l*.5+.5,dy/l*.5+.5,1/l*.5+.5],-1)*255
 rough=np.clip(.76+.18*(medium-.5)+.08*(fine-.5)-.07*patches,.54,.92)
 orm=np.stack([np.clip(.96+.10*(fine-.5),0,1),rough,np.zeros_like(rough)],-1)*255
 return a,normal,orm

def bake(spec,out,fontdir,legacy_walls=False):
 spec=Path(spec);out=Path(out);out.mkdir(parents=True,exist_ok=False);d=json.loads(spec.read_text()); n=512
 wall_finish=d.get('wall_finish','legacy')
 if wall_finish not in ('legacy','illustrated-v1'):raise ValueError('unknown wall finish')
 if legacy_walls:wall_finish='legacy'
 rng=np.random.default_rng(d['seed']); y,x=np.mgrid[:n,:n]/n
 maps={}; signs={}
 for key,v in d['tiles'].items():
  typ=v['type'];
  if typ=='asphalt':
   a,normal,orm=asphalt_maps(np.random.default_rng(d['seed']+313),n,np.array(ImageColor.getrgb(v['color']),dtype=float))
   files={}
   for name,data in [('albedo',a),('normal',normal),('orm',orm)]:
    p=out/f'{key}-{name}.png';save(p,data);files[name]={'file':p.name,'sha256':sha(p)}
   maps[key]={'size_m':v['size_m'],'maps':files};
   # Keep downstream legacy tile and lettering random streams unchanged.
   rng.normal(0,1,(n,n));rng.uniform(-.13,.13,(16,16));continue
  cols,rows={'brick':(10,18),'stone':(6,5),'cobble':(16,16),'paving':(4,4)}[typ]
  tx=x*cols+((np.floor(y*rows)%2)*.5 if typ!='paving' else 0);ty=y*rows
  ix=np.floor(tx).astype(int)%cols;iy=np.floor(ty).astype(int)%rows;fx=tx%1;fy=ty%1
  grain=rng.normal(0,1,(n,n)); tone=rng.uniform(-.13,.13,(rows,cols))[iy,ix]
  broad=.045*np.sin(2*np.pi*(x*3+y*2))+.055*np.cos(2*np.pi*(y*5-x*2)); streak=.025*np.sin(2*np.pi*x*19)*(.5+.5*np.cos(2*np.pi*y*2))
  border=np.minimum(np.minimum(fx,1-fx),np.minimum(fy,1-fy)); seam=np.clip((.07-border)/.045,0,1);rim=np.clip((border-.025)/.1,0,1)
  color=np.array(ImageColor.getrgb(v['color']),dtype=float);f=1+tone+broad+streak+grain*.035
  if typ in ('brick','stone'):
   # Periodic offline patina: broad damp deposits and narrow run-off tracks.
   # Independent RNG leaves all other map and sign recipes unchanged.
   prng=np.random.default_rng(d['seed']+sum(ord(c) for c in key)*17)
   cloud=periodic_noise(prng,n,5); detail=periodic_noise(prng,n,22)
   runoff=periodic_noise(prng,n,31).mean(axis=0)[None,:]
   tracks=np.clip((runoff-.49)*9,0,1)*(.35+.65*periodic_noise(prng,n,8))
   damp=np.clip((cloud+.22*detail-.57)*2.5,0,1)
   patina=np.clip(.55*damp+.45*tracks,0,1)
   # Reduce uniformly dark joint outlines and introduce uneven deposits.
   seam=np.clip(seam*(.76+.25*detail),0,1)
   f=1+tone*.65+broad*.65+grain*.024-.24*patina
   a=color[None,None,:]*f[:,:,None]*(1-.24*seam[:,:,None])
   a=a*(1-.12*patina[:,:,None])+np.array([4,6,5])*patina[:,:,None]
   height=.12*rim-.05*seam+grain*.006+tone*.05
   if wall_finish=='illustrated-v1':
    # Broad, softly stepped paint masses, not photographic grain or hard posterization.
    mass=periodic_noise(prng,n,4)*.72+periodic_noise(prng,n,9)*.28
    bands=np.clip((mass-.29)/.42,0,1)*3
    frac=bands%1; soft=np.clip((frac-.25)/.50,0,1)
    stepped=(np.floor(bands)+soft*soft*(3-2*soft))/3
    f=1+.25*(stepped-.5)+.055*tone-.11*patina
    a=color[None,None,:]*f[:,:,None]*(1-.15*seam[:,:,None])
    a+=np.array([-2,1,7])*(1-stepped[:,:,None])
    height=.043*rim-.017*seam+tone*.009
  else:
   a=color[None,None,:]*f[:,:,None]*(1-.40*seam[:,:,None]); a+=np.array([4,3,2])*seam[:,:,None]
   height=.18*rim-.09*seam+grain*.008+tone*.09
  dx=(np.roll(height,1,1)-np.roll(height,-1,1))*2.2;dy=(np.roll(height,1,0)-np.roll(height,-1,0))*2.2
  l=np.sqrt(dx*dx+dy*dy+1);normal=np.stack([dx/l*.5+.5,dy/l*.5+.5,1/l*.5+.5],-1)*255
  rough=np.clip((.76 if key=='road' else .83)+tone*.3+seam*.08+grain*.012,0,1);orm=np.stack([1-.18*seam,rough,np.zeros_like(rough)],-1)*255
  files={}
  for name,data in [('albedo',a),('normal',normal),('orm',orm)]:
   p=out/f'{key}-{name}.png';save(p,data);files[name]={'file':p.name,'sha256':sha(p)}
  maps[key]={'size_m':v['size_m'],'maps':files}
 f1=Path(fontdir)/d['font'];f2=Path(fontdir)/d['subfont']
 for name,v in d['signs'].items():
  blade=v.get('format')=='blade'
  if blade:
   # Preserve physical aspect ratio for upright and square enamel panels.
   ratio=v['width_cm']/v['height_cm']; w,h=(512,round(512/ratio)) if ratio>=1 else (round(512*ratio),512)
  else: w,h=768,192
  im=Image.new('RGB',(w,h),v['background']);dr=ImageDraw.Draw(im);fg=v['foreground'];dr.rectangle((6,6,w-7,h-7),outline=fg,width=3);dr.rectangle((15,15,w-16,h-16),outline=fg,width=1)
  def text(s,y,maxwidth,fontpath,start):
   for size in range(start,12,-2):
    font=ImageFont.truetype(str(fontpath),size)
    if dr.textlength(s,font=font)<maxwidth:break
   dr.text((w/2,y),s,font=font,fill=fg,anchor='mm',stroke_width=0)
  if blade:
   text(v['title'],h*.40,w-52,f1,min(100,round(h*.24)));text(v['subtitle'],h*.69,w-52,f2,min(44,round(h*.12)))
  else: text(v['title'],72,w-100,f1,90);text(v['subtitle'],142,w-110,f2,34)
  a=np.asarray(im).astype(float);a*=1+rng.normal(0,.015,(h,w,1));p=out/f'sign-{name}.png';save(p,a)
  signs[name]={'file':p.name,'sha256':sha(p),'width_cm':v['width_cm'],'height_cm':v['height_cm'],'center_z_cm':v.get('center_z_cm',0),**({'double_sided':True} if blade else {})}
 manifest={'schema':1,'wall_finish':wall_finish,'recipe_sha256':sha(spec),'producer_sha256':sha(__file__),'font_sha256':[sha(f1),sha(f2)],'tiles':maps,'signs':signs}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('spec');p.add_argument('out');p.add_argument('--font-dir',default='/usr/share/fonts/truetype/dejavu');p.add_argument('--legacy-walls',action='store_true');a=p.parse_args();bake(a.spec,a.out,a.font_dir,a.legacy_walls)
