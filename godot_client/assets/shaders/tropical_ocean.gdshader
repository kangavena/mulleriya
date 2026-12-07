shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, specular_schlick_ggx;

uniform sampler2D water_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec3 shallow_color : source_color = vec3(0.08, 0.44, 0.56);
uniform vec3 deep_color : source_color = vec3(0.03, 0.16, 0.30);
uniform vec3 sun_dir = vec3(-0.93, 0.26, -0.25);
uniform vec3 sun_tint : source_color = vec3(1.0, 0.68, 0.32);

void fragment() {
	vec2 uv1 = UV * vec2(150.0, 150.0) + vec2(TIME * 0.018, TIME * 0.012);
	vec2 uv2 = UV * vec2(95.0, 95.0) - vec2(TIME * 0.014, -TIME * 0.017);
	vec3 n_map = normalize(texture(water_normal, uv1).rgb + texture(water_normal, uv2).rgb - vec3(0.5, 0.5, 0.0));

	vec3 n_world = normalize(vec3((n_map.x - 0.5) * 0.75, 1.0, (n_map.y - 0.5) * 0.75));
	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);

	// Golden sunset specular glitter path across Indian Ocean waves (world-space)
	vec3 view_world = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 half_v = normalize(normalize(sun_dir) + view_world);
	float spec = pow(max(dot(n_world, half_v), 0.0), 48.0) * 1.55;
	float broad_glow = pow(max(dot(n_world, half_v), 0.0), 8.0) * 0.36;
	float foam = smoothstep(0.84, 0.98, n_map.z) * 0.28;

	ALBEDO = mix(deep_color, shallow_color, 0.25 + fresnel * 0.65) + sun_tint * (broad_glow + spec) + vec3(foam);
	NORMAL_MAP = n_map;
	NORMAL_MAP_DEPTH = 0.70;
	ROUGHNESS = 0.14;
	METALLIC = 0.22;
	SPECULAR = 0.85;
}
