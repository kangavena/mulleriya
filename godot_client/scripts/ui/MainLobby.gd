extends Node3D
## 16:9 Main Lobby with 3D Tropical Sri Lanka Soldier + Tuk-Tuk Showcase,
## 9-Province Selector, My Location Pin, War Map Standings, VPS Online, & LAN Wi-Fi Play.

var _showcase_pivot: Node3D
var _showcase_soldier: Node3D
var _lobby_time: float = 0.0
var _ui_root: Control
var _title_lbl: Label
var _sub_lbl: Label
var _callsign_edit: LineEdit
var _home_opt: OptionButton
var _target_opt: OptionButton
var _my_loc_lbl: Label
var _role_raid_btn: Button
var _role_def_btn: Button
var _solo_btn: Button
var _squad_btn: Button
var _status_lbl: Label

var _home_pin: ColorRect
var _target_pin: ColorRect
var _home_emblem: TextureRect
var _target_emblem: TextureRect
var _loading_overlay: Control
var _standings_panel: PanelContainer
var _standings_box: VBoxContainer


func _ready() -> void:
	var args := OS.get_cmdline_args() + OS.get_cmdline_user_args()
	if "--server" in args or DisplayServer.get_name() == "headless":
		call_deferred("_enter_headless_server")
		return

	_build_3d_lobby_showcase()
	_build_lobby_ui()
	_refresh_texts()
	_fetch_vps_standings()
	AudioManager.start_ambience()

	if not GameConfig.terms_accepted:
		_show_terms_modal()

	Localization.language_changed.connect(func(_l): _refresh_texts())
	NetworkManager.connection_succeeded.connect(_launch_battle_with_splash)
	NetworkManager.connection_failed.connect(func(r):
		_status_lbl.text = "Server Error: " + r
	)


func _enter_headless_server() -> void:
	get_tree().change_scene_to_file("res://scenes/BattleWorld.tscn")


