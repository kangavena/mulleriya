extends CanvasLayer
## 16:9 Free Fire / PUBG Touch + Desktop HUD:
## - True multi-touch isolation (buttons never steal joystick/look touches)
## - Aim-while-firing Right Fire pad + optional Left Fire button
## - Dynamic floating left joystick + sprint lock
## - Dedicated 2-handed Vehicle Steer / Gas / Brake / Horn overlay
## - Custom PNG weapon/action icons, floating damage numbers, expandable full Sri Lanka War Map, & Scoreboard

var player: CharacterBody3D
var terrain_builder: Node3D

var _root: Control
var _zone_lbl: Label
var _compass_lbl: Label
var _hp_bar: ProgressBar
var _armor_bar: ProgressBar
var _ammo_lbl: Label
var _kills_lbl: Label
var _fps_lbl: Label
var _kill_feed_box: VBoxContainer
var _alert_lbl: Label
var _action_prog_panel: PanelContainer
var _action_prog_lbl: Label
var _action_prog_bar: ProgressBar
var _elim_banner: PanelContainer
var _elim_lbl: Label

var _jump_plane_btn: Button
var _para_btn: Button
var _veh_btn: Button
var _pickup_btn: Button
var _crosshair: Control
var _hitmarker: Label
var _scope_overlay: Control
var _dmg_flash: ColorRect

# Custom HUD touch controls
var _fire_pad: TextureRect
var _left_fire_btn: TextureRect
var _scope_btn: TextureButton
var _jump_btn: TextureButton
var _crouch_btn: TextureButton
var _reload_btn: TextureButton
var _sprint_btn: TextureButton
var _on_foot_group: Array[Control] = []

# Dedicated Vehicle Controls
var _veh_controls: Control
var _veh_speed_lbl: Label

# Minimap & Full Map
var _minimap_tex: TextureRect
var _minimap_marker: ColorRect
var _minimap_plane_dot: ColorRect
var _full_map_modal: PanelContainer
var _full_map_player_pin: ColorRect
var _capture_panel: PanelContainer
var _capture_lbl: Label
var _capture_bar: ProgressBar

var _quick_chat_panel: PanelContainer
var _weapon_btns: Array[Button] = []

# Multi-touch tracking
var _joy_touch_idx: int = -1
var _joy_origin: Vector2 = Vector2.ZERO
var _joy_base: ColorRect
var _joy_knob: ColorRect
var _look_touch_idx: int = -1
var _fire_touch_idx: int = -1
var _lfire_touch_idx: int = -1
var _mouse_captured: bool = false
var _protected_rects: Array[Control] = []


func bind_player(p: CharacterBody3D, tb: Node3D) -> void:
	player = p
	terrain_builder = tb
	player.hud_updated.connect(_on_hud_updated)
	player.damage_popup.connect(_on_damage_popup)
	player.player_eliminated.connect(_on_player_eliminated)


func _ready() -> void:
	layer = 10
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = Localization.ui_theme
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	_build_overlays()
	_build_top_bar()
	_build_minimap_and_full_map()
	_build_bottom_bars()
	_build_touch_controls()
	_build_vehicle_controls()
	_build_quick_chat()
	_apply_custom_hud_layout()

	NetworkManager.kill_feed_received.connect(_on_kill_feed)
	NetworkManager.quick_chat_received.connect(_on_quick_chat)
	NetworkManager.raid_alert_received.connect(_on_raid_alert)
	Localization.language_changed.connect(func(_l): _refresh_labels())
	GameConfig.settings_changed.connect(_apply_custom_hud_layout)


