shader_type sky;
uniform vec3 horizon : source_color = vec3(0.13, 0.18, 0.25);
uniform vec3 zenith : source_color = vec3(0.025, 0.045, 0.09);
uniform float daylight = 0.0;
float hash21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise2(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f*f*(3.0-2.0*f);
	return mix(mix(hash21(i), hash21(i+vec2(1.0,0.0)), f.x), mix(hash21(i+vec2(0.0,1.0)), hash21(i+vec2(1.0,1.0)), f.x), f.y);
}
void sky() {
	float elevation = max(EYEDIR.y, 0.0);
	vec3 base = mix(horizon, zenith, smoothstep(0.0, 0.9, elevation));
	vec2 p = EYEDIR.xz / (0.32 + elevation) * 4.0;
	float clouds = noise2(p) * 0.57 + noise2(p*2.03)*0.29 + noise2(p*4.1)*0.14;
	float cloud = smoothstep(0.37, 0.76, clouds);
	vec3 cloud_color = mix(vec3(0.07,0.085,0.12), vec3(0.30,0.34,0.38), daylight);
	float moon = smoothstep(0.9991, 0.9997, dot(EYEDIR, normalize(vec3(-0.4,0.65,-0.5)))) * (1.0-daylight);
	COLOR = mix(base, cloud_color, cloud*0.78) + vec3(0.6,0.73,0.95)*moon*(1.0-cloud*0.8);
}