func _build_3d_lobby_showcase() -> void:
	var env_node := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sm := PanoramaSkyMaterial.new()
	sm.panorama = load("res://assets/textures/sunset_skybox.png")
	sky.sky_material = sm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.88
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	env.glow_intensity = 0.45
	env.glow_bloom = 0.12
	env.fog_enabled = true
	env.fog_light_color = Color(0.84, 0.52, 0.28)
	env.fog_density = 0.0020
	env_node.environment = env
	add_child(env_node)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-14.0, -165.0, 0.0)
	sun.light_color = Color(1.0, 0.74, 0.42)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	add_child(sun)

	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-26.0, 28.0, 0.0)
	fill.light_color = Color(1.0, 0.88, 0.76)
	fill.light_energy = 0.75
	fill.shadow_enabled = false
	add_child(fill)

	var cam := Camera3D.new()
	add_child(cam)
	cam.position = Vector3(0.35, 1.75, 4.95)
	cam.look_at(Vector3(-0.25, 1.20, -2.5))
	cam.current = true

	# Distant Indian Ocean + Colombo Skyline + Lotus Tower horizon backdrop
	var ocean := MeshInstance3D.new()
	var opm := PlaneMesh.new()
	opm.size = Vector2(220.0, 140.0)
	ocean.mesh = opm
	ocean.position = Vector3(0.0, -1.65, -48.0)
	var o_sh := load("res://assets/shaders/tropical_ocean.gdshader") as Shader
	if o_sh:
		var o_mat := ShaderMaterial.new()
		o_mat.shader = o_sh
		o_mat.set_shader_parameter("water_normal", load("res://assets/textures/water_normal.png"))
		o_mat.set_shader_parameter("sun_dir", Vector3(-0.25, 0.24, -0.94))
		ocean.material_override = o_mat
	add_child(ocean)

	var lotus_path := "res://assets/models/lotus_tower.glb" if ResourceLoader.exists("res://assets/models/lotus_tower.glb") else "res://assets/models/lotus_tower.gltf"
	var lotus_s := load(lotus_path) as PackedScene
	if lotus_s:
		var lt := lotus_s.instantiate()
		lt.position = Vector3(6.5, -1.65, -44.0)
		lt.scale = Vector3.ONE * 0.28
		add_child(lt)
	var skyline_path := "res://assets/models/colombo_skyline.glb" if ResourceLoader.exists("res://assets/models/colombo_skyline.glb") else "res://assets/models/colombo_skyline.gltf"
	var skyline_s := load(skyline_path) as PackedScene
	if skyline_s:
		for sk_spec in [
			{"pos": Vector3(-5.5, -1.65, -46.0), "ry": 0.25, "sc": 0.24},
			{"pos": Vector3(13.5, -1.65, -45.0), "ry": -0.35, "sc": 0.24},
		]:
			var sk := skyline_s.instantiate()
			sk.position = sk_spec["pos"]
			sk.rotation.y = float(sk_spec["ry"])
			sk.scale = Vector3.ONE * float(sk_spec["sc"])
			add_child(sk)

	_showcase_pivot = Node3D.new()
	add_child(_showcase_pivot)

	# Ground coastal sand/rock pad + coastal highway guardrail & granite boulders
	var pad := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 6.5
	cm.bottom_radius = 7.2
	cm.height = 0.4
	pad.mesh = cm
	pad.position.y = -0.2
	var pmat := StandardMaterial3D.new()
	pmat.albedo_texture = load("res://assets/textures/terrain_sand_albedo.png")
	pmat.normal_enabled = true
	pmat.normal_texture = load("res://assets/textures/terrain_sand_normal.png")
	pad.material_override = pmat
	_showcase_pivot.add_child(pad)

	var rock_s := load("res://assets/models/cc0_rock/rock_boulder_dry.gltf") as PackedScene
	if rock_s:
		for r_spec in [
			{"pos": Vector3(1.85, -0.05, 1.35), "ry": 0.4, "sc": 0.24},
			{"pos": Vector3(-2.35, -0.1, 0.35), "ry": 1.7, "sc": 0.32},
		]:
			var rk := rock_s.instantiate()
			rk.position = r_spec["pos"]
			rk.rotation.y = float(r_spec["ry"])
			rk.scale = Vector3.ONE * float(r_spec["sc"])
			_showcase_pivot.add_child(rk)

	var rail_s := load("res://assets/models/road_guardrail.gltf") as PackedScene
	if rail_s:
		var rl := rail_s.instantiate()
		rl.position = Vector3(-0.6, 0.0, -2.5)
		rl.rotation.y = 0.28
		rl.scale = Vector3.ONE * 0.46
		_showcase_pivot.add_child(rl)

	_refresh_showcase()
	GameConfig.settings_changed.connect(_refresh_showcase)

	var tuktuk_s := load("res://assets/models/tuktuk.gltf") as PackedScene
	if tuktuk_s:
		var tt := tuktuk_s.instantiate()
		tt.position = Vector3(0.45, 0.0, -0.95)
		tt.rotation.y = 0.72
		_showcase_pivot.add_child(tt)

	var palm_s := load("res://assets/models/coconut_palm.gltf") as PackedScene
	if palm_s:
		for p_spec in [
			{"pos": Vector3(-3.0, -0.15, -1.9), "ry": 0.4, "sc": 0.85},
			{"pos": Vector3(2.9, -0.15, -1.7), "ry": -1.1, "sc": 0.82},
		]:
			var pm := palm_s.instantiate()
			pm.position = p_spec["pos"]
			pm.rotation.y = float(p_spec["ry"])
			pm.scale = Vector3.ONE * float(p_spec["sc"])
			_showcase_pivot.add_child(pm)


