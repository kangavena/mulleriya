extends CanvasLayer
## Free Fire style 6-Tab Settings Screen: Basic, Display, Sensitivity (0-200), Controls/Custom HUD, Sound, Network/PDPA.

signal closed

var _tab_buttons: Array[Button] = []
var _content_box: VBoxContainer
var _active_tab: int = 0


func _ready() -> void:
	layer = 40
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.02, 0.04, 0.08, 0.86)
	add_child(bg)

	var panel := PanelContainer.new()
	panel.theme = Localization.ui_theme
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(880, 560)
	panel.position = Vector2(-440, -280)
	add_child(panel)

	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 10)
	panel.add_child(outer)

	# Header
	var header := HBoxContainer.new()
	outer.add_child(header)
	var title := Label.new()
	title.text = "⚙ " + Localization.tr_key("settings")
	title.add_theme_font_size_override("font_size", 24)
	title.add_theme_color_override("font_color", Color(1.0, 0.84, 0.25))
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)

	var close_btn := Button.new()
	close_btn.text = "SAVE & CLOSE ✕"
	close_btn.modulate = Color(0.55, 1.0, 0.65)
	close_btn.pressed.connect(func():
		AudioManager.play_sfx("ui_click", 0.6)
		GameConfig.save_config()
		GameConfig.apply_runtime_settings()
		closed.emit()
		queue_free()
	)
	GameConfig.settings_changed.connect(func():
		if is_instance_valid(self):
			GameConfig.save_config()
	)
	header.add_child(close_btn)

	# Split body: Left Free Fire Tabs + Right Scrollable Settings
	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", 14)
	outer.add_child(body)

	var tab_col := VBoxContainer.new()
	tab_col.custom_minimum_size = Vector2(180, 0)
	tab_col.add_theme_constant_override("separation", 8)
	body.add_child(tab_col)

	var tabs := ["BASIC", "DISPLAY / FPS", "SENSITIVITY", "CONTROLS & HUD", "SOUND", "NETWORK & DATA"]
	for i in range(tabs.size()):
		var b := Button.new()
		b.text = tabs[i]
		b.custom_minimum_size = Vector2(0, 48)
		var idx := i
		b.pressed.connect(func():
			AudioManager.play_sfx("ui_click", 0.5)
			_select_tab(idx)
		)
		tab_col.add_child(b)
		_tab_buttons.append(b)

	var scroll := ScrollContainer.new()
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)

	_content_box = VBoxContainer.new()
	_content_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content_box.add_theme_constant_override("separation", 12)
	scroll.add_child(_content_box)

	_select_tab(0)


func _select_tab(idx: int) -> void:
	_active_tab = idx
	for i in range(_tab_buttons.size()):
		_tab_buttons[i].modulate = Color(1.0, 0.85, 0.25) if i == idx else Color(0.75, 0.78, 0.85)
	for ch in _content_box.get_children():
		ch.queue_free()

	match idx:
		0: _build_basic_tab()
		1: _build_display_tab()
		2: _build_sensitivity_tab()
		3: _build_controls_tab()
		4: _build_sound_tab()
		5: _build_network_tab()


func _row(label_txt: String, ctrl: Control) -> void:
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 16)
	var l := Label.new()
	l.text = label_txt
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(l)
	ctrl.custom_minimum_size.x = 280
	hb.add_child(ctrl)
	_content_box.add_child(hb)


