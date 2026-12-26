shader_type sky;
// Coarse world-direction cloud masses; independent of camera position.
// Static diagnostic cloud layer, not a cloud-motion or volumetric claim.
uniform vec3 horizon : source_color;
uniform vec3 zenith : source_color;
uniform vec3 ground : source_color;
uniform float coverage : hint_range(0.0, 1.0) = 0.0;
uniform float daylight : hint_range(0.0, 1.0) = 0.0;
float hash21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float value_noise(vec2 p) {
    vec2 i = floor(p); vec2 f = fract(p); f = f*f*(3.0-2.0*f);
    return mix(mix(hash21(i), hash21(i+vec2(1.0,0.0)), f.x), mix(hash21(i+vec2(0.0,1.0)), hash21(i+vec2(1.0,1.0)), f.x), f.y);
}
void sky() {
    float elevation = max(EYEDIR.y, 0.0);
    vec3 base = mix(horizon, zenith, smoothstep(0.0, 0.85, elevation));
    vec2 p = EYEDIR.xz / (0.45 + elevation) * 2.8;
    float mass = value_noise(p) * 0.72 + value_noise(p*2.0+vec2(5.1,2.4))*0.28;
    float threshold = mix(0.96, 0.12, coverage);
    float cloud = smoothstep(threshold-0.09, threshold+0.12, mass) * smoothstep(0.0, 0.12, elevation) * smoothstep(0.0, 0.10, coverage);
    vec3 cloud_color = mix(vec3(0.045,0.055,0.085), vec3(0.32,0.34,0.39), daylight);
    vec3 clouds = mix(base, cloud_color, cloud*0.85);
    COLOR = mix(mix(horizon, ground, smoothstep(0.0,0.65,-EYEDIR.y)), clouds, step(0.0,EYEDIR.y));
}