func _refresh_showcase() -> void:
	if is_instance_valid(_showcase_soldier):
		_showcase_soldier.free()
	if GameConfig.appearance != 0:
		_showcase_soldier = Wardrobe.create(GameConfig.appearance, GameConfig.avatar_style)
		_showcase_soldier.position = Vector3(1.05, 0, 1.55)
		_showcase_soldier.rotation.y = -0.3
		_showcase_pivot.add_child(_showcase_soldier)
		return
	var soldier_s := load("res://assets/models/henry_soldier/scene.gltf") as PackedScene
	if soldier_s:
		var sol := soldier_s.instantiate()
		_showcase_soldier = sol
		sol.position = Vector3(1.05, 0.0, 1.55)
		sol.rotation.y = 2.65
		_showcase_pivot.add_child(sol)
		var ap := sol.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if ap and ap.has_animation("rifle_idle_aiming"):
			var anim := ap.get_animation("rifle_idle_aiming")
			if anim: anim.loop_mode = Animation.LOOP_LINEAR
			ap.play("rifle_idle_aiming")
		CharacterCustomizer.apply_character_look(sol, GameConfig.char_preset, GameConfig.char_headgear, GameConfig.char_vest, GameConfig.char_tint)
		var skel := sol.find_child("Skeleton3D", true, false) as Skeleton3D
		var rifle_s := load("res://assets/models/t56_rifle.gltf") as PackedScene
		if skel and rifle_s:
			var ba := BoneAttachment3D.new()
			ba.bone_name = "HandR_3"
			skel.add_child(ba)
			var rf := rifle_s.instantiate()
			rf.position = Vector3(0.0, 0.06, 0.02)
			rf.rotation_degrees = Vector3(85.0, 0.0, 0.0)
			ba.add_child(rf)


func _process(delta: float) -> void:
	_lobby_time += delta
	if _showcase_pivot:
		_showcase_pivot.rotation.y = sin(_lobby_time * 0.35) * 0.18