func _build_basic_tab() -> void:
	var lang_opt := OptionButton.new()
	lang_opt.add_item("English", 0)
	lang_opt.add_item("සිංහල (Sinhala)", 1)
	lang_opt.add_item("தமிழ் (Tamil)", 2)
	lang_opt.selected = {"en": 0, "si": 1, "ta": 2}.get(GameConfig.language, 0)
	lang_opt.item_selected.connect(func(i: int): Localization.set_language(["en", "si", "ta"][i]))
	_row("Language / භාෂාව / மொழி", lang_opt)

	var aim_opt := OptionButton.new()
	for s in ["Off (Full Manual)", "Precision Aim", "Default (Full Assist)"]:
		aim_opt.add_item(s)
	aim_opt.selected = GameConfig.aim_assist_mode
	aim_opt.item_selected.connect(func(i: int): GameConfig.aim_assist_mode = i)
	_row("Aim Precision / Assist", aim_opt)

	var lf_opt := OptionButton.new()
	for s in ["Off", "Scope Only", "Always On"]:
		lf_opt.add_item(s)
	lf_opt.selected = GameConfig.left_fire_mode
	lf_opt.item_selected.connect(func(i: int): GameConfig.left_fire_mode = i)
	_row("Left Fire Button", lf_opt)

	var ap := CheckBox.new()
	ap.text = "Auto-Pickup Medkits, Armor & Ammo"
	ap.button_pressed = GameConfig.auto_pickup
	ap.toggled.connect(func(v): GameConfig.auto_pickup = v)
	_row("Auto Pickup", ap)

	var mm := CheckBox.new()
	mm.text = "Rotate Minimap With Camera"
	mm.button_pressed = GameConfig.minimap_rotate
	mm.toggled.connect(func(v): GameConfig.minimap_rotate = v)
	_row("Minimap Mode", mm)


func _build_display_tab() -> void:
	var q_opt := OptionButton.new()
	for q in ["Smooth (Max FPS / 2GB RAM)", "Standard (Recommended 60 FPS)", "Ultra (Shadows On)", "Max (Full Distance + Shadows)"]:
		q_opt.add_item(q)
	q_opt.selected = GameConfig.graphics_quality
	q_opt.item_selected.connect(func(i: int):
		GameConfig.apply_quality_preset(i)
		_select_tab(1)
	)
	_row("Graphics Quality Preset", q_opt)

	var fps_opt := OptionButton.new()
	fps_opt.add_item("Normal (30 FPS Battery Saver)")
	fps_opt.add_item("High (60 FPS Competitive)")
	fps_opt.selected = 1 if GameConfig.fps_limit >= 60 else 0
	fps_opt.item_selected.connect(func(i: int):
		GameConfig.fps_limit = 60 if i == 1 else 30
		GameConfig.apply_runtime_settings()
	)
	_row("High FPS Mode", fps_opt)

	var sc_slider := HSlider.new()
	sc_slider.min_value = 0.65
	sc_slider.max_value = 1.00
	sc_slider.step = 0.05
	sc_slider.value = GameConfig.render_scale
	sc_slider.value_changed.connect(func(v: float):
		GameConfig.render_scale = v
		GameConfig.apply_runtime_settings()
	)
	_row("3D Resolution Scale (%d%%)" % int(GameConfig.render_scale * 100), sc_slider)

	var sh_cb := CheckBox.new()
	sh_cb.text = "Real-Time Sun Shadows"
	sh_cb.button_pressed = GameConfig.shadows_enabled
	sh_cb.toggled.connect(func(v):
		GameConfig.shadows_enabled = v
		GameConfig.apply_runtime_settings()
	)
	_row("Shadows", sh_cb)

	var rn_cb := CheckBox.new()
	rn_cb.text = "Monsoon Rain Effects"
	rn_cb.button_pressed = GameConfig.rain_enabled
	rn_cb.toggled.connect(func(v): GameConfig.rain_enabled = v)
	_row("Weather Effects", rn_cb)


func _build_sensitivity_tab() -> void:
	_sens_slider("General Camera Sensitivity", GameConfig.sens_general, func(v): GameConfig.sens_general = v)
	_sens_slider("Red Dot / Iron Sight", GameConfig.sens_red_dot, func(v): GameConfig.sens_red_dot = v)
	_sens_slider("4x AWM Sniper Scope", GameConfig.sens_awm_scope, func(v): GameConfig.sens_awm_scope = v)
	_sens_slider("Free Look / Parachute", GameConfig.sens_free_look, func(v): GameConfig.sens_free_look = v)

	var inv := CheckBox.new()
	inv.text = "Invert Vertical Look"
	inv.button_pressed = GameConfig.invert_y
	inv.toggled.connect(func(v): GameConfig.invert_y = v)
	_row("Invert Y-Axis", inv)

	var gyro := OptionButton.new()
	for g in ["Off", "Scope Only", "Always On"]:
		gyro.add_item(g)
	gyro.selected = GameConfig.gyro_mode
	gyro.item_selected.connect(func(i: int): GameConfig.gyro_mode = i)
	_row("Android Gyroscope Aim", gyro)


