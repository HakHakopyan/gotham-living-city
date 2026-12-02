shader_type spatial;
render_mode cull_back, specular_schlick_ggx;
uniform vec4 pane_color : source_color = vec4(0.06,0.07,0.08,1.0);
uniform vec4 lamp_color : source_color = vec4(1.,.65,.32,1.);
uniform float energy = 0.0;
uniform float daylight = 0.0;
uniform bool shared_lighting = false;
uniform vec4 warm_room_color : source_color = vec4(1.,.65,.32,1.);
uniform vec4 cool_room_color : source_color = vec4(.32,.65,1.,1.);
uniform float warm_room_energy = 0.0;
uniform float cool_room_energy = 0.0;
uniform bool shop_furnishing = false;
uniform float pane_transmission = 1.;
uniform float dark_transmission = .25;
varying vec3 position_world;
varying vec3 up_view;
vec2 box_interval(vec3 p, vec3 ray, vec3 low, vec3 high){
 vec3 inv = 1. / (mix(vec3(-1.),vec3(1.),step(vec3(0.),ray))*max(abs(ray),vec3(.0001)));
 vec3 a=(low-p)*inv; vec3 b=(high-p)*inv;
 vec3 near=min(a,b); vec3 far=max(a,b);
 float entry=max(near.x,max(near.y,near.z));
 float exit=min(far.x,min(far.y,far.z));
 return vec2(entry,exit);
}
float box_hit(vec3 p, vec3 ray, vec3 low, vec3 high){
 vec2 t=box_interval(p,ray,low,high);
 return t.x>0. && t.x<=t.y ? t.x : 1e5;
}
// Exact first hit on a row of four equally tall, evenly spaced stock boxes.
// A single interval + at most one adjacent column, no four-box loop.
vec2 stock_hit(vec3 p,vec3 ray,vec3 low,vec3 high,float pitch,float width){
 vec2 span=box_interval(p,ray,low,high);
 if(span.x<=0. || span.y<span.x) return vec2(1e5,0.);
 float x=clamp(p.x+ray.x*span.x-low.x,0.,4.*pitch-.00001);
 float col=floor(x/pitch);
 float offset=x-col*pitch;
 float t=span.x;
 if(offset>width){
  if(abs(ray.x)<.0001) return vec2(1e5,0.);
  if(ray.x>0.){ t+=(pitch-offset)/ray.x; col+=1.; }
  else {t+=(width-offset)/ray.x;}
 }
 if(t>span.y || col>=4.) return vec2(1e5,0.);
 return vec2(t,col);
}
varying vec3 right_view;
varying vec3 n_view;
void vertex(){
 position_world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
 up_view=normalize((MODELVIEW_MATRIX*vec4(0.,1.,0.,0.)).xyz);
 n_view=normalize((MODELVIEW_MATRIX*vec4(NORMAL,0.)).xyz);
 right_view=normalize(cross(up_view,n_view));
}
void fragment(){
 vec2 size=max(COLOR.rg*5.,vec2(.1));
 vec2 uv=UV2;
 vec3 p=vec3(clamp(uv,vec2(.001),vec2(.999))*size,0.);
 vec3 ray=vec3(-dot(VIEW,right_view),-dot(VIEW,up_view),max(dot(VIEW,n_view),.015));
 vec3 lo=vec3(0.); vec3 hi=vec3(size,1.35+COLOR.b*.45);
 vec3 denom=mix(vec3(-1.),vec3(1.),step(vec3(0.),ray))*max(abs(ray),vec3(.0001));
 vec3 t=max((lo-p)/denom,(hi-p)/denom);
 float dist=min(t.x,min(t.y,t.z)); vec3 hit=p+ray*dist;
 float back=step(t.z,min(t.x,t.y));
 float side=step(t.x,t.y)*(1.-back);
 float y=clamp(hit.y/size.y,0.,1.);
 float lit=(.12+.78*smoothstep(.04,.93,y))*(back*.92+side*.49+(1.-back-side)*.31);
 float furniture=(1.-smoothstep(.20,.25,y))*back*(.45+.25*COLOR.b);
 lit*=1.-furniture;
 float facing=clamp(dot(VIEW,n_view),0.,1.);
 float fresnel=.04+.96*pow(1.-facing,5.);
 vec3 reflected=(INV_VIEW_MATRIX*vec4(reflect(-VIEW,n_view),0.)).xyz;
 float sky=smoothstep(-.25,.65,reflected.y);
 // World vertical analytic sky radiance, not scene or skyline reflections.
 vec3 horizon=mix(vec3(.07,.10,.16),vec3(1.5,1.75,2.1),daylight);
 vec3 zenith=mix(vec3(.012,.02,.045),vec3(.42,.64,1.0),daylight);
 vec3 sky_col=mix(horizon,zenith,smoothstep(0.,.85,reflected.y));
 vec3 ground_col=mix(vec3(.008,.010,.014),vec3(.13,.12,.105),daylight);
 vec3 reflection=mix(ground_col,sky_col,sky);
 vec3 indirect=vec3(.055,.053,.048)*daylight*lit;
 ALBEDO=pane_color.rgb*(.25+.50*lit); ROUGHNESS=.25; METALLIC=0.; SPECULAR=.5;
 vec3 room_radiance=lamp_color.rgb*energy;
 if (shared_lighting){
  room_radiance=warm_room_color.rgb*warm_room_energy*UV.x+cool_room_color.rgb*cool_room_energy*UV.y;
 }
 vec3 room=room_radiance*lit+indirect;
 // Only broad, low, full-height display apertures; never a building ID or door.
 float bottom=position_world.y-uv.y*size.y;
 if(shop_furnishing && shared_lighting && dark_transmission>.0001 && bottom<.65 && size.x>3.5 && size.y>3.0){
  vec3 limit=vec3(size,3.8);
  vec3 times=max((vec3(0.)-p)/denom,(limit-p)/denom);
  float nearest=min(times.x,min(times.y,times.z));
  vec3 surface=vec3(.42,.34,.25);
  if(times.y<min(times.x,times.z)) surface=ray.y>0.?vec3(.56,.51,.42):vec3(.19,.13,.09);
  if(times.x<min(times.y,times.z)) surface=vec3(.30,.24,.18);
  float x0=.23; float x1=min(size.x*.53,2.1);
  float t=box_hit(p,ray,vec3(x0,.10,2.88),vec3(x1,2.62,3.02));
  if(t<nearest){nearest=t;surface=vec3(.22,.13,.075);}
  for(int i=0;i<4;i++){
   float h=.36+float(i)*.56;
   t=box_hit(p,ray,vec3(x0,h,2.48),vec3(x1,h+.075,2.90));
   if(t<nearest){nearest=t;surface=vec3(.33,.20,.10);}
   float pitch=(x1-x0-.18)/4.;
   float height=.20+.05*float(i%3);
   vec2 stock=stock_hit(p,ray,vec3(x0+.09,h+.075,2.58),vec3(x0+.09+4.*pitch,h+.075+height,2.82),pitch,pitch*.64);
   if(stock.x<nearest){nearest=stock.x;surface=mix(vec3(.30,.18,.10),vec3(.63,.48,.27),float((i+int(stock.y))%3)/2.);}

  }
  t=box_hit(p,ray,vec3(size.x*.59,.05,1.20),vec3(size.x-.30,.88,1.85));
  if(t<nearest){nearest=t;surface=vec3(.21,.105,.055);}
  t=box_hit(p,ray,vec3(size.x*.59-.04,.88,1.16),vec3(size.x-.26,.95,1.89));
  if(t<nearest){nearest=t;surface=vec3(.48,.35,.21);}
  vec3 hit_room=p+ray*nearest;
  vec3 delta=vec3(size.x*.53,size.y-.22,1.95)-hit_room;
  float falloff=1./(1.+.38*dot(delta,delta));
  // Redistribute the existing aperture-integrated light uniformly inside shops.
  // The pane-specific attenuation is a lab convention, not actual glass tint.
  // With W = lit/(lit + dark*d), ratio (lit + dark*d)/(lit+dark) = d/(1-(1-d)*W).
  vec2 weights=UV/max(pane_transmission,.0001);
  float ratio=dark_transmission/max(1.-(1.-dark_transmission)*(weights.x+weights.y),.0001);
  vec3 shop_light=ratio*(warm_room_color.rgb*warm_room_energy*weights.x+cool_room_color.rgb*cool_room_energy*weights.y);
  room=(shop_light*3.4*falloff+vec3(.52,.55,.58)*daylight)*surface;
 }
 EMISSION=room*(1.-fresnel)+reflection*fresnel;
}