func _build_overlays() -> void:
	# 4x AWM Sniper Scope Vignette + Crosshair Lines
	_scope_overlay = Control.new()
	_scope_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_scope_overlay.visible = false
	_scope_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_scope_overlay)
	var shade := ColorRect.new()
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.color = Color(0.0, 0.0, 0.0, 0.35)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_scope_overlay.add_child(shade)
	var hline := ColorRect.new()
	hline.set_anchors_preset(Control.PRESET_CENTER)
	hline.position = Vector2(-280, -1)
	hline.size = Vector2(560, 2)
	hline.color = Color(0.05, 0.05, 0.05, 0.85)
	_scope_overlay.add_child(hline)
	var vline := ColorRect.new()
	vline.set_anchors_preset(Control.PRESET_CENTER)
	vline.position = Vector2(-1, -240)
	vline.size = Vector2(2, 480)
	vline.color = Color(0.05, 0.05, 0.05, 0.85)
	_scope_overlay.add_child(vline)

	_dmg_flash = ColorRect.new()
	_dmg_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dmg_flash.color = Color(0.85, 0.08, 0.08, 0.0)
	_dmg_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_dmg_flash)

	_crosshair = Control.new()
	_crosshair.set_anchors_preset(Control.PRESET_CENTER)
	_crosshair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_crosshair)
	for rect_args in [
		[Vector2(-13, -1.5), Vector2(8, 3)],
		[Vector2(5, -1.5), Vector2(8, 3)],
		[Vector2(-1.5, -13), Vector2(3, 8)],
		[Vector2(-1.5, 5), Vector2(3, 8)],
	]:
		var cr := ColorRect.new()
		cr.position = rect_args[0]
		cr.size = rect_args[1]
		cr.color = Color(1.0, 1.0, 1.0, 0.92)
		cr.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_crosshair.add_child(cr)

	_hitmarker = Label.new()
	_hitmarker.text = "✕"
	_hitmarker.add_theme_font_size_override("font_size", 30)
	_hitmarker.position = Vector2(-12, -22)
	_hitmarker.visible = false
	_crosshair.add_child(_hitmarker)

	# Action Progress (Reloading / Using Medkit)
	_action_prog_panel = PanelContainer.new()
	_action_prog_panel.set_anchors_preset(Control.PRESET_CENTER)
	_action_prog_panel.position = Vector2(-105, 58)
	_action_prog_panel.custom_minimum_size = Vector2(210, 44)
	_action_prog_panel.visible = false
	_root.add_child(_action_prog_panel)
	var apv := VBoxContainer.new()
	_action_prog_panel.add_child(apv)
	_action_prog_lbl = Label.new()
	_action_prog_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_action_prog_lbl.add_theme_font_size_override("font_size", 13)
	apv.add_child(_action_prog_lbl)
	_action_prog_bar = ProgressBar.new()
	_action_prog_bar.max_value = 100.0
	apv.add_child(_action_prog_bar)

	# Eliminated Redeploy Countdown Banner
	_elim_banner = PanelContainer.new()
	_elim_banner.set_anchors_preset(Control.PRESET_CENTER)
	_elim_banner.position = Vector2(-240, -60)
	_elim_banner.custom_minimum_size = Vector2(480, 100)
	_elim_banner.visible = false
	_root.add_child(_elim_banner)
	_elim_lbl = Label.new()
	_elim_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_elim_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_elim_lbl.add_theme_font_size_override("font_size", 20)
	_elim_lbl.add_theme_color_override("font_color", Color(1.0, 0.4, 0.35))
	_elim_banner.add_child(_elim_lbl)


func _build_top_bar() -> void:
	var top_panel := PanelContainer.new()
	top_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	top_panel.position = Vector2(-240, 10)
	top_panel.custom_minimum_size = Vector2(480, 52)
	_root.add_child(top_panel)

	var hb := HBoxContainer.new()
	top_panel.add_child(hb)

	_compass_lbl = Label.new()
	_compass_lbl.text = "N  0°"
	_compass_lbl.custom_minimum_size = Vector2(88, 24)
	_compass_lbl.add_theme_color_override("font_color", Color(1.0, 0.85, 0.25))
	hb.add_child(_compass_lbl)

	_zone_lbl = Label.new()
	_zone_lbl.text = "SRI LANKA"
	_zone_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_zone_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hb.add_child(_zone_lbl)

	_kills_lbl = Label.new()
	_kills_lbl.text = "KILLS: 0"
	_kills_lbl.add_theme_color_override("font_color", Color(0.98, 0.45, 0.35))
	hb.add_child(_kills_lbl)

	_alert_lbl = Label.new()
	_alert_lbl.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_alert_lbl.position = Vector2(-280, 68)
	_alert_lbl.custom_minimum_size = Vector2(560, 32)
	_alert_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_alert_lbl.add_theme_font_size_override("font_size", 18)
	_alert_lbl.add_theme_color_override("font_color", Color(1.0, 0.85, 0.25))
	_alert_lbl.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	_alert_lbl.add_theme_constant_override("outline_size", 4)
	_root.add_child(_alert_lbl)

	var tr_box := HBoxContainer.new()
	tr_box.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	tr_box.position = Vector2(-330, 12)
	tr_box.custom_minimum_size = Vector2(316, 40)
	_root.add_child(tr_box)
	_protected_rects.append(tr_box)

	_fps_lbl = Label.new()
	_fps_lbl.text = "60 FPS"
	_fps_lbl.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	_fps_lbl.add_theme_constant_override("outline_size", 4)
	_fps_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tr_box.add_child(_fps_lbl)

	var report_btn := Button.new()
	report_btn.text = "⚑"
	report_btn.pressed.connect(_open_report_popup)
	tr_box.add_child(report_btn)

	var set_btn := Button.new()
	set_btn.text = "⚙"
	set_btn.pressed.connect(func():
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_mouse_captured = false
		var sm := CanvasLayer.new()
		sm.set_script(load("res://scripts/ui/SettingsModal.gd"))
		get_tree().current_scene.add_child(sm)
	)
	tr_box.add_child(set_btn)

	var exit_btn := Button.new()
	exit_btn.text = "LOBBY"
	exit_btn.pressed.connect(func():
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		AudioManager.stop_all_loops()
		NetworkManager.stop_network()
		get_tree().change_scene_to_file("res://scenes/Main.tscn")
	)
	tr_box.add_child(exit_btn)

	_kill_feed_box = VBoxContainer.new()
	_kill_feed_box.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_kill_feed_box.position = Vector2(-340, 60)
	_kill_feed_box.custom_minimum_size = Vector2(326, 140)
	_kill_feed_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_kill_feed_box)