func _build_lobby_ui() -> void:
	var cl := CanvasLayer.new()
	add_child(cl)
	_ui_root = Control.new()
	_ui_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_ui_root.theme = Localization.ui_theme
	cl.add_child(_ui_root)

	# Top Header Bar
	var top_bar := PanelContainer.new()
	top_bar.anchor_left = 0.0
	top_bar.anchor_right = 1.0
	top_bar.offset_left = 14.0
	top_bar.offset_right = -14.0
	top_bar.offset_top = 10.0
	top_bar.offset_bottom = 76.0
	_ui_root.add_child(top_bar)

	var thb := HBoxContainer.new()
	thb.add_theme_constant_override("separation", 12)
	top_bar.add_child(thb)

	var logo := TextureRect.new()
	logo.texture = load("res://assets/ui/app_crest.png")
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.custom_minimum_size = Vector2(52, 52)
	thb.add_child(logo)

	var tbox := VBoxContainer.new()
	tbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	thb.add_child(tbox)
	_title_lbl = Label.new()
	_title_lbl.add_theme_font_size_override("font_size", 22)
	_title_lbl.add_theme_color_override("font_color", Color(1.0, 0.82, 0.24))
	tbox.add_child(_title_lbl)
	_sub_lbl = Label.new()
	_sub_lbl.add_theme_font_size_override("font_size", 13)
	tbox.add_child(_sub_lbl)

	# Language Switcher Pills
	for pair in [["EN", "en"], ["සිංහල", "si"], ["தமிழ்", "ta"]]:
		var lb := Button.new()
		lb.text = pair[0]
		var code: String = pair[1]
		lb.pressed.connect(func():
			AudioManager.play_sfx("ui_click", 0.5)
			Localization.set_language(code)
		)
		thb.add_child(lb)

	var char_btn := Button.new()
	char_btn.text = "🧑 CHARACTERS"
	char_btn.modulate = Color(1.0, 0.88, 0.35)
	char_btn.pressed.connect(func():
		AudioManager.play_sfx("ui_click", 0.5)
		var cm := CanvasLayer.new()
		cm.set_script(load("res://scripts/ui/CharacterCustomizeModal.gd"))
		get_tree().current_scene.add_child(cm)
	)
	thb.add_child(char_btn)

	var wm_btn := Button.new()
	wm_btn.text = "🏆 WAR MAP"
	wm_btn.pressed.connect(func():
		_standings_panel.visible = not _standings_panel.visible
		if _standings_panel.visible:
			_fetch_vps_standings()
	)
	thb.add_child(wm_btn)

	var set_btn := Button.new()
	set_btn.text = "⚙ SETTINGS"
	set_btn.pressed.connect(func():
		var sm := CanvasLayer.new()
		sm.set_script(load("res://scripts/ui/SettingsModal.gd"))
		get_tree().current_scene.add_child(sm)
	)
	thb.add_child(set_btn)

	# Left Panel: Soldier Profile, Home Province & My Location
	var left_p := PanelContainer.new()
	left_p.position = Vector2(14, 88)
	left_p.custom_minimum_size = Vector2(360, 560)
	_ui_root.add_child(left_p)
	var lvb := VBoxContainer.new()
	lvb.add_theme_constant_override("separation", 10)
	left_p.add_child(lvb)

	var lbl_cs := Label.new()
	lbl_cs.text = Localization.tr_key("callsign")
	lvb.add_child(lbl_cs)
	_callsign_edit = LineEdit.new()
	_callsign_edit.text = GameConfig.player_name
	_callsign_edit.text_changed.connect(func(t):
		GameConfig.player_name = t.strip_edges()
		GameConfig.save_config()
	)
	lvb.add_child(_callsign_edit)

	var lbl_hp := Label.new()
	lbl_hp.text = Localization.tr_key("home_province")
	lvb.add_child(lbl_hp)
	var hp_row := HBoxContainer.new()
	hp_row.add_theme_constant_override("separation", 8)
	lvb.add_child(hp_row)
	_home_emblem = TextureRect.new()
	_home_emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_home_emblem.custom_minimum_size = Vector2(40, 40)
	hp_row.add_child(_home_emblem)
	_home_opt = OptionButton.new()
	_home_opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for i in range(SriLankaGeo.provinces.size()):
		var p: Dictionary = SriLankaGeo.provinces[i]
		_home_opt.add_item("%s (%sx)" % [str(p["name_en"]), str(p["underdog_mult"])], i)
		if str(p["id"]) == GameConfig.home_province:
			_home_opt.selected = i
	_home_opt.item_selected.connect(func(idx: int):
		var p: Dictionary = SriLankaGeo.provinces[idx]
		GameConfig.home_province = str(p["id"])
		var lms := SriLankaGeo.get_landmarks_for_province(GameConfig.home_province)
		if not lms.is_empty():
			GameConfig.my_location_id = str(lms[0]["id"])
			GameConfig.my_location_x = float(lms[0]["x"])
			GameConfig.my_location_z = float(lms[0]["z"])
			GameConfig.my_location_spawn_x = float(lms[0].get("spawn_x", lms[0]["x"]))
			GameConfig.my_location_spawn_z = float(lms[0].get("spawn_z", float(lms[0]["z"]) + 22.0))
		GameConfig.save_config()
		_refresh_map_pins()
	)
	hp_row.add_child(_home_opt)

	var lbl_ml := Label.new()
	lbl_ml.text = Localization.tr_key("my_location")
	lvb.add_child(lbl_ml)
	_my_loc_lbl = Label.new()
	_my_loc_lbl.add_theme_color_override("font_color", Color(0.45, 0.96, 0.62))
	lvb.add_child(_my_loc_lbl)

	var pin_btn := Button.new()
	pin_btn.text = "📍 " + Localization.tr_key("set_my_location")
	pin_btn.modulate = Color(0.65, 1.0, 0.72)
	pin_btn.pressed.connect(func():
		var mp := CanvasLayer.new()
		mp.set_script(load("res://scripts/ui/MyLocationPicker.gd"))
		mp.location_saved.connect(_refresh_map_pins)
		get_tree().current_scene.add_child(mp)
	)
	lvb.add_child(pin_btn)

	var lbl_tp := Label.new()
	lbl_tp.text = Localization.tr_key("target_province")
	lvb.add_child(lbl_tp)
	var tp_row := HBoxContainer.new()
	tp_row.add_theme_constant_override("separation", 8)
	lvb.add_child(tp_row)
	_target_emblem = TextureRect.new()
	_target_emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_target_emblem.custom_minimum_size = Vector2(40, 40)
	tp_row.add_child(_target_emblem)
	_target_opt = OptionButton.new()
	_target_opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for i in range(SriLankaGeo.provinces.size()):
		var p: Dictionary = SriLankaGeo.provinces[i]
		_target_opt.add_item(str(p["name_en"]), i)
		if str(p["id"]) == GameConfig.target_province:
			_target_opt.selected = i
	_target_opt.item_selected.connect(func(idx: int):
		GameConfig.target_province = str(SriLankaGeo.provinces[idx]["id"])
		GameConfig.save_config()
		_refresh_map_pins()
	)
	tp_row.add_child(_target_opt)

	_status_lbl = Label.new()
	_status_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status_lbl.add_theme_color_override("font_color", Color(1.0, 0.85, 0.35))
	lvb.add_child(_status_lbl)

	# Center-Right Compact Sri Lanka War Map Preview
	var map_panel := PanelContainer.new()
	map_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	map_panel.position = Vector2(-170, 96)
	map_panel.custom_minimum_size = Vector2(240, 360)
	_ui_root.add_child(map_panel)

	var mclip := Control.new()
	mclip.custom_minimum_size = Vector2(220, 330)
	map_panel.add_child(mclip)

	var wm := TextureRect.new()
	wm.texture = load("res://assets/data/srilanka_warmap.png")
	wm.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	wm.stretch_mode = TextureRect.STRETCH_SCALE
	wm.size = Vector2(220, 330)
	mclip.add_child(wm)

	_home_pin = ColorRect.new()
	_home_pin.color = Color(0.2, 1.0, 0.45)
	_home_pin.size = Vector2(12, 12)
	mclip.add_child(_home_pin)

	_target_pin = ColorRect.new()
	_target_pin.color = Color(1.0, 0.22, 0.22)
	_target_pin.size = Vector2(12, 12)
	mclip.add_child(_target_pin)

	# Right Column: Tactical Deployment Mode & Play Buttons
	var right_p := PanelContainer.new()
	right_p.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	right_p.position = Vector2(-395, 88)
	right_p.custom_minimum_size = Vector2(380, 560)
	_ui_root.add_child(right_p)
	var rvb := VBoxContainer.new()
	rvb.add_theme_constant_override("separation", 10)
	right_p.add_child(rvb)

	_role_raid_btn = Button.new()
	_role_raid_btn.custom_minimum_size = Vector2(0, 44)
	_role_raid_btn.pressed.connect(func():
		GameConfig.play_role = "raid"
		GameConfig.save_config()
		_refresh_role_buttons()
	)
	rvb.add_child(_role_raid_btn)

	_role_def_btn = Button.new()
	_role_def_btn.custom_minimum_size = Vector2(0, 44)
	_role_def_btn.pressed.connect(func():
		GameConfig.play_role = "defend"
		GameConfig.save_config()
		_refresh_role_buttons()
	)
	rvb.add_child(_role_def_btn)

	var team_hb := HBoxContainer.new()
	team_hb.add_theme_constant_override("separation", 8)
	rvb.add_child(team_hb)
	_solo_btn = Button.new()
	_solo_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_solo_btn.pressed.connect(func():
		GameConfig.squad_mode = "solo"
		_refresh_role_buttons()
	)
	team_hb.add_child(_solo_btn)

	_squad_btn = Button.new()
	_squad_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_squad_btn.pressed.connect(func():
		GameConfig.squad_mode = "squad"
		_refresh_role_buttons()
	)
	team_hb.add_child(_squad_btn)

	var sp := Control.new()
	sp.size_flags_vertical = Control.SIZE_EXPAND_FILL
	rvb.add_child(sp)

	var btn_offline := Button.new()
	btn_offline.text = "▶ " + Localization.tr_key("deploy_offline")
	btn_offline.custom_minimum_size = Vector2(0, 58)
	btn_offline.modulate = Color(1.0, 0.85, 0.28)
	btn_offline.pressed.connect(func():
		AudioManager.play_sfx("ui_click", 0.7)
		NetworkManager.start_offline_solo()
		_launch_battle_with_splash()
	)
	rvb.add_child(btn_offline)

	var btn_vps := Button.new()
	btn_vps.text = "🌐 " + Localization.tr_key("deploy_vps")
	btn_vps.custom_minimum_size = Vector2(0, 54)
	btn_vps.modulate = Color(0.50, 0.86, 1.0)
	btn_vps.pressed.connect(func():
		AudioManager.play_sfx("ui_click", 0.7)
		_status_lbl.text = "Connecting to browser room…" if OS.has_feature("web") else "Connecting to VPS %s:%d..." % [GameConfig.vps_host, GameConfig.vps_udp_port]
		NetworkManager.start_vps_client()
	)
	rvb.add_child(btn_vps)

	var btn_lan := Button.new()
	btn_lan.text = "📡 " + Localization.tr_key("lan_play")
	btn_lan.custom_minimum_size = Vector2(0, 50)
	btn_lan.modulate = Color(0.55, 1.0, 0.68)
	btn_lan.pressed.connect(func():
		AudioManager.play_sfx("ui_click", 0.6)
		var lb := CanvasLayer.new()
		lb.set_script(load("res://scripts/ui/LanBrowserModal.gd"))
		lb.lan_match_started.connect(func(): get_tree().change_scene_to_file("res://scenes/BattleWorld.tscn"))
		get_tree().current_scene.add_child(lb)
	)
	rvb.add_child(btn_lan)

	# Standings Popup Overlay
	_standings_panel = PanelContainer.new()
	_standings_panel.set_anchors_preset(Control.PRESET_CENTER)
	_standings_panel.position = Vector2(-260, -210)
	_standings_panel.custom_minimum_size = Vector2(520, 420)
	_standings_panel.visible = false
	_ui_root.add_child(_standings_panel)
	_standings_box = VBoxContainer.new()
	_standings_panel.add_child(_standings_box)

	# Cinematic Loading Splash Overlay using generated splash_art.png
	_loading_overlay = Control.new()
	_loading_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_loading_overlay.visible = false
	_ui_root.add_child(_loading_overlay)
	var sp_tex := TextureRect.new()
	sp_tex.set_anchors_preset(Control.PRESET_FULL_RECT)
	sp_tex.texture = load("res://assets/ui/splash_art.png")
	sp_tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	sp_tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_loading_overlay.add_child(sp_tex)
	var sp_bar := PanelContainer.new()
	sp_bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	sp_bar.position = Vector2(-240, -90)
	sp_bar.custom_minimum_size = Vector2(480, 62)
	_loading_overlay.add_child(sp_bar)
	var sp_lbl := Label.new()
	sp_lbl.text = "DEPLOYING TO 3D SRI LANKA BATTLEGROUND..."
	sp_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sp_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	sp_lbl.add_theme_font_size_override("font_size", 18)
	sp_lbl.add_theme_color_override("font_color", Color(1.0, 0.85, 0.25))
	sp_bar.add_child(sp_lbl)

	_refresh_role_buttons()
	_refresh_map_pins()


