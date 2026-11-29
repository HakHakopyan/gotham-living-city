shader_type canvas_item;
render_mode unshaded;
uniform float intensity : hint_range(0.0, 1.0) = 0.65;
float hash21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float rain(vec2 p, float speed, float density) {
	p.x += p.y * 0.17;
	p.y -= TIME * speed;
	vec2 q = p * vec2(density, density * 0.14);
	vec2 id = floor(q);
	vec2 f = fract(q);
	float r = hash21(id);
	float thin = 1.0 - smoothstep(0.014, 0.045, abs(f.x - (0.15 + r * 0.7)));
	float tail = smoothstep(0.0, 0.12, f.y) * (1.0 - smoothstep(0.48, 0.75, f.y));
	return thin * tail * step(0.53, r);
}
void fragment() {
	vec2 p = UV * vec2(1.0, 2.2);
	float a = rain(p, 1.8, 85.0) * 0.24 + rain(p + vec2(0.36, 0.15), 2.5, 47.0) * 0.27;
	COLOR = vec4(vec3(0.67, 0.79, 0.92), a * intensity);
}