func _build_minimap_and_full_map() -> void:
	var mm_panel := PanelContainer.new()
	mm_panel.position = Vector2(14, 12)
	mm_panel.custom_minimum_size = Vector2(138, 198)
	_root.add_child(mm_panel)
	_protected_rects.append(mm_panel)

	var clip := Control.new()
	clip.clip_contents = true
	clip.custom_minimum_size = Vector2(122, 182)
	clip.mouse_filter = Control.MOUSE_FILTER_STOP
	clip.gui_input.connect(func(ev: InputEvent):
		if (ev is InputEventScreenTouch and ev.pressed) or (ev is InputEventMouseButton and ev.pressed):
			_full_map_modal.visible = not _full_map_modal.visible
	)
	mm_panel.add_child(clip)

	_minimap_tex = TextureRect.new()
	_minimap_tex.texture = load("res://assets/data/srilanka_minimap.png")
	_minimap_tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_minimap_tex.stretch_mode = TextureRect.STRETCH_SCALE
	_minimap_tex.size = Vector2(122, 182)
	_minimap_tex.mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip.add_child(_minimap_tex)

	var my_uv := SriLankaGeo.world_to_uv(GameConfig.my_location_x, GameConfig.my_location_z)
	var my_dot := ColorRect.new()
	my_dot.color = Color(0.2, 0.95, 0.35)
	my_dot.size = Vector2(7, 7)
	my_dot.position = Vector2(my_uv.x * 122.0 - 3.5, my_uv.y * 182.0 - 3.5)
	clip.add_child(my_dot)

	_minimap_plane_dot = ColorRect.new()
	_minimap_plane_dot.color = Color(1.0, 0.85, 0.15)
	_minimap_plane_dot.size = Vector2(8, 8)
	clip.add_child(_minimap_plane_dot)

	_minimap_marker = ColorRect.new()
	_minimap_marker.color = Color(1.0, 0.2, 0.2)
	_minimap_marker.size = Vector2(8, 8)
	clip.add_child(_minimap_marker)

	# Fullscreen Tactical Sri Lanka War Map (Tap minimap to toggle!)
	_full_map_modal = PanelContainer.new()
	_full_map_modal.set_anchors_preset(Control.PRESET_CENTER)
	_full_map_modal.position = Vector2(-240, -310)
	_full_map_modal.custom_minimum_size = Vector2(480, 620)
	_full_map_modal.visible = false
	_root.add_child(_full_map_modal)

	var fvb := VBoxContainer.new()
	_full_map_modal.add_child(fvb)
	var fhdr := HBoxContainer.new()
	fvb.add_child(fhdr)
	var ftl := Label.new()
	ftl.text = "SRI LANKA 9-PROVINCE TACTICAL MAP"
	ftl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	fhdr.add_child(ftl)
	var fclose := Button.new()
	fclose.text = "✕"
	fclose.pressed.connect(func(): _full_map_modal.visible = false)
	fhdr.add_child(fclose)

	var fm_wrap := Control.new()
	fm_wrap.custom_minimum_size = Vector2(450, 540)
	fvb.add_child(fm_wrap)
	var fm_img := TextureRect.new()
	fm_img.texture = load("res://assets/data/srilanka_warmap.png")
	fm_img.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	fm_img.stretch_mode = TextureRect.STRETCH_SCALE
	fm_img.size = Vector2(360, 540)
	fm_img.position = Vector2(45, 0)
	fm_wrap.add_child(fm_img)

	_full_map_player_pin = ColorRect.new()
	_full_map_player_pin.color = Color(1.0, 0.2, 0.2)
	_full_map_player_pin.size = Vector2(12, 12)
	fm_img.add_child(_full_map_player_pin)

	_capture_panel = PanelContainer.new()
	_capture_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_capture_panel.position = Vector2(-140, 106)
	_capture_panel.custom_minimum_size = Vector2(280, 54)
	_capture_panel.visible = false
	_root.add_child(_capture_panel)
	var cv := VBoxContainer.new()
	_capture_panel.add_child(cv)
	_capture_lbl = Label.new()
	_capture_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cv.add_child(_capture_lbl)
	_capture_bar = ProgressBar.new()
	_capture_bar.max_value = 100.0
	cv.add_child(_capture_bar)


