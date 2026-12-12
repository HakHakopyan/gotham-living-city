shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// SN01B diagnostic: meter-scale painterly variation, not a screen filter.
uniform vec4 base_tint : source_color = vec4(0.5, 0.4, 0.4, 1.0);
uniform vec4 shadow_tint : source_color = vec4(0.68, 0.75, 0.86, 1.0);
uniform vec4 edge_tint : source_color = vec4(0.91, 0.78, 0.64, 1.0);
uniform vec4 glass_sky : source_color = vec4(0.29, 0.42, 0.63, 1.0);
uniform int surface_kind = 0; // 0 stone, 1 masonry, 2 metal, 3 glass, 4 road, 5 ground, 6 water
uniform float roughness_value : hint_range(0.0, 1.0) = 0.8;
uniform float metal_value : hint_range(0.0, 1.0) = 0.0;
uniform float emission_value : hint_range(0.0, 3.0) = 0.0;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
uniform float stylize_light : hint_range(0.0, 1.0) = 1.0;
uniform bool use_baked_maps = false;
uniform bool baked_emission_from_albedo = false;
uniform bool vary_window_glow = false;
uniform vec4 baked_emission_tint : source_color = vec4(0.0,0.0,0.0,1.0);
uniform sampler2D baked_albedo : source_color, filter_linear;
uniform sampler2D baked_normal : hint_normal, filter_linear;
uniform sampler2D baked_orm : filter_linear;
uniform bool use_surface_pack = false;
uniform bool noir_art_review = false;
// Diagnostic material-local treatment; existing runtime default stays unchanged.
uniform bool illustrated_tones = false;
uniform bool illustrated_wet = false;
uniform bool illustrated_opaque = true;
// Optional explicit presentation candidate; defaults preserve the baseline.
uniform bool presentation_material = false;
uniform bool presentation_lighting = false;
uniform bool presentation_wet = false;
uniform vec4 pigment_warm : source_color = vec4(0.5, 0.5, 0.5, 1.0);
uniform vec4 pigment_cool : source_color = vec4(0.5, 0.5, 0.5, 1.0);
uniform vec4 presentation_shadow : source_color = vec4(1.0);
uniform vec4 presentation_half_tone : source_color = vec4(1.0);
uniform float pigment_mix = 0.0;
uniform float pigment_mass_strength = 0.0;
uniform float pigment_mass_size_m = 1.0;
uniform float presentation_normal_scale = 1.0;
uniform float presentation_specular_scale = 1.0;
uniform float wet_patch_size_m = 1.0;
uniform float wet_peak = 1.0;
uniform float wet_gap = 0.0;
uniform float wet_specular_scale = 1.0;
uniform float wet_roughness = 0.5;
uniform sampler2D tile_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tile_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D tile_orm : filter_linear_mipmap, repeat_enable;
uniform vec2 tile_size_m = vec2(2.4,2.4);
uniform bool use_light_field = false;
uniform sampler2D light_north : filter_linear, repeat_disable;
uniform sampler2D light_south : filter_linear, repeat_disable;
uniform sampler2D wet_mask : filter_linear_mipmap, repeat_disable;
uniform float field_half_length = 79.0;
uniform float field_plane_z = 8.0;
uniform float field_height = 8.0;
uniform float field_night = 0.0;
uniform float snow_cover = 0.0;
uniform bool use_panel_art = false;
uniform bool panel_double_sided = false;
uniform sampler2D panel_art : source_color, filter_linear_mipmap, repeat_disable;
uniform vec2 panel_size_m = vec2(3.28,0.64);
uniform float panel_center_y = 0.0;
varying vec3 local_p;
varying vec3 local_n;
varying vec3 world_p;
varying vec3 world_n;
varying float window_glow;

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
    local_p = VERTEX;
    local_n = NORMAL;
    world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
    window_glow = mix(0.52,1.0,hash21(MODEL_MATRIX[3].xz + vec2(MODEL_MATRIX[3].y*3.71)));
}
// Single virtual plane lookup: directional, view-dependent light streaks,
// not SSR or a substitute for actual object reflections.
vec3 reflected_light(vec3 p, vec3 r, float side, vec2 distortion) {
    float t = (side*field_plane_z-p.z)/(abs(r.z)>0.001 ? r.z : 0.001);
    vec3 hit = p + r*t;
    vec2 uv = vec2(hit.x/(2.0*field_half_length)+0.5, hit.y/field_height) + distortion;
    if (t <= 0.0 || uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) { return vec3(0.0); }
    return side < 0.0 ? texture(light_north,uv).rgb : texture(light_south,uv).rgb;
}
// Compress pigment contrast rather than posterizing texture noise. The
// stepped separation belongs to incident light (see light()), not albedo.
vec3 painted_pigment(vec3 color, float occlusion) {
    float y = dot(color,vec3(0.2126,0.7152,0.0722));
    float q = mix(y,0.12 + 0.64*y,0.46*smoothstep(0.025,0.14,y));
    vec3 hue = color / max(y,0.035);
    vec3 base = hue*q;
    vec3 blue_ink = vec3(0.48,0.65,0.96);
    float shadow = (1.0-smoothstep(0.22,0.64,y)) * mix(0.42,1.0,1.0-occlusion);
    return clamp(mix(base,base*blue_ink,0.48*shadow),vec3(0.0),vec3(1.0));
}
// Source albedo retains its seams/identity. Adjacent world-space masses
// shift pigment temperature, not geometry or screen-space pixels.
vec3 presentation_pigment(vec3 source, float occ) {
    vec3 n = abs(normalize(world_n));
    vec2 p = n.y > 0.7 ? world_p.xz : vec2(n.z > n.x ? world_p.x : world_p.z, -world_p.y);
    vec2 uv = p / max(pigment_mass_size_m, 0.1);
    float broad = value_noise(uv * vec2(0.75, 1.2));
    float detail = value_noise(uv * vec2(1.6, 2.4) + vec2(11.0, 7.0));
    float mass = smoothstep(0.30, 0.68, broad * 0.76 + detail * 0.24);
    float y = dot(source, vec3(0.2126, 0.7152, 0.0722));
    vec3 ink = mix(pigment_cool.rgb, pigment_warm.rgb, mass);
    // Gain preserves pigment variation and joints from the original maps.
    float gain = clamp(0.18 + 1.65 * sqrt(max(y, 0.0)), 0.18, 1.7);
    float saturation = max(source.r, max(source.g, source.b)) - min(source.r, min(source.g, source.b));
    // Strongly colored source details retain their color rather than becoming gray-blue.
    // Do not lift dark mortar, recesses or already painted shadow into a uniform tint.
    float amount = pigment_mix * mix(1.0, 0.42, smoothstep(0.13, 0.48, saturation));
    amount *= mix(0.35, 1.0, smoothstep(0.025, 0.16, y));
    vec3 painted = ink * gain * mix(0.72, 1.0, occ);
    return clamp(mix(source, painted, amount) * mix(1.0, mix(0.84, 1.12, mass), pigment_mass_strength), vec3(0.0), vec3(1.0));
}
void fragment() {
    if (use_baked_maps) {
        ALBEDO = texture(baked_albedo, UV).rgb;
        NORMAL_MAP = texture(baked_normal, UV).rgb;
        NORMAL_MAP_DEPTH = 0.7;
        vec3 orm = texture(baked_orm, UV).rgb;
        AO = orm.r;
        ROUGHNESS = orm.g;
        METALLIC = orm.b;
        SPECULAR = 0.45;
        EMISSION = baked_emission_tint.rgb * emission_value * mix(0.35,1.0,clamp(dot(ALBEDO,vec3(1.0)),0.0,1.0));
        if (vary_window_glow) {
            EMISSION *= window_glow * mix(0.7,1.0,smoothstep(0.05,0.9,UV.y));
        }
        if (baked_emission_from_albedo) {
            EMISSION = ALBEDO * emission_value * vec3(1.0,0.82,0.62) * mix(0.55,1.0,orm.r);
        }
        if (use_panel_art && (local_n.z > 0.8 || (panel_double_sided && local_n.z < -0.8))) {
            float face_x = local_n.z < 0.0 ? -local_p.x : local_p.x;
            vec2 p = vec2(face_x / panel_size_m.x + 0.5, 0.5 - (local_p.y-panel_center_y)/panel_size_m.y);
            vec3 ink = texture(panel_art,p).rgb;
            ALBEDO = ink;
            if (panel_double_sided) {
                ALBEDO *= mix(0.78,1.0,orm.r);
            }
            float panel_emission = 0.55;
            if (panel_double_sided) {
                // Enamel lettering is the light accent, not the whole board.
                float lettering = smoothstep(0.20, 0.65, dot(ink, vec3(0.2126,0.7152,0.0722)));
                panel_emission = mix(0.24, 1.10, lettering);
            }
            EMISSION = ALBEDO * emission_value * panel_emission;
        }
    } else if (use_surface_pack) {
        vec3 n = normalize(world_n);
        vec2 uv = abs(n.y) > 0.7 ? world_p.xz : vec2(abs(n.z)>abs(n.x) ? world_p.x : world_p.z, -world_p.y);
        vec2 t = uv / tile_size_m;
        vec3 orm = texture(tile_orm,t).rgb;
        float wet = surface_kind==4 || surface_kind==5 ? wetness : wetness*0.12;
        vec3 tile_color = texture(tile_albedo,t).rgb;
        if (illustrated_tones && (surface_kind==0 || surface_kind==1)) {
            // Reduce the existing coarse blotches as well as fine relief; retain
            // original pigment and seam rhythm instead of a different material.
            vec3 mean_pigment = textureLod(tile_albedo,vec2(0.5),10.0).rgb;
            tile_color = mix(tile_color,mean_pigment,0.46);
        }
        ALBEDO = tile_color * mix(1.0,0.76,wet);
        NORMAL_MAP = texture(tile_normal,t).rgb;
        NORMAL_MAP_DEPTH = surface_kind==4 ? mix(0.48,0.2,wet) : 0.30;
        AO = orm.r; ROUGHNESS = mix(orm.g,0.24,wet); METALLIC = orm.b; SPECULAR = 0.48;
        if (use_light_field && n.y > 0.7 && (surface_kind==4 || surface_kind==5)) {
            vec2 field_uv = vec2(world_p.x/(2.0*field_half_length)+0.5, world_p.z/(2.0*(field_plane_z+3.0))+0.5);
            vec3 road_masks = texture(wet_mask,field_uv).rgb;
            float coverage = road_masks.r;
            if (surface_kind==4) {
                ALBEDO *= 1.0-0.25*road_masks.b;
                ALBEDO = mix(ALBEDO,vec3(0.47,0.42,0.31),road_masks.g*0.72);
            }
            float film = wetness * smoothstep(0.23,0.88,coverage);
            vec3 tile_n = texture(tile_normal,t).rgb*2.0-1.0;
            vec3 ray = reflect(normalize(world_p-CAMERA_POSITION_WORLD),vec3(0.0,1.0,0.0));
            vec2 distort = vec2(tile_n.x*0.015, tile_n.y*0.16);
            vec3 field = reflected_light(world_p,ray,-1.0,distort)+reflected_light(world_p,ray,1.0,distort);
            float fresnel = pow(1.0-abs(normalize(CAMERA_POSITION_WORLD-world_p).y),2.0);
            ROUGHNESS = mix(orm.g,0.28,film);
            float breakup = mix(0.35,1.0,smoothstep(0.35,0.74,orm.g));
            if (noir_art_review) {
                // World-space breakup preserves patches of rough wet stone.
                float patches = smoothstep(0.31,0.70,value_noise(world_p.xz*1.35));
                film *= mix(0.42,1.0,patches);
                ROUGHNESS = mix(orm.g,0.35,film);
                breakup *= mix(0.52,1.0,patches);
            }
            vec3 reflected = field * film * field_night * (0.16+1.05*fresnel)*breakup*(1.0-snow_cover);
            if (illustrated_wet) {
                // Bound the ADDITIVE field itself, not only PBR roughness. Stable
                // world-space interruptions, elongated across the direction of travel.
                float patches = smoothstep(0.41,0.68,value_noise(world_p.xz*vec2(1.7,0.62)));
                float seams = smoothstep(0.27,0.55,value_noise(world_p.xz*vec2(4.0,1.1)));
                float strength = mix(0.18,0.82,patches*seams);
                reflected *= strength;
                float peak = max(reflected.r,max(reflected.g,reflected.b));
                reflected *= min(1.0,0.42/max(peak,0.0001));
                ROUGHNESS = mix(orm.g,0.53,film*patches);
                SPECULAR *= mix(0.48,0.76,patches);
            }
            if (presentation_wet) {
                // Irregular broken strokes, elongated across the pavement.
                // Preserve reflected source hues and separately bound additive energy.
                vec2 patch_uv = world_p.xz / max(wet_patch_size_m, 0.1);
                float patches = smoothstep(0.37, 0.63, value_noise(patch_uv * vec2(0.62, 1.75)));
                float cracks = smoothstep(0.25, 0.53, value_noise(patch_uv * vec2(1.4, 3.2) + vec2(13.0, 3.0)));
                float glint = patches * cracks;
                reflected *= mix(wet_gap, 1.0, glint);
                float peak = max(reflected.r, max(reflected.g, reflected.b));
                reflected *= min(1.0, wet_peak / max(peak, 0.0001));
                ROUGHNESS = mix(orm.g, wet_roughness, film * glint);
                SPECULAR *= mix(wet_specular_scale, 1.0, glint);
            }
            EMISSION += reflected;
            float snow = snow_cover*smoothstep(0.2,0.75,coverage);
            ALBEDO=mix(ALBEDO,vec3(0.68,0.73,0.78),snow);
            ROUGHNESS=mix(ROUGHNESS,0.85,snow);
        }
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
    } else if (surface_kind == 6) {
        float drift = value_noise(uv * vec2(0.36, 1.7)) - 0.5;
        float ripples = 0.5 + 0.5 * sin(uv.y * 8.0 + drift * 8.0 + TIME * 0.55);
        float crest = smoothstep(0.76, 0.98, ripples) * smoothstep(0.37, 0.79, value_noise(uv * vec2(0.64, 1.12)));
        float grazing = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
        pigment *= mix(0.64, 1.24, broad);
        pigment = mix(pigment, glass_sky.rgb * 0.6, grazing * (0.10 + 0.23 * crest));
        rough = mix(rough, 0.11, crest);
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
    if (presentation_material && illustrated_opaque && !use_panel_art && emission_value <= 0.0 && surface_kind != 3 && surface_kind != 6) {
        vec3 painted = presentation_pigment(ALBEDO, AO);
        ALBEDO = mix(painted, ALBEDO, (surface_kind==4 || surface_kind==5) ? snow_cover : 0.0);
        NORMAL_MAP_DEPTH *= presentation_normal_scale;
        SPECULAR *= presentation_specular_scale;
    }
    if (illustrated_tones && illustrated_opaque && !use_panel_art && emission_value <= 0.0 && surface_kind != 3 && surface_kind != 6) {
        ALBEDO = painted_pigment(ALBEDO,AO);
        NORMAL_MAP_DEPTH *= 0.48;
        SPECULAR *= 0.58;
    }
}
void light() {
    float ndl = max(dot(NORMAL,LIGHT),0.0);
    float bands = 0.44*smoothstep(0.06,0.32,ndl)
        + 0.36*smoothstep(0.38,0.65,ndl)
        + 0.20*smoothstep(0.70,0.93,ndl);
    vec3 colored = mix(shadow_tint.rgb,vec3(1.0),smoothstep(0.0,0.7,ndl));
    vec3 tone = mix(vec3(ndl),bands*colored,stylize_light);
    bool paint = illustrated_tones && illustrated_opaque && !use_panel_art && emission_value <= 0.0 && surface_kind != 3 && surface_kind != 6;
    if (paint) {
        // Three broad local light masses. Preserve actual light direction,
        // occlusion, colored emitters and attenuation, rather than a global tint.
        float half_tone = smoothstep(0.20,0.34,ndl);
        float light_tone = smoothstep(0.57,0.73,ndl);
        vec3 ink = mix(vec3(0.40,0.58,0.95)*0.20,vec3(0.74,0.80,0.98)*0.60,half_tone);
        ink = mix(ink,vec3(1.0),light_tone);
        tone = ink*smoothstep(0.0,0.08,ndl);
    }
    if (presentation_lighting && illustrated_opaque && !use_panel_art && emission_value <= 0.0 && surface_kind != 3 && surface_kind != 6) {
        float half_band = smoothstep(0.22, 0.43, ndl);
        float direct_band = smoothstep(0.62, 0.82, ndl);
        vec3 shadow_hue = presentation_shadow.rgb / max(max(presentation_shadow.r, max(presentation_shadow.g, presentation_shadow.b)), 0.001);
        vec3 half_hue = presentation_half_tone.rgb / max(max(presentation_half_tone.r, max(presentation_half_tone.g, presentation_half_tone.b)), 0.001);
        vec3 ink = mix(shadow_hue * 0.28, half_hue * 0.72, half_band);
        ink = mix(ink, vec3(1.0), direct_band);
        // Preserve the chroma of warm local emitters instead of tinting every
        // half-tone with the same cool daylight ink. Direction and attenuation remain real.
        float warm_local = 0.0;
        if (!LIGHT_IS_DIRECTIONAL) {
            float max_channel = max(max(LIGHT_COLOR.r, LIGHT_COLOR.g), max(LIGHT_COLOR.b, 0.001));
            warm_local = smoothstep(0.10, 0.45, (LIGHT_COLOR.r - LIGHT_COLOR.b) / max_channel);
        }
        tone = mix(ink * smoothstep(0.0, 0.09, ndl), vec3(bands), warm_local);
    }
    DIFFUSE_LIGHT += tone*ATTENUATION*LIGHT_COLOR/PI;
    vec3 half_vec = normalize(LIGHT+VIEW);
    float ndh = max(dot(NORMAL,half_vec),0.0);
    float exponent = mix(9.0,96.0,1.0-ROUGHNESS);
    float spec = pow(ndh,exponent)*ndl;
    float rim = pow(1.0-max(dot(NORMAL,VIEW),0.0),3.0)*ndl;
    float highlight = spec*mix(0.18,0.58,METALLIC)*(surface_kind==4 ? mix(1.0,2.4,wetness) : 1.0)+rim*0.075*stylize_light;
    if (paint) { highlight *= 0.50; }
    if (presentation_material && illustrated_opaque && !use_panel_art && surface_kind != 3 && surface_kind != 6) { highlight *= presentation_specular_scale; }
    if (illustrated_wet && (surface_kind==4 || surface_kind==5)) { highlight *= 0.45; }
    SPECULAR_LIGHT += highlight * ATTENUATION*LIGHT_COLOR;
}
