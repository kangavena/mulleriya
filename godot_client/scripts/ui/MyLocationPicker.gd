extends CanvasLayer
## Interactive Sri Lanka Map Pin Picker for "My Location" home spawn setup inside your Home Province.

signal location_saved

var _map_rect: TextureRect
var _pin_marker: ColorRect
var _coord_lbl: Label
var _selected_id: String
var _selected_x: float
var _selected_z: float


func _ready() -> void:
	layer = 35
	_selected_id = GameConfig.my_location_id
	_selected_x = GameConfig.my_location_x
	_selected_z = GameConfig.my_location_z

	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.02, 0.04, 0.08, 0.85)
	add_child(bg)

	var panel := PanelContainer.new()
	panel.theme = Localization.ui_theme
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(820, 560)
	panel.position = Vector2(-410, -280)
	add_child(panel)

	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 18)
	panel.add_child(hb)

	# Left: Clickable Sri Lanka Warmap
	var map_box := Control.new()
	map_box.custom_minimum_size = Vector2(340, 510)
	hb.add_child(map_box)

	_map_rect = TextureRect.new()
	_map_rect.texture = load("res://assets/data/srilanka_warmap.png")
	_map_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_map_rect.stretch_mode = TextureRect.STRETCH_SCALE
	_map_rect.size = Vector2(340, 510)
	_map_rect.mouse_filter = Control.MOUSE_FILTER_STOP
	_map_rect.gui_input.connect(_on_map_click)
	map_box.add_child(_map_rect)

	_pin_marker = ColorRect.new()
	_pin_marker.color = Color(0.2, 1.0, 0.4)
	_pin_marker.size = Vector2(14, 14)
	_pin_marker.mouse_filter = Control.MOUSE_FILTER_IGNORE
	map_box.add_child(_pin_marker)

	# Right: City/Area Preset List for Home Province
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 10)
	hb.add_child(right)

	var title := Label.new()
	title.text = "%s — %s" % [Localization.tr_key("set_my_location"), SriLankaGeo.get_province_display_name(GameConfig.home_province)]
	title.add_theme_font_size_override("font_size", 20)
	title.add_theme_color_override("font_color", Color(1.0, 0.82, 0.25))
	right.add_child(title)

	var hint := Label.new()
	hint.text = "Tap any landmark button OR tap directly on the map inside your Home Province to pin where you spawn ('born') when defending!"
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	right.add_child(hint)

	var lms := SriLankaGeo.get_landmarks_for_province(GameConfig.home_province)
	for lm in lms:
		var b := Button.new()
		b.text = "📍 " + SriLankaGeo.get_landmark_display_name(lm)
		b.pressed.connect(func():
			_selected_id = str(lm["id"])
			_selected_x = float(lm["x"])
			_selected_z = float(lm["z"])
			_update_pin()
			AudioManager.play_sfx("ui_click", 0.6)
		)
		right.add_child(b)

	_coord_lbl = Label.new()
	_coord_lbl.add_theme_color_override("font_color", Color(0.55, 0.95, 0.72))
	right.add_child(_coord_lbl)

	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(spacer)

	var actions := HBoxContainer.new()
	actions.add_theme_constant_override("separation", 12)
	right.add_child(actions)

	var save_btn := Button.new()
	save_btn.text = "✓ SAVE MY LOCATION"
	save_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	save_btn.modulate = Color(0.55, 1.0, 0.65)
	save_btn.pressed.connect(func():
		GameConfig.my_location_id = _selected_id
		GameConfig.my_location_x = _selected_x
		GameConfig.my_location_z = _selected_z
		GameConfig.my_location_spawn_x = _selected_x
		GameConfig.my_location_spawn_z = _selected_z + (22.0 if _selected_id != "custom_pin" else 0.0)
		GameConfig.save_config()
		AudioManager.play_sfx("outpost_capture", 0.6, 1.2)
		location_saved.emit()
		queue_free()
	)
	actions.add_child(save_btn)

	var cancel_btn := Button.new()
	cancel_btn.text = "CANCEL"
	cancel_btn.pressed.connect(queue_free)
	actions.add_child(cancel_btn)

	_update_pin()


func _on_map_click(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var u := clampf(event.position.x / 340.0, 0.0, 1.0)
		var v := clampf(event.position.y / 510.0, 0.0, 1.0)
		var wpos := SriLankaGeo.uv_to_world(u, v)
		var pid := SriLankaGeo.get_province_id_at(wpos.x, wpos.y)
		if pid == GameConfig.home_province:
			_selected_id = "custom_pin"
			_selected_x = wpos.x
			_selected_z = wpos.y
			_update_pin()
			AudioManager.play_sfx("ui_click", 0.6)
		else:
			_coord_lbl.text = "Tap inside your Home Province (%s)!" % GameConfig.home_province.to_upper()


func _update_pin() -> void:
	var uv := SriLankaGeo.world_to_uv(_selected_x, _selected_z)
	_pin_marker.position = Vector2(uv.x * 340.0 - 7.0, uv.y * 510.0 - 7.0)
	_coord_lbl.text = "Pinned: %s (X: %d, Z: %d)" % [_selected_id, int(_selected_x), int(_selected_z)]