func _build_bottom_bars() -> void:
	var bc := PanelContainer.new()
	bc.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	bc.position = Vector2(-245, -118)
	bc.custom_minimum_size = Vector2(490, 108)
	_root.add_child(bc)
	_protected_rects.append(bc)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 4)
	bc.add_child(vb)

	var stat_row := HBoxContainer.new()
	vb.add_child(stat_row)
	_hp_bar = ProgressBar.new()
	_hp_bar.max_value = 100.0
	_hp_bar.value = 100.0
	_hp_bar.modulate = Color(0.25, 0.92, 0.35)
	_hp_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stat_row.add_child(_hp_bar)

	_armor_bar = ProgressBar.new()
	_armor_bar.max_value = 100.0
	_armor_bar.value = 50.0
	_armor_bar.modulate = Color(0.30, 0.72, 1.0)
	_armor_bar.custom_minimum_size = Vector2(105, 20)
	stat_row.add_child(_armor_bar)

	_ammo_lbl = Label.new()
	_ammo_lbl.text = "30 / 120"
	_ammo_lbl.custom_minimum_size = Vector2(108, 20)
	_ammo_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	stat_row.add_child(_ammo_lbl)

	var w_row := HBoxContainer.new()
	w_row.add_theme_constant_override("separation", 5)
	vb.add_child(w_row)
	var w_defs := [
		["T-56", "res://assets/ui/icon_t56.png"],
		["MP5", "res://assets/ui/icon_mp5.png"],
		["AWM", "res://assets/ui/icon_awm.png"],
		["9mm", "res://assets/ui/icon_pistol.png"],
	]
	for i in range(4):
		var wb := Button.new()
		wb.text = w_defs[i][0]
		wb.icon = load(w_defs[i][1])
		wb.expand_icon = true
		wb.custom_minimum_size = Vector2(82, 46)
		wb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var idx := i
		wb.pressed.connect(func():
			if player:
				player.select_weapon(idx)
		)
		w_row.add_child(wb)
		_weapon_btns.append(wb)

	var heal_btn := Button.new()
	heal_btn.icon = load("res://assets/ui/icon_medkit.png")
	heal_btn.expand_icon = true
	heal_btn.custom_minimum_size = Vector2(48, 46)
	heal_btn.pressed.connect(func():
		if player:
			player.use_medkit()
	)
	w_row.add_child(heal_btn)

	var nade_btn := Button.new()
	nade_btn.icon = load("res://assets/ui/icon_grenade.png")
	nade_btn.expand_icon = true
	nade_btn.custom_minimum_size = Vector2(48, 46)
	nade_btn.pressed.connect(func():
		if player:
			player.throw_grenade()
	)
	w_row.add_child(nade_btn)


func _build_touch_controls() -> void:
	# Floating Left Virtual Joystick Base
	_joy_base = ColorRect.new()
	_joy_base.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_joy_base.position = Vector2(48, -184)
	_joy_base.size = Vector2(128, 128)
	_joy_base.color = Color(1, 1, 1, 0.14)
	_joy_base.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_joy_base)

	_joy_knob = ColorRect.new()
	_joy_knob.position = Vector2(42, 42)
	_joy_knob.size = Vector2(44, 44)
	_joy_knob.color = Color(0.98, 0.80, 0.22, 0.85)
	_joy_knob.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_joy_base.add_child(_joy_knob)

	# Right Fire Pad (supports Aim-While-Firing drag via global _input ScreenTouch!)
	_fire_pad = TextureRect.new()
	_fire_pad.texture = load("res://assets/ui/icon_fire.png")
	_fire_pad.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_fire_pad.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_fire_pad.size = Vector2(96, 96)
	_fire_pad.mouse_filter = Control.MOUSE_FILTER_STOP
	_fire_pad.gui_input.connect(func(ev: InputEvent):
		if player and not DisplayServer.is_touchscreen_available() and ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
			player.touch_firing = ev.pressed
	)
	_root.add_child(_fire_pad)
	_on_foot_group.append(_fire_pad)
	_protected_rects.append(_fire_pad)

	# Optional Left Fire Button
	_left_fire_btn = TextureRect.new()
	_left_fire_btn.texture = load("res://assets/ui/icon_fire.png")
	_left_fire_btn.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_left_fire_btn.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_left_fire_btn.size = Vector2(76, 76)
	_left_fire_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	_left_fire_btn.gui_input.connect(func(ev: InputEvent):
		if player and not DisplayServer.is_touchscreen_available() and ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
			player.touch_firing = ev.pressed
	)
	_root.add_child(_left_fire_btn)
	_on_foot_group.append(_left_fire_btn)
	_protected_rects.append(_left_fire_btn)

	_scope_btn = _make_icon_btn("res://assets/ui/icon_scope.png", Control.PRESET_BOTTOM_RIGHT, Vector2(78, 70), func():
		if player: player.is_ads = not player.is_ads
	)
	_jump_btn = _make_icon_btn("res://assets/ui/icon_jump.png", Control.PRESET_BOTTOM_RIGHT, Vector2(76, 66), func():
		if player: player.request_jump()
	)
	_crouch_btn = _make_icon_btn("res://assets/ui/icon_crouch.png", Control.PRESET_BOTTOM_RIGHT, Vector2(76, 56), func():
		if player: player.is_crouched = not player.is_crouched
	)
	_reload_btn = _make_icon_btn("res://assets/ui/icon_reload.png", Control.PRESET_BOTTOM_RIGHT, Vector2(76, 58), func():
		if player: player.start_reload()
	)
	_sprint_btn = _make_icon_btn("res://assets/ui/icon_sprint.png", Control.PRESET_BOTTOM_LEFT, Vector2(70, 56), func():
		if player: player.is_sprinting = not player.is_sprinting
	)
	_on_foot_group.append_array([_scope_btn, _jump_btn, _crouch_btn, _reload_btn, _sprint_btn])

	# Plane Jump & Parachute Action Buttons
	_jump_plane_btn = Button.new()
	_jump_plane_btn.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_jump_plane_btn.position = Vector2(-140, -210)
	_jump_plane_btn.custom_minimum_size = Vector2(280, 62)
	_jump_plane_btn.icon = load("res://assets/ui/icon_parachute.png")
	_jump_plane_btn.expand_icon = true
	_jump_plane_btn.text = Localization.tr_key("jump_plane")
	_jump_plane_btn.modulate = Color(1.0, 0.82, 0.2)
	_jump_plane_btn.visible = false
	_jump_plane_btn.pressed.connect(func():
		if player: player.jump_from_plane()
	)
	_root.add_child(_jump_plane_btn)
	_protected_rects.append(_jump_plane_btn)

	_para_btn = Button.new()
	_para_btn.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_para_btn.position = Vector2(-130, -210)
	_para_btn.custom_minimum_size = Vector2(260, 58)
	_para_btn.icon = load("res://assets/ui/icon_parachute.png")
	_para_btn.expand_icon = true
	_para_btn.text = Localization.tr_key("open_parachute")
	_para_btn.visible = false
	_para_btn.pressed.connect(func():
		if player: player.open_parachute()
	)
	_root.add_child(_para_btn)
	_protected_rects.append(_para_btn)

	_veh_btn = Button.new()
	_veh_btn.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	_veh_btn.position = Vector2(-210, -24)
	_veh_btn.custom_minimum_size = Vector2(180, 52)
	_veh_btn.icon = load("res://assets/ui/icon_vehicle.png")
	_veh_btn.expand_icon = true
	_veh_btn.text = Localization.tr_key("enter_vehicle")
	_veh_btn.visible = false
	_veh_btn.pressed.connect(func():
		if player: player.toggle_vehicle()
	)
	_root.add_child(_veh_btn)
	_protected_rects.append(_veh_btn)

	_pickup_btn = Button.new()
	_pickup_btn.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	_pickup_btn.position = Vector2(-210, -86)
	_pickup_btn.custom_minimum_size = Vector2(180, 46)
	_pickup_btn.text = "PICKUP LOOT"
	_pickup_btn.visible = false
	_pickup_btn.pressed.connect(func():
		if player: player.try_manual_pickup()
	)
	_root.add_child(_pickup_btn)
	_protected_rects.append(_pickup_btn)


