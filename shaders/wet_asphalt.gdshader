shader_type spatial;
varying vec3 world_p;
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
}
