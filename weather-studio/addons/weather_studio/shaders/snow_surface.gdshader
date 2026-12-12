shader_type spatial;
uniform vec4 base_color : source_color = vec4(0.15,0.18,0.22,1.0);
uniform float snow_amount : hint_range(0.0,1.0) = 0.0;
uniform float wet_amount : hint_range(0.0,1.0) = 0.0;
varying vec3 local_position;
varying vec3 world_normal;
float hash3(vec3 p) {
    return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);
}
float noise3(vec3 p) {
    vec3 i=floor(p); vec3 f=fract(p); f=f*f*(3.0-2.0*f);
    return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+vec3(1,1,1)),f.x),f.y),f.z);
}
void vertex() {
    local_position=VERTEX;
    world_normal=normalize(MODEL_NORMAL_MATRIX*NORMAL);
}
void fragment() {
    float up=smoothstep(0.25,0.85,normalize(world_normal).y);
    float n=noise3(local_position*2.7)*0.65+noise3(local_position*13.0)*0.35;
    float cover=up*smoothstep(n-0.12,n+0.12,snow_amount*1.25-0.12);
    float grain=noise3(local_position*48.0);
    vec3 dry=base_color.rgb*(0.88+0.24*n);
    vec3 wet=mix(dry,dry*0.78,wet_amount);
    vec3 snow=mix(vec3(0.62,0.71,0.81),vec3(0.91,0.94,0.97),grain);
    ALBEDO=mix(wet,snow,cover);
    ROUGHNESS=mix(mix(0.85,0.26,wet_amount),0.93,cover);
    SPECULAR=mix(0.35,0.48,wet_amount*(1.0-cover));
}