func _make_icon_btn(icon_path: String, anchor: int, sz: Vector2, cb: Callable) -> TextureButton:
	var b := TextureButton.new()
	b.texture_normal = load(icon_path)
	b.ignore_texture_size = true
	b.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
	b.set_anchors_preset(anchor)
	b.size = sz
	var bg := Panel.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bg.show_behind_parent = true
	bg.modulate = Color(1, 1, 1, 0.72)
	b.add_child(bg)
	b.pressed.connect(cb)
	_root.add_child(b)
	_protected_rects.append(b)
	return b


func _build_vehicle_controls() -> void:
	_veh_controls = Control.new()
	_veh_controls.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veh_controls.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veh_controls.visible = false
	_root.add_child(_veh_controls)

	_veh_speed_lbl = Label.new()
	_veh_speed_lbl.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_veh_speed_lbl.position = Vector2(-90, -155)
	_veh_speed_lbl.custom_minimum_size = Vector2(180, 32)
	_veh_speed_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_veh_speed_lbl.add_theme_font_size_override("font_size", 22)
	_veh_speed_lbl.add_theme_color_override("font_color", Color(1.0, 0.85, 0.25))
	_veh_controls.add_child(_veh_speed_lbl)

	# Left Steer Buttons
	var left_b := Button.new()
	left_b.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	left_b.position = Vector2(30, -130)
	left_b.size = Vector2(96, 86)
	left_b.text = "◀ LEFT"
	left_b.button_down.connect(func(): if player: player.veh_steer = -1.0)
	left_b.button_up.connect(func(): if player: player.veh_steer = 0.0)
	_veh_controls.add_child(left_b)

	var right_b := Button.new()
	right_b.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	right_b.position = Vector2(138, -130)
	right_b.size = Vector2(96, 86)
	right_b.text = "RIGHT ▶"
	right_b.button_down.connect(func(): if player: player.veh_steer = 1.0)
	right_b.button_up.connect(func(): if player: player.veh_steer = 0.0)
	_veh_controls.add_child(right_b)

	# Right Gas / Brake / Horn
	var gas_b := Button.new()
	gas_b.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	gas_b.position = Vector2(-120, -150)
	gas_b.size = Vector2(96, 110)
	gas_b.text = "▲\nGAS"
	gas_b.modulate = Color(0.55, 1.0, 0.65)
	gas_b.button_down.connect(func(): if player: player.veh_throttle = 1.0)
	gas_b.button_up.connect(func(): if player: player.veh_throttle = 0.0)
	_veh_controls.add_child(gas_b)

	var rev_b := Button.new()
	rev_b.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	rev_b.position = Vector2(-230, -116)
	rev_b.size = Vector2(94, 76)
	rev_b.text = "▼\nREV"
	rev_b.modulate = Color(1.0, 0.5, 0.45)
	rev_b.button_down.connect(func(): if player: player.veh_throttle = -0.8)
	rev_b.button_up.connect(func(): if player: player.veh_throttle = 0.0)
	_veh_controls.add_child(rev_b)

	var horn_b := Button.new()
	horn_b.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	horn_b.position = Vector2(-210, 40)
	horn_b.size = Vector2(180, 48)
	horn_b.text = "📣 " + Localization.tr_key("horn")
	horn_b.pressed.connect(func():
		if player and is_instance_valid(player.current_vehicle):
			player.current_vehicle.honk_horn()
	)
	_veh_controls.add_child(horn_b)
	_protected_rects.append_array([left_b, right_b, gas_b, rev_b, horn_b])


