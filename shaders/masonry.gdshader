shader_type spatial;
render_mode diffuse_burley;
uniform vec3 stone_color : source_color = vec3(0.35, 0.39, 0.43);
uniform float block_width = 1.15;
uniform float block_height = 0.48;
varying vec3 world_p;
varying vec3 world_n;
void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}
float hash21(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
void fragment() {
	vec3 n = abs(normalize(world_n));
	vec2 p = n.y > 0.6 ? world_p.xz : vec2(n.x > n.z ? world_p.z : world_p.x, world_p.y);
	vec2 grid = p / vec2(block_width, block_height);
	grid.x += 0.5 * mod(floor(grid.y), 2.0);
	vec2 cell = fract(grid);
	vec2 edge = min(cell, 1.0 - cell);
	float aa = clamp(max(fwidth(grid.x), fwidth(grid.y)), 0.01, 0.25);
	float mortar = (1.0 - smoothstep(max(0.0, 0.045-aa), 0.045+aa, min(edge.x, edge.y))) * (1.0-smoothstep(0.25, 0.5, max(fwidth(grid.x), fwidth(grid.y))));
	float variation = hash21(floor(grid));
	float grain = hash21(floor(p * 18.0));
	float streak = 0.92 + 0.08 * sin(p.x * 17.0 + sin(p.x * 4.0));
	ALBEDO = stone_color * (0.82 + 0.3 * variation + 0.08 * grain) * streak * mix(1.0, 0.54, mortar);
	ROUGHNESS = 0.87;
	SPECULAR = 0.32;
}