func _sens_slider(lbl_name: String, init_v: float, cb: Callable) -> void:
	var hb := HBoxContainer.new()
	var s := HSlider.new()
	s.min_value = 10.0
	s.max_value = 200.0
	s.step = 5.0
	s.value = init_v
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var val_lbl := Label.new()
	val_lbl.text = str(int(init_v))
	val_lbl.custom_minimum_size = Vector2(44, 24)
	s.value_changed.connect(func(v: float):
		val_lbl.text = str(int(v))
		cb.call(v)
	)
	hb.add_child(s)
	hb.add_child(val_lbl)
	_row(lbl_name, hb)


func _build_controls_tab() -> void:
	var pre := OptionButton.new()
	pre.add_item("Default 2-Thumb Layout")
	pre.add_item("3-Finger Claw Layout")
	pre.selected = GameConfig.control_preset
	pre.item_selected.connect(func(i: int):
		GameConfig.control_preset = i
		GameConfig.reset_hud_defaults()
	)
	_row("Touch Preset", pre)

	var vctrl := OptionButton.new()
	vctrl.add_item("2-Handed Pedals + Steer (Recommended)")
	vctrl.add_item("Single Joystick Drive")
	vctrl.selected = GameConfig.vehicle_ctrl_mode
	vctrl.item_selected.connect(func(i: int): GameConfig.vehicle_ctrl_mode = i)
	_row("Vehicle Driving Controls", vctrl)

	var hud_btn := Button.new()
	hud_btn.text = "🎛 OPEN CUSTOM HUD EDITOR (Drag & Resize)"
	hud_btn.custom_minimum_size = Vector2(0, 50)
	hud_btn.modulate = Color(1.0, 0.85, 0.25)
	hud_btn.pressed.connect(func():
		var ed := CanvasLayer.new()
		ed.set_script(load("res://scripts/ui/CustomHUDModal.gd"))
		get_tree().current_scene.add_child(ed)
	)
	_content_box.add_child(hud_btn)


func _build_sound_tab() -> void:
	_vol_slider("Master Volume", GameConfig.master_vol, func(v): GameConfig.master_vol = v; GameConfig.apply_runtime_settings())
	_vol_slider("Weapons & SFX Volume", GameConfig.sfx_vol, func(v): GameConfig.sfx_vol = v)
	_vol_slider("Tropical Ocean & Wind", GameConfig.ambience_vol, func(v): GameConfig.ambience_vol = v)
	_vol_slider("Radio & Quick-Chat", GameConfig.voice_vol, func(v): GameConfig.voice_vol = v)


func _vol_slider(lbl_name: String, init_v: float, cb: Callable) -> void:
	var s := HSlider.new()
	s.min_value = 0.0
	s.max_value = 1.0
	s.step = 0.05
	s.value = init_v
	s.value_changed.connect(cb)
	_row(lbl_name, s)


func _build_network_tab() -> void:
	var ip_edit := LineEdit.new()
	ip_edit.text = GameConfig.vps_host
	ip_edit.text_changed.connect(func(t): GameConfig.vps_host = t.strip_edges())
	_row("VPS Server IP", ip_edit)

	var port_edit := LineEdit.new()
	port_edit.text = str(GameConfig.vps_udp_port)
	port_edit.text_changed.connect(func(t): GameConfig.vps_udp_port = maxi(1024, int(t)))
	_row("VPS UDP Port", port_edit)

	var del_btn := Button.new()
	del_btn.text = "Delete Account & Reset Local Data (PDPA LK)"
	del_btn.modulate = Color(1.0, 0.55, 0.55)
	del_btn.pressed.connect(func():
		GameConfig.reset_account_data()
		del_btn.text = "✓ Account & Local Settings Reset!"
	)
	_row("Privacy & Erasure", del_btn)