func _build_quick_chat() -> void:
	var chat_toggle := Button.new()
	chat_toggle.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	chat_toggle.position = Vector2(16, -242)
	chat_toggle.custom_minimum_size = Vector2(110, 40)
	chat_toggle.text = "CHAT ▾"
	chat_toggle.pressed.connect(func(): _quick_chat_panel.visible = not _quick_chat_panel.visible)
	_root.add_child(chat_toggle)
	_protected_rects.append(chat_toggle)

	_quick_chat_panel = PanelContainer.new()
	_quick_chat_panel.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_quick_chat_panel.position = Vector2(16, -506)
	_quick_chat_panel.custom_minimum_size = Vector2(285, 255)
	_quick_chat_panel.visible = false
	_root.add_child(_quick_chat_panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 4)
	_quick_chat_panel.add_child(vb)
	for qc in Localization.QUICK_CHAT:
		var b := Button.new()
		var txt := str(qc.get(GameConfig.language, qc["en"]))
		b.text = txt
		b.pressed.connect(func():
			NetworkManager.send_quick_chat(txt)
			_quick_chat_panel.visible = false
		)
		vb.add_child(b)


func _apply_custom_hud_layout() -> void:
	var sizes := {
		"fire": Vector2(96, 96),
		"left_fire": Vector2(76, 76),
		"scope": Vector2(78, 70),
		"jump": Vector2(76, 66),
		"crouch": Vector2(76, 56),
		"reload": Vector2(76, 58),
		"sprint": Vector2(70, 56),
	}
	var pairs := [
		["fire", _fire_pad],
		["left_fire", _left_fire_btn],
		["scope", _scope_btn],
		["jump", _jump_btn],
		["crouch", _crouch_btn],
		["reload", _reload_btn],
		["sprint", _sprint_btn],
	]
	var defaults := {
		"fire": {"x": -155.0, "y": -165.0, "s": 1.0},
		"left_fire": {"x": 65.0, "y": -320.0, "s": 0.9},
		"scope": {"x": -145.0, "y": -265.0, "s": 1.0},
		"jump": {"x": -250.0, "y": -148.0, "s": 1.0},
		"crouch": {"x": -250.0, "y": -68.0, "s": 1.0},
		"reload": {"x": -250.0, "y": -228.0, "s": 1.0},
		"sprint": {"x": 182.0, "y": -238.0, "s": 0.9},
	}
	for p in pairs:
		var k: String = p[0]
		var c: Control = p[1]
		if is_instance_valid(c):
			var d: Dictionary = GameConfig.custom_hud.get(k, defaults[k])
			var ox := float(d["x"])
			var oy := float(d["y"])
			var sz: Vector2 = sizes[k]
			c.offset_left = ox
			c.offset_top = oy
			c.offset_right = ox + sz.x
			c.offset_bottom = oy + sz.y
			var sc := float(d.get("s", 1.0))
			c.scale = Vector2(sc, sc)


func _is_over_protected_ui(pos: Vector2) -> bool:
	for c in _protected_rects:
		if is_instance_valid(c) and c.visible and c.get_global_rect().has_point(pos):
			return true
	return false


func _input(event: InputEvent) -> void:
	if not is_instance_valid(player):
		return
	var sw := get_viewport().get_visible_rect().size.x

	if event is InputEventScreenTouch:
		if event.pressed:
			if is_instance_valid(_fire_pad) and _fire_pad.visible and _fire_pad.get_global_rect().has_point(event.position):
				_fire_touch_idx = event.index
				player.touch_firing = true
				return
			if is_instance_valid(_left_fire_btn) and _left_fire_btn.visible and _left_fire_btn.get_global_rect().has_point(event.position):
				_lfire_touch_idx = event.index
				player.touch_firing = true
				return
			if _is_over_protected_ui(event.position):
				return
			if event.position.x < sw * 0.36 and _joy_touch_idx == -1 and player.state != 4:
				_joy_touch_idx = event.index
				_joy_origin = event.position
				_joy_base.global_position = event.position - _joy_base.size * 0.5
			elif event.position.x >= sw * 0.36 and _look_touch_idx == -1:
				_look_touch_idx = event.index
		else:
			if event.index == _fire_touch_idx:
				_fire_touch_idx = -1
				player.touch_firing = (_lfire_touch_idx != -1)
			elif event.index == _lfire_touch_idx:
				_lfire_touch_idx = -1
				player.touch_firing = (_fire_touch_idx != -1)
			elif event.index == _joy_touch_idx:
				_joy_touch_idx = -1
				player.touch_move = Vector2.ZERO
				_joy_base.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
				_joy_base.position = Vector2(48, -184)
				_joy_knob.position = Vector2(42, 42)
			elif event.index == _look_touch_idx:
				_look_touch_idx = -1

	elif event is InputEventScreenDrag:
		if event.index == _fire_touch_idx:
			player.add_look_delta(event.relative.x * 1.4, event.relative.y * 1.4)
		elif event.index == _joy_touch_idx:
			var delta_v: Vector2 = (event.position - _joy_origin) / 52.0
			if delta_v.length() > 1.0:
				delta_v = delta_v.normalized()
			player.touch_move = delta_v
			_joy_knob.position = Vector2(42, 42) + delta_v * 34.0
		elif event.index == _look_touch_idx:
			player.add_look_delta(event.relative.x * 1.4, event.relative.y * 1.4)

	elif event is InputEventMouseMotion and _mouse_captured:
		player.add_look_delta(event.relative.x, event.relative.y)
	elif event is InputEventMouseButton and not DisplayServer.is_touchscreen_available():
		if not _mouse_captured and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and not _is_over_protected_ui(event.position):
			_mouse_captured = true
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif _mouse_captured:
			if event.button_index == MOUSE_BUTTON_LEFT:
				player.touch_firing = event.pressed
			elif event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
				player.is_ads = not player.is_ads
	elif event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_1: player.select_weapon(0)
			KEY_2: player.select_weapon(1)
			KEY_3: player.select_weapon(2)
			KEY_4: player.select_weapon(3)
			KEY_R: player.start_reload()
			KEY_E: player.toggle_vehicle()
			KEY_F: player.try_manual_pickup()
			KEY_H:
				if is_instance_valid(player.current_vehicle):
					player.current_vehicle.honk_horn()
			KEY_SPACE: player.request_jump()
			KEY_TAB:
				_mouse_captured = not _mouse_captured
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if _mouse_captured else Input.MOUSE_MODE_VISIBLE


