shader_type spatial;
varying vec3 world_p;
uniform float night : hint_range(0.0, 1.0) = 1.0;
uniform vec3 road_color : source_color = vec3(0.115, 0.135, 0.16);
void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
float hash21(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void fragment() {
	vec2 p = world_p.xz;
	float grain = hash21(floor(p * 32.0));
	float puddle = smoothstep(0.2, 0.75, sin(p.x * 0.81 + sin(p.y * 0.43)) * cos(p.y * 0.31));
	ALBEDO = road_color * (0.85 + grain * 0.25) * mix(1.0, 0.67, puddle);
	ROUGHNESS = mix(0.62, 0.13, puddle);
	SPECULAR = 0.55;
	// Low-cost stylized wet-road highlights, not physically traced reflections.
	vec2 local = mod(p + vec2(22.0), vec2(44.0)) - vec2(22.0);
	float streak_x = exp(-abs(local.x) * 1.6 - abs(local.y) * 0.18);
	float streak_z = exp(-abs(local.y) * 1.6 - abs(local.x) * 0.18);
	float broken = 0.25 + 0.75 * grain;
	EMISSION = vec3(0.34, 0.18, 0.065) * max(streak_x, streak_z) * puddle * broken * night;
}