func _launch_battle_with_splash() -> void:
	_loading_overlay.visible = true
	await get_tree().process_frame
	await get_tree().process_frame
	get_tree().change_scene_to_file("res://scenes/BattleWorld.tscn")


func _refresh_texts() -> void:
	_title_lbl.text = Localization.tr_key("game_title")
	_sub_lbl.text = Localization.tr_key("subtitle")
	_role_raid_btn.text = "✈ " + Localization.tr_key("role_raid")
	_role_def_btn.text = "🛡 " + Localization.tr_key("role_defend")
	_solo_btn.text = Localization.tr_key("mode_solo")
	_squad_btn.text = Localization.tr_key("mode_squad")
	_refresh_map_pins()


func _refresh_role_buttons() -> void:
	_role_raid_btn.modulate = Color(1.0, 0.82, 0.25) if GameConfig.play_role == "raid" else Color(0.7, 0.7, 0.75)
	_role_def_btn.modulate = Color(0.45, 1.0, 0.62) if GameConfig.play_role == "defend" else Color(0.7, 0.7, 0.75)
	_solo_btn.modulate = Color(1.0, 0.85, 0.28) if GameConfig.squad_mode == "solo" else Color(0.75, 0.75, 0.8)
	_squad_btn.modulate = Color(1.0, 0.85, 0.28) if GameConfig.squad_mode == "squad" else Color(0.75, 0.75, 0.8)


