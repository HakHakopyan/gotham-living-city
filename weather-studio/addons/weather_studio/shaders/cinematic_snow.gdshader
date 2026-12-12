shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix;
uniform float clock_seconds = 0.0;
uniform vec2 wind_offset_m = vec2(0.0);
uniform vec3 volume_origin = vec3(0.0);
uniform vec3 phase_origin = vec3(0.0);
uniform vec3 lamp_position = vec3(1.7,4.0,-2.0);
uniform vec3 lamp_color : source_color = vec3(1.0,0.74,0.42);
uniform float layer_index = 1.0;
uniform bool rain_mode = false;
uniform int shelter_count = 0;
// Keep the capacity in sync with WeatherState.MAX_SHELTERS.
uniform vec3 shelter_mins[16];
uniform vec3 shelter_maxs[16];
varying float flake_seed;
varying float light_factor;
varying float selected;
void vertex() {
    vec4 r = INSTANCE_CUSTOM;
    float t = clock_seconds;
    vec3 origin = MODEL_MATRIX[3].xyz - volume_origin + phase_origin;
    float speed = rain_mode ? mix(5.5,9.0,r.y) : mix(0.42,1.15,r.y);
    vec3 p = origin + vec3(wind_offset_m.x + 0.42*sin(t*1.1+r.x*31.4), -speed*t, wind_offset_m.y+0.28*cos(t*0.9+r.z*31.4));
    p.x = volume_origin.x + mod(p.x-volume_origin.x+8.0,16.0)-8.0;
    p.y = volume_origin.y + mod(p.y-volume_origin.y,9.0);
    float zmin = mix(-3.0,-24.0,layer_index*0.5);
    float span = mix(9.0,19.0,layer_index*0.5);
    p.z = volume_origin.z + zmin + mod(p.z-volume_origin.z-zmin,span);
    vec3 center = (VIEW_MATRIX*vec4(p,1.0)).xyz;
    float size = mix(0.045,0.12,r.z);
    if (layer_index < 0.5) { size *= 2.4; }
    if (layer_index > 1.5) { size *= 0.8; }
    float angle = r.x*6.283 + t*mix(-0.7,0.7,r.y);
    vec2 q = VERTEX.xy*size;
    q = mat2(vec2(cos(angle),sin(angle)),vec2(-sin(angle),cos(angle)))*q;
    if (rain_mode) { q = VERTEX.xy * vec2(0.016, mix(0.16,0.38,r.z)); q.x += q.y*0.10; }
    MODELVIEW_MATRIX = mat4(1.0);
    VERTEX = center + vec3(q,0.0);
    flake_seed = r.x;
    light_factor = 1.0/(1.0+0.19*dot(p-lamp_position,p-lamp_position));
    vec3 local_p = p-volume_origin;
    float edge_fade = smoothstep(0.0,0.65,8.0-abs(local_p.x)) * smoothstep(0.0,0.65,min(local_p.y,9.0-local_p.y));
    edge_fade *= smoothstep(0.0,0.65,min(local_p.z-zmin,zmin+span-local_p.z));
    selected = edge_fade * smoothstep(0.3,1.0,-center.z);
}
void fragment() {
    if (shelter_count > 0) {
        vec3 world = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
        for (int i = 0; i < shelter_count; i++) {
            if (all(greaterThanEqual(world, shelter_mins[i])) && all(lessThanEqual(world, shelter_maxs[i]))) {
                discard;
            }
        }
    }
    vec2 p = (UV-0.5)*2.0;
    float a = atan(p.y,p.x);
    float radius = length(p);
    float edge = 0.64+0.12*sin(a*5.0+flake_seed*19.0)+0.08*cos(a*3.0-flake_seed*12.0);
    float softness = layer_index < 0.5 ? 0.48 : 0.20;
    float mask = 1.0-smoothstep(edge-softness,edge+0.12,radius);
    float core = 1.0-smoothstep(0.0,0.85,radius);
    ALBEDO = mix(vec3(0.36,0.49,0.67),lamp_color,light_factor*0.85);
    ALPHA = mask*(0.40+0.60*core)*selected*(0.22+0.68*light_factor)*(layer_index>1.5?0.60:1.0);
    if (rain_mode) {
        ALBEDO = mix(vec3(0.43,0.59,0.68),lamp_color,light_factor*0.6);
        ALPHA = (1.0-smoothstep(0.1,1.0,abs(p.x)))*(1.0-smoothstep(0.35,1.0,abs(p.y)))*selected*(0.22+0.35*light_factor);
    }
}