func _process(delta: float) -> void:
	if _dmg_flash and _dmg_flash.color.a > 0.0:
		_dmg_flash.color.a = maxf(0.0, _dmg_flash.color.a - delta * 1.6)
	_fps_lbl.text = "%d FPS" % Engine.get_frames_per_second()

	if is_instance_valid(player) and is_instance_valid(terrain_builder):
		var show_cap := false
		for op in terrain_builder.outpost_nodes.values():
			if is_instance_valid(op) and op.global_position.distance_to(player.global_position) < 16.0:
				show_cap = true
				_capture_lbl.text = "%s (%s)" % [op.outpost_name, SriLankaGeo.get_province_display_name(op.owner_province)]
				_capture_bar.value = op.capture_progress * 100.0
				break
		_capture_panel.visible = show_cap

		# Manual pickup prompt when auto-pickup is off
		var near_pk := false
		if not GameConfig.auto_pickup and player.state == 3:
			for pk in get_tree().get_nodes_in_group("loot_pickups"):
				if is_instance_valid(pk) and pk.visible and pk.global_position.distance_to(player.global_position) < 3.5:
					near_pk = true
					break
		_pickup_btn.visible = near_pk


func _on_hud_updated(data: Dictionary) -> void:
	if data.has("hit_event"):
		_hitmarker.visible = true
		_hitmarker.modulate = Color(1.0, 0.22, 0.22) if bool(data.get("is_headshot", false)) else Color(1.0, 1.0, 1.0)
		get_tree().create_timer(0.16).timeout.connect(func():
			if is_instance_valid(_hitmarker): _hitmarker.visible = false
		)
		return
	if data.has("damaged"):
		_dmg_flash.color.a = 0.42
		return

	_hp_bar.value = float(data.get("hp", 100.0))
	_armor_bar.value = float(data.get("armor", 0.0))
	_kills_lbl.text = "KILLS: %d" % int(data.get("kills", 0))
	if is_instance_valid(player) and player.reload_timer > 0.0:
		_ammo_lbl.text = "RELOADING..."
		_ammo_lbl.add_theme_color_override("font_color", Color(1.0, 0.78, 0.22))
	else:
		_ammo_lbl.text = "%d / %d" % [int(data.get("ammo_mag", 0)), int(data.get("ammo_res", 0))]
		_ammo_lbl.remove_theme_color_override("font_color")

	var w_idx := int(data.get("weapon_idx", 0))
	for i in range(_weapon_btns.size()):
		_weapon_btns[i].modulate = Color(1.0, 0.85, 0.25) if i == w_idx else Color(1, 1, 1)

	var st := int(data.get("state", 3))
	var in_veh := (st == 4)
	var on_foot := (st == 3)
	for c in _on_foot_group:
		if is_instance_valid(c):
			c.visible = on_foot
	if is_instance_valid(_left_fire_btn):
		var lf := GameConfig.left_fire_mode
		_left_fire_btn.visible = on_foot and (lf == 2 or (lf == 1 and bool(data.get("is_ads", false))))
	_veh_controls.visible = in_veh
	_veh_speed_lbl.text = "%d km/h" % int(data.get("veh_speed", 0))

	_jump_plane_btn.visible = (st == 0)
	_para_btn.visible = (st == 1)
	_scope_overlay.visible = (on_foot and bool(data.get("is_ads", false)) and w_idx == 2)
	_veh_btn.visible = (in_veh or bool(data.get("near_vehicle", false)))
	_veh_btn.text = Localization.tr_key("exit_vehicle" if in_veh else "enter_vehicle")

	if bool(data.get("reloading", false)):
		_action_prog_panel.visible = true
		_action_prog_lbl.text = "RELOADING..."
		_action_prog_bar.value = float(data.get("reload_pct", 0.0)) * 100.0
	elif bool(data.get("healing", false)):
		_action_prog_panel.visible = true
		_action_prog_lbl.text = "USING MEDKIT..."
		_action_prog_bar.value = float(data.get("heal_pct", 0.0)) * 100.0
	else:
		_action_prog_panel.visible = false

	var pos: Vector3 = data.get("pos", Vector3.ZERO)
	var yaw := float(data.get("yaw", 0.0))
	var deg := posmod(int(round(-rad_to_deg(yaw))), 360)
	var dirs := ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
	_compass_lbl.text = "%s %d°" % [dirs[int(round(deg / 45.0)) % 8], deg]

	var pid := SriLankaGeo.get_province_id_at(pos.x, pos.z)
	var nlm := SriLankaGeo.get_nearest_landmark(pos.x, pos.z)
	_zone_lbl.text = ("%s • %s" % [SriLankaGeo.get_landmark_display_name(nlm), pid.to_upper()]) if not nlm.is_empty() else pid.to_upper()

	var uv := SriLankaGeo.world_to_uv(pos.x, pos.z)
	_minimap_marker.position = Vector2(clampf(uv.x, 0.0, 1.0) * 122.0 - 4.0, clampf(uv.y, 0.0, 1.0) * 182.0 - 4.0)
	_full_map_player_pin.position = Vector2(clampf(uv.x, 0.0, 1.0) * 360.0 - 6.0, clampf(uv.y, 0.0, 1.0) * 540.0 - 6.0)
	if is_instance_valid(player) and is_instance_valid(player.plane_node):
		var puv := SriLankaGeo.world_to_uv(player.plane_node.global_position.x, player.plane_node.global_position.z)
		_minimap_plane_dot.position = Vector2(clampf(puv.x, 0.0, 1.0) * 122.0 - 4.0, clampf(puv.y, 0.0, 1.0) * 182.0 - 4.0)