func _refresh_map_pins() -> void:
	_my_loc_lbl.text = "%s (%d, %d)" % [GameConfig.my_location_id, int(GameConfig.my_location_x), int(GameConfig.my_location_z)]
	var huv := SriLankaGeo.world_to_uv(GameConfig.my_location_x, GameConfig.my_location_z)
	_home_pin.position = Vector2(huv.x * 220.0 - 6.0, huv.y * 330.0 - 6.0)
	var tp := SriLankaGeo.get_province_info(GameConfig.target_province)
	var tuv := SriLankaGeo.world_to_uv(float(tp.get("seed_x", 0.0)), float(tp.get("seed_z", 0.0)))
	_target_pin.position = Vector2(tuv.x * 220.0 - 6.0, tuv.y * 330.0 - 6.0)
	if is_instance_valid(_home_emblem):
		var hp := "res://assets/ui/emblem_%s.png" % GameConfig.home_province
		if ResourceLoader.exists(hp): _home_emblem.texture = load(hp)
	if is_instance_valid(_target_emblem):
		var tpath := "res://assets/ui/emblem_%s.png" % GameConfig.target_province
		if ResourceLoader.exists(tpath): _target_emblem.texture = load(tpath)


func _fetch_vps_standings() -> void:
	for ch in _standings_box.get_children():
		ch.queue_free()
	var hdr := HBoxContainer.new()
	_standings_box.add_child(hdr)
	var tl := Label.new()
	tl.text = Localization.tr_key("war_standings")
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tl.add_theme_font_size_override("font_size", 20)
	hdr.add_child(tl)
	var cb := Button.new()
	cb.text = "✕"
	cb.pressed.connect(func(): _standings_panel.visible = false)
	hdr.add_child(cb)

	var http := HTTPRequest.new()
	add_child(http)
	http.request_completed.connect(func(_res, code, _hdrs, body: PackedByteArray):
		if code == 200:
			var parsed: Variant = JSON.parse_string(body.get_string_from_utf8())
			if parsed is Dictionary and parsed.has("standings"):
				for row in parsed["standings"]:
					var l := Label.new()
					l.text = "%s — War Score: %.1f (x%s Underdog)" % [str(row["name"]), float(row["war_score"]), str(row["underdog_mult"])]
					_standings_box.add_child(l)
				http.queue_free()
				return
		# Offline fallback preview
		for p in SriLankaGeo.provinces:
			var l := Label.new()
			l.text = "%s — Underdog Bonus: %sx" % [str(p["name_en"]), str(p["underdog_mult"])]
			_standings_box.add_child(l)
		http.queue_free()
	)
	http.request(GameConfig.vps_api_url + "/war/standings")


func _show_terms_modal() -> void:
	var dlg := AcceptDialog.new()
	dlg.title = Localization.tr_key("terms_title")
	dlg.dialog_text = Localization.tr_key("terms_body")
	dlg.dialog_autowrap = true
	dlg.min_size = Vector2(540, 210)
	dlg.ok_button_text = Localization.tr_key("accept")
	dlg.confirmed.connect(func():
		GameConfig.terms_accepted = true
		GameConfig.save_config()
	)
	_ui_root.add_child(dlg)
	dlg.popup_centered()
