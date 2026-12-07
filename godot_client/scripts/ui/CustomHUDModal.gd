extends CanvasLayer
## Free Fire style Drag-and-Resize Custom HUD Layout Editor.

signal hud_saved

var _handles: Dictionary = {}
var _selected_key: String = "fire"
var _scale_slider: HSlider
var _sel_lbl: Label


func _ready() -> void:
	layer = 50
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.04, 0.08, 0.14, 0.92)
	add_child(bg)

	var title := Label.new()
	title.text = "CUSTOM HUD — Drag any button to move, adjust size below"
	title.set_anchors_preset(Control.PRESET_CENTER_TOP)
	title.position = Vector2(-280, 14)
	title.add_theme_font_size_override("font_size", 18)
	title.add_theme_color_override("font_color", Color(1.0, 0.85, 0.25))
	add_child(title)

	# Bottom Toolbar
	var bar := PanelContainer.new()
	bar.theme = Localization.ui_theme
	bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	bar.position = Vector2(-280, -78)
	bar.custom_minimum_size = Vector2(560, 64)
	add_child(bar)

	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 12)
	bar.add_child(hb)

	_sel_lbl = Label.new()
	_sel_lbl.text = "Selected: FIRE"
	_sel_lbl.custom_minimum_size = Vector2(140, 28)
	hb.add_child(_sel_lbl)

	_scale_slider = HSlider.new()
	_scale_slider.min_value = 0.65
	_scale_slider.max_value = 1.50
	_scale_slider.step = 0.05
	_scale_slider.value = float(GameConfig.custom_hud.get("fire", {}).get("s", 1.0))
	_scale_slider.custom_minimum_size = Vector2(150, 28)
	_scale_slider.value_changed.connect(func(v: float):
		if GameConfig.custom_hud.has(_selected_key):
			GameConfig.custom_hud[_selected_key]["s"] = v
			if _handles.has(_selected_key):
				_handles[_selected_key].scale = Vector2(v, v)
	)
	hb.add_child(_scale_slider)

	var reset_btn := Button.new()
	reset_btn.text = "RESET"
	reset_btn.pressed.connect(func():
		GameConfig.reset_hud_defaults()
		_rebuild_handles()
	)
	hb.add_child(reset_btn)

	var save_btn := Button.new()
	save_btn.text = "SAVE & EXIT"
	save_btn.modulate = Color(0.55, 1.0, 0.65)
	save_btn.pressed.connect(func():
		GameConfig.save_config()
		GameConfig.apply_runtime_settings()
		hud_saved.emit()
		queue_free()
	)
	hb.add_child(save_btn)

	_rebuild_handles()


func _rebuild_handles() -> void:
	for h in _handles.values():
		if is_instance_valid(h):
			h.queue_free()
	_handles.clear()

	var defs := [
		["fire", "FIRE", Control.PRESET_BOTTOM_RIGHT, Vector2(96, 96)],
		["left_fire", "L-FIRE", Control.PRESET_BOTTOM_LEFT, Vector2(76, 76)],
		["scope", "SCOPE", Control.PRESET_BOTTOM_RIGHT, Vector2(78, 70)],
		["jump", "JUMP", Control.PRESET_BOTTOM_RIGHT, Vector2(76, 66)],
		["crouch", "CROUCH", Control.PRESET_BOTTOM_RIGHT, Vector2(76, 56)],
		["reload", "RELOAD", Control.PRESET_BOTTOM_RIGHT, Vector2(76, 58)],
		["sprint", "SPRINT", Control.PRESET_BOTTOM_LEFT, Vector2(72, 58)],
	]
	for d in defs:
		var k: String = d[0]
		var lbl: String = d[1]
		var anchor: int = d[2]
		var sz: Vector2 = d[3]
		var cfg: Dictionary = GameConfig.custom_hud.get(k, {"x": 0.0, "y": 0.0, "s": 1.0})

		var btn := PanelContainer.new()
		btn.theme = Localization.ui_theme
		btn.set_anchors_preset(anchor)
		var ox := float(cfg["x"])
		var oy := float(cfg["y"])
		btn.offset_left = ox
		btn.offset_top = oy
		btn.offset_right = ox + sz.x
		btn.offset_bottom = oy + sz.y
		var sc := float(cfg.get("s", 1.0))
		btn.scale = Vector2(sc, sc)
		var l := Label.new()
		l.text = lbl
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		btn.add_child(l)
		btn.gui_input.connect(func(ev: InputEvent):
			if ev is InputEventMouseButton and ev.pressed:
				_selected_key = k
				_sel_lbl.text = "Selected: " + lbl
				_scale_slider.value = float(GameConfig.custom_hud[k]["s"])
			elif (ev is InputEventScreenDrag) or (ev is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)):
				_selected_key = k
				_sel_lbl.text = "Selected: " + lbl
				btn.offset_left += ev.relative.x
				btn.offset_right += ev.relative.x
				btn.offset_top += ev.relative.y
				btn.offset_bottom += ev.relative.y
				GameConfig.custom_hud[k]["x"] = btn.offset_left
				GameConfig.custom_hud[k]["y"] = btn.offset_top
		)
		add_child(btn)
		_handles[k] = btn
