shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix;
uniform float wetness = 0.0;
uniform float phase_seconds = 0.0;
uniform vec3 warm : source_color = vec3(0.86, 0.65, 0.42);
uniform vec3 cool : source_color = vec3(0.20, 0.31, 0.42);
uniform vec3 lamp_position = vec3(0.0);
varying vec3 world_position;
void vertex() {
    world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
    vec2 p = (UV - vec2(0.5)) * 2.0;
    float edge = length(p * vec2(0.88, 1.0)) + 0.06 * sin(p.x * 9.0 + p.y * 13.0);
    float coverage = 1.0 - smoothstep(0.71, 0.99, edge);
    // Break the long reflection into short strokes with staggered ends.
    float ripple = world_position.z * 32.0 + p.x * 1.2 + phase_seconds * 1.7;
    float row = floor(ripple / 6.28318);
    float center = 0.14 * sin(row * 2.4 + phase_seconds);
    float width = 0.20 + 0.21 * (0.5 + 0.5 * sin(row * 3.8));
    float taper = 1.0 - smoothstep(width * 0.46, width, abs(p.x - center));
    float stroke = taper * smoothstep(0.48, 0.93, sin(ripple));
    vec3 to_lamp = world_position - lamp_position;
    float lamp_weight = 1.0 / (1.0 + 0.075 * dot(to_lamp, to_lamp));
    float view_weight = mix(0.7, 1.0, 1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))));
    ALBEDO = mix(cool, warm, smoothstep(0.04, 0.72, stroke));
    ALPHA = wetness * coverage * (0.10 + 0.83 * stroke * lamp_weight) * view_weight;
}
