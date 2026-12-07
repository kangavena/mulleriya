shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D splat_tex : source_color, filter_linear_mipmap;
uniform sampler2D tex_grass : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_sand : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_rock : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_asphalt : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D norm_detail : hint_normal, filter_linear_mipmap, repeat_enable;

uniform vec2 tile_scale = vec2(280.0, 460.0);

void fragment() {
	vec4 sp = texture(splat_tex, UV);
	vec2 duv = UV * tile_scale;

	float w_jungle = sp.r;
	float w_sand = sp.g;
	float w_rock = sp.b;
	float w_road = sp.a;
	float w_grass = max(0.06, 1.0 - max(max(w_jungle, w_sand), max(w_rock, w_road)));

	float w_sum = w_grass + w_jungle + w_sand + w_rock + w_road + 0.0001;
	w_grass /= w_sum;
	w_jungle /= w_sum;
	w_sand /= w_sum;
	w_rock /= w_sum;
	w_road /= w_sum;

	vec3 c_grass = texture(tex_grass, duv).rgb;
	vec3 c_jungle = c_grass * vec3(0.60, 0.76, 0.54);
	vec3 c_sand = texture(tex_sand, duv).rgb * vec3(0.95, 0.86, 0.72);
	vec3 c_rock = texture(tex_rock, duv * 0.72).rgb;
	vec3 c_road = max(texture(tex_asphalt, duv * 1.45).rgb, vec3(0.18, 0.19, 0.21));

	vec3 base_col = c_grass * w_grass + c_jungle * w_jungle + c_sand * w_sand + c_rock * w_rock + c_road * w_road;
	ALBEDO = base_col * COLOR.rgb;
	NORMAL_MAP = texture(norm_detail, duv).rgb;
	NORMAL_MAP_DEPTH = 0.85;
	ROUGHNESS = mix(0.88, 0.66, w_road + w_sand * 0.35);
	METALLIC = 0.02;
}
