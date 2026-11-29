shader_type spatial;
render_mode diffuse_burley;
uniform float night : hint_range(0.0, 1.0) = 1.0;
varying vec3 world_p;
varying vec3 world_n;
void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}
float hash21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void fragment() {
	vec3 n = abs(normalize(world_n));
	vec2 p = vec2(n.x > n.z ? world_p.z : world_p.x, world_p.y);
	vec2 cell = p / vec2(2.8, 3.7);
	vec2 f = fract(cell);
	vec2 aa = max(fwidth(cell), vec2(0.012));
	float window = (1.0-smoothstep(0.19-aa.x,0.19+aa.x,abs(f.x-0.5))) * (1.0-smoothstep(0.27-aa.y,0.27+aa.y,abs(f.y-0.52)));
	window *= (1.0-step(0.5,n.y)) * step(0.5,hash21(floor(cell)));
	ALBEDO = vec3(0.14,0.16,0.19) + window * vec3(0.035);
	ROUGHNESS = 0.93;
	EMISSION = vec3(0.75,0.43,0.19) * window * night * 0.52;
}