func _on_damage_popup(world_pos: Vector3, amount: int, is_headshot: bool) -> void:
	var cam := get_viewport().get_camera_3d()
	if not cam or cam.is_position_behind(world_pos):
		return
	var sp := cam.unproject_position(world_pos)
	var lbl := Label.new()
	lbl.text = ("%d HEADSHOT!" % amount) if is_headshot else str(amount)
	lbl.position = sp - Vector2(30, 20)
	lbl.add_theme_font_size_override("font_size", 22 if is_headshot else 17)
	lbl.add_theme_color_override("font_color", Color(1.0, 0.25, 0.2) if is_headshot else Color(1.0, 0.92, 0.35))
	lbl.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	lbl.add_theme_constant_override("outline_size", 4)
	_root.add_child(lbl)
	var tw := get_tree().create_tween()
	tw.tween_property(lbl, "position:y", lbl.position.y - 45.0, 0.65)
	tw.parallel().tween_property(lbl, "modulate:a", 0.0, 0.65)
	tw.tween_callback(lbl.queue_free)


func _on_player_eliminated(killer_name: String, secs: float) -> void:
	_elim_banner.visible = true
	_elim_lbl.text = "ELIMINATED BY %s\nRedeploying at My Location in %ds..." % [killer_name, int(secs)]
	get_tree().create_timer(secs).timeout.connect(func():
		if is_instance_valid(_elim_banner):
			_elim_banner.visible = false
	)


func _on_kill_feed(kname: String, kprov: String, vname: String, vprov: String, weapon: String, is_vend: bool) -> void:
	var l := Label.new()
	var tag := " [VENGEANCE 1.5x!]" if is_vend else ""
	l.text = "%s (%s) ▸ %s (%s) [%s]%s" % [kname, kprov.substr(0, 3).to_upper(), vname, vprov.substr(0, 3).to_upper(), weapon, tag]
	l.add_theme_font_size_override("font_size", 13)
	l.add_theme_color_override("font_color", Color(1.0, 0.85, 0.3) if is_vend else Color(0.95, 0.95, 0.98))
	_kill_feed_box.add_child(l)
	while _kill_feed_box.get_child_count() > 5:
		_kill_feed_box.get_child(0).queue_free()
	get_tree().create_timer(6.0).timeout.connect(func():
		if is_instance_valid(l): l.queue_free()
	)


func _on_quick_chat(sender: String, prov: String, msg: String) -> void:
	_alert_lbl.text = "[%s | %s]: %s" % [sender, prov.to_upper(), msg]
	AudioManager.play_sfx("ui_click", 0.5)


func _on_raid_alert(att_prov: String, tgt_prov: String) -> void:
	_alert_lbl.text = "%s RAIDING %s! WAREN GAHANNA!" % [att_prov.to_upper(), tgt_prov.to_upper()]
	AudioManager.play_sfx("alert_raid", 0.8)


func _open_report_popup() -> void:
	var dlg := AcceptDialog.new()
	dlg.title = "Report / Mute / Block UGC"
	dlg.dialog_text = "To keep Sri Lanka's 9-Province Championship fair and respectful, enter a callsign to block/report:"
	var le := LineEdit.new()
	le.placeholder_text = "Callsign to Block..."
	dlg.add_child(le)
	dlg.confirmed.connect(func():
		var target := le.text.strip_edges()
		if not target.is_empty():
			GameConfig.blocked_players.append(target)
	)
	_root.add_child(dlg)
	dlg.popup_centered()


func _refresh_labels() -> void:
	_jump_plane_btn.text = Localization.tr_key("jump_plane")
	_para_btn.text = Localization.tr_key("open_parachute")
