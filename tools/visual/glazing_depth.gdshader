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
varying vec3 up_view;
varying vec3 right_view;
varying vec3 n_view;
void vertex(){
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
 EMISSION=(room_radiance*lit+indirect)*(1.-fresnel)+reflection*fresnel;
}
