shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// SN01B diagnostic: meter-scale painterly variation, not a screen filter.
uniform vec4 base_tint : source_color = vec4(0.5, 0.4, 0.4, 1.0);
uniform vec4 shadow_tint : source_color = vec4(0.42, 0.56, 0.82, 1.0);
uniform vec4 edge_tint : source_color = vec4(0.91, 0.78, 0.64, 1.0);
uniform vec4 glass_sky : source_color = vec4(0.29, 0.42, 0.63, 1.0);
uniform int surface_kind = 0; // 0 stone, 1 masonry, 2 metal, 3 glass, 4 road, 5 ground
uniform float roughness_value : hint_range(0.0, 1.0) = 0.8;
uniform float metal_value : hint_range(0.0, 1.0) = 0.0;
uniform float emission_value : hint_range(0.0, 3.0) = 0.0;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
uniform float stylize_light : hint_range(0.0, 1.0) = 1.0;
uniform bool use_baked_maps = false;
uniform sampler2D baked_albedo : source_color, filter_linear;
uniform sampler2D baked_normal : hint_normal, filter_linear;
uniform sampler2D baked_orm : filter_linear;
varying vec3 world_p;
varying vec3 world_n;

float hash21(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float value_noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f*f*(3.0-2.0*f);
    return mix(mix(hash21(i), hash21(i+vec2(1.0,0.0)),u.x),
        mix(hash21(i+vec2(0.0,1.0)),hash21(i+vec2(1.0,1.0)),u.x),u.y);
}
void vertex() {
    world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}
void fragment() {
    if (use_baked_maps) {
        ALBEDO = texture(baked_albedo, UV).rgb;
        NORMAL_MAP = texture(baked_normal, UV).rgb;
        NORMAL_MAP_DEPTH = 0.7;
        vec3 orm = texture(baked_orm, UV).rgb;
        ROUGHNESS = orm.g;
        METALLIC = orm.b;
        SPECULAR = 0.45;
        EMISSION = vec3(0.0);
    } else {
    vec3 n = normalize(world_n);
    vec2 uv = abs(n.y) > 0.7 ? world_p.xz :
        vec2(abs(n.z)>abs(n.x) ? world_p.x : world_p.z, world_p.y);
    float broad = value_noise(uv*0.49);
    float grain = value_noise(uv*3.1);
    vec3 pigment = base_tint.rgb;
    float rough = roughness_value;
    float emiss = emission_value;
    if (surface_kind == 0 || surface_kind == 1) {
        vec2 size = surface_kind == 0 ? vec2(1.10,0.52) : vec2(0.75,0.34);
        vec2 tile = uv/size;
        tile.x += mod(floor(tile.y), 2.0)*0.5;
        vec2 id = floor(tile);
        vec2 f = fract(tile);
        float border = min(min(f.x,1.0-f.x),min(f.y,1.0-f.y));
        float seam = 1.0-smoothstep(0.012,0.035,border);
        float rim = (1.0-smoothstep(0.026,0.064,abs(f.y-0.058)))*(1.0-seam);
        float tone = mix(0.86,1.13,hash21(id)) * mix(0.86,1.10,broad);
        pigment *= tone * mix(0.96,1.04,grain);
        pigment = mix(pigment,pigment*0.58,seam*0.48);
        pigment = mix(pigment,edge_tint.rgb,0.085*rim);
    } else if (surface_kind == 2) {
        pigment = mix(pigment*0.75,pigment*1.22,grain);
    } else if (surface_kind == 3) {
        // Abstract interior/reﬂection masses, not real transparent interiors.
        float floor_y = world_p.y < 4.8 ? world_p.y/4.8 :
            fract((world_p.y-4.8)/3.3);
        float vertical = smoothstep(0.0,0.90,floor_y);
        float glint = smoothstep(0.67,0.79,fract(uv.x*0.42+uv.y*0.19));
        pigment *= mix(0.42,1.05,vertical);
        pigment = mix(pigment,glass_sky.rgb,glint*0.21);
        emiss *= mix(0.20,1.0,vertical) * mix(0.66,1.0,broad);
    } else if (surface_kind == 4) {
        float patch = smoothstep(0.33,0.72,value_noise(uv*0.82));
        float film = wetness*patch;
        pigment *= mix(0.89,1.12,broad)*mix(1.0,0.62,film);
        rough = mix(rough,0.17,film);
    } else {
        pigment *= mix(0.82,1.12,broad);
        float joint = min(fract(uv.x*0.5),fract(uv.y*0.5));
        pigment *= mix(0.75,1.0,smoothstep(0.0,0.018,joint));
    }
    ALBEDO = max(pigment,vec3(0.0));
    ROUGHNESS = clamp(rough,0.06,1.0);
    METALLIC = metal_value;
    SPECULAR = 0.45;
    EMISSION = base_tint.rgb*emiss;
    }
}
void light() {
    float ndl = max(dot(NORMAL,LIGHT),0.0);
    float bands = 0.44*smoothstep(0.06,0.32,ndl)
        + 0.36*smoothstep(0.38,0.65,ndl)
        + 0.20*smoothstep(0.70,0.93,ndl);
    vec3 colored = mix(shadow_tint.rgb,vec3(1.0),smoothstep(0.0,0.7,ndl));
    vec3 tone = mix(vec3(ndl),bands*colored,stylize_light);
    DIFFUSE_LIGHT += tone*ATTENUATION*LIGHT_COLOR/PI;
    vec3 half_vec = normalize(LIGHT+VIEW);
    float ndh = max(dot(NORMAL,half_vec),0.0);
    float exponent = mix(9.0,96.0,1.0-ROUGHNESS);
    float spec = pow(ndh,exponent)*ndl;
    float rim = pow(1.0-max(dot(NORMAL,VIEW),0.0),3.0)*ndl;
    SPECULAR_LIGHT += (spec*mix(0.18,0.58,METALLIC)+rim*0.075*stylize_light)
        * ATTENUATION*LIGHT_COLOR;
}
