extends CanvasLayer
## Modular avatar turntable and the six classic presets.

var _kit_panel: VBoxContainer
var _legacy_panel: VBoxContainer
var _toggles: Array[CheckButton] = []
var _body := 0
var _mask := 0
var _style := -1
var _camera: Camera3D
var _portrait: Button
var _hair: OptionButton
var _beard: CheckButton
var _brows: CheckButton
var _reset: Button
var _dressed: Node3D
var _root: Control
var _preview_pivot: Node3D
var _preview_soldier: Node3D
var _preset_btns: Array[Button] = []
var _head_opt: OptionButton
var _vest_opt: OptionButton
var _tint_opt: OptionButton
var _char_title_lbl: Label
var _char_sub_lbl: Label
var _dragging_preview: bool = false

var _sel_preset: int = 0
var _sel_head: int = -1
var _sel_vest: int = -1
var _sel_tint: int = 0


func _ready() -> void:
	layer = 32
	_body = 2 if GameConfig.appearance == 0 else int(GameConfig.appearance > 32)
	_style = GameConfig.avatar_style
	_mask = maxi(0, GameConfig.appearance - 1) & Wardrobe.FULL
	_sel_preset = GameConfig.char_preset
	_sel_head = GameConfig.char_headgear
	_sel_vest = GameConfig.char_vest
	_sel_tint = GameConfig.char_tint
	_build_ui()
	_refresh_preview()


func _build_ui() -> void:
	var dim := ColorRect.new()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0.03, 0.05, 0.09, 0.92)
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = Localization.ui_theme
	add_child(dim)
	add_child(_root)

	var frame := PanelContainer.new()
	frame.set_anchors_preset(Control.PRESET_CENTER)
	frame.offset_left = -540
	frame.offset_top = -315
	frame.offset_right = 540
	frame.offset_bottom = 315
	_root.add_child(frame)

	var main_vb := VBoxContainer.new()
	main_vb.add_theme_constant_override("separation", 10)
	frame.add_child(main_vb)

	# Header
	var hb := HBoxContainer.new()
	main_vb.add_child(hb)
	var title := Label.new()
	title.text = Localization.tr_key("style_kit_title")
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 20)
	title.add_theme_color_override("font_color", Color(1.0, 0.84, 0.25))
	hb.add_child(title)

	var close_btn := Button.new()
	close_btn.text = "✕ CLOSE"
	close_btn.pressed.connect(queue_free)
	hb.add_child(close_btn)

	# Split Content: Left = Live 3D Turntable Preview, Right = 6 Characters + Mix-and-Match Gear
	var split := HBoxContainer.new()
	split.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.add_theme_constant_override("separation", 16)
	main_vb.add_child(split)

	# Left 3D SubViewport Preview Panel
	var preview_panel := PanelContainer.new()
	preview_panel.custom_minimum_size = Vector2(360, 480)
	split.add_child(preview_panel)

	var svc := SubViewportContainer.new()
	svc.stretch = true
	svc.set_anchors_preset(Control.PRESET_FULL_RECT)
	svc.gui_input.connect(func(ev: InputEvent):
		if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
			_dragging_preview = ev.pressed
		elif ev is InputEventMouseMotion and _dragging_preview and _preview_pivot:
			_preview_pivot.rotation.y += ev.relative.x * 0.012
		elif ev is InputEventScreenDrag and _preview_pivot:
			_preview_pivot.rotation.y += ev.relative.x * 0.012
	)
	preview_panel.add_child(svc)

	var svp := SubViewport.new()
	svp.own_world_3d = true
	svp.size = Vector2i(360, 480)
	svp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	svc.add_child(svp)
	_build_preview_scene(svp)

	# Right Selector & Mix-and-Match Column
	var right_vb := VBoxContainer.new()
	right_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_vb.add_theme_constant_override("separation", 10)
	split.add_child(right_vb)

	_char_title_lbl = Label.new()
	_char_title_lbl.add_theme_font_size_override("font_size", 22)
	_char_title_lbl.add_theme_color_override("font_color", Color(1.0, 0.85, 0.25))
	right_vb.add_child(_char_title_lbl)

	_char_sub_lbl = Label.new()
	_char_sub_lbl.add_theme_font_size_override("font_size", 13)
	_char_sub_lbl.add_theme_color_override("font_color", Color(0.75, 0.82, 0.90))
	right_vb.add_child(_char_sub_lbl)

	var mode := OptionButton.new()
	mode.add_item(Localization.tr_key("starter_male"))
	mode.add_item(Localization.tr_key("starter_female"))
	mode.add_item(Localization.tr_key("classic_presets"))
	mode.select(_body)
	mode.item_selected.connect(func(index: int):
		_body = index
		_refresh_preview()
	)
	right_vb.add_child(mode)

	_kit_panel = VBoxContainer.new()
	_kit_panel.add_theme_constant_override("separation", 8)
	right_vb.add_child(_kit_panel)
	var styles := HBoxContainer.new()
	_kit_panel.add_child(styles)
	_hair = OptionButton.new()
	_hair.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for key in ["nohair", "crop", "fade", "part", "buns", "long"]:
		_hair.add_item(Localization.tr_key("style_hair") + " · " + Localization.tr_key("style_" + key))
	_hair.item_selected.connect(func(_index: int): _style_changed())
	styles.add_child(_hair)
	_beard = CheckButton.new()
	_beard.text = Localization.tr_key("style_beard")
	_beard.toggled.connect(func(_on: bool): _style_changed())
	styles.add_child(_beard)
	_brows = CheckButton.new()
	_brows.text = Localization.tr_key("style_brows")
	_brows.toggled.connect(func(_on: bool): _style_changed())
	styles.add_child(_brows)
	for i in Wardrobe.SLOTS.size():
		var toggle := CheckButton.new()
		toggle.text = Localization.tr_key("kit_" + Wardrobe.SLOTS[i])
		toggle.custom_minimum_size.y = 36
		toggle.toggled.connect(func(on: bool):
			_mask = (_mask | (1 << i)) if on else (_mask & ~(1 << i))
			_refresh_preview()
		)
		_kit_panel.add_child(toggle)
		_toggles.append(toggle)
	var full := Button.new()
	full.text = Localization.tr_key("kit_all")
	full.pressed.connect(func():
		_portrait.set_pressed_no_signal(false)
		_mask = Wardrobe.FULL
		_refresh_preview()
	)
	_kit_panel.add_child(full)
	_legacy_panel = VBoxContainer.new()
	right_vb.add_child(_legacy_panel)
	var sec1 := Label.new()
	sec1.text = "SELECT SRI LANKAN FIGHTER (6 ICONIC PRESETS):"
	sec1.add_theme_font_size_override("font_size", 14)
	_legacy_panel.add_child(sec1)

	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	_legacy_panel.add_child(grid)

	_preset_btns.clear()
	for p in CharacterCustomizer.CHARACTER_PRESETS:
		var idx: int = int(p["id"])
		var b := Button.new()
		b.text = str(p["name"])
		b.custom_minimum_size = Vector2(290, 36)
		b.pressed.connect(func():
			AudioManager.play_sfx("ui_click", 0.5)
			_sel_preset = idx
			_refresh_preview()
		)
		grid.add_child(b)
		_preset_btns.append(b)

	var sec2 := Label.new()
	sec2.text = "CUSTOMIZE HEADGEAR, ARMOR & ACCENT TINT (MIX & MATCH):"
	sec2.add_theme_font_size_override("font_size", 14)
	_legacy_panel.add_child(sec2)

	# Headgear row
	_head_opt = _make_option_row(_legacy_panel, "Headgear / Mask:", CharacterCustomizer.HEADGEAR_OPTIONS, _sel_head, func(val: int):
		_sel_head = val
		_refresh_preview()
	)
	_vest_opt = _make_option_row(_legacy_panel, "Chest Armor / Vest:", CharacterCustomizer.VEST_OPTIONS, _sel_vest, func(val: int):
		_sel_vest = val
		_refresh_preview()
	)
	_tint_opt = _make_option_row(_legacy_panel, "Color Accent Tint:", CharacterCustomizer.TINT_OPTIONS, _sel_tint, func(val: int):
		_sel_tint = val
		_refresh_preview()
	)

	var view_row := HBoxContainer.new()
	right_vb.add_child(view_row)
	_portrait = Button.new()
	_portrait.toggle_mode = true
	_portrait.toggled.connect(func(_value: bool): _update_camera())
	view_row.add_child(_portrait)
	var hint := Label.new()
	hint.text = Localization.tr_key("kit_hint")
	hint.add_theme_font_size_override("font_size", 12)
	hint.add_theme_color_override("font_color", Color(0.65, 0.72, 0.80))
	view_row.add_child(hint)

	# Bottom Actions
	var act_hb := HBoxContainer.new()
	act_hb.add_theme_constant_override("separation", 12)
	main_vb.add_child(act_hb)

	var reset_btn := Button.new()
	_reset = reset_btn
	reset_btn.custom_minimum_size = Vector2(240, 46)
	reset_btn.pressed.connect(func():
		AudioManager.play_sfx("ui_click", 0.5)
		_portrait.set_pressed_no_signal(false)
		_mask = 0
		_sel_head = -1
		_sel_vest = -1
		_sel_tint = 0
		_select_opt_id(_head_opt, CharacterCustomizer.HEADGEAR_OPTIONS, -1)
		_select_opt_id(_vest_opt, CharacterCustomizer.VEST_OPTIONS, -1)
		_select_opt_id(_tint_opt, CharacterCustomizer.TINT_OPTIONS, 0)
		_refresh_preview()
	)
	act_hb.add_child(reset_btn)

	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	act_hb.add_child(sp)

	var save_btn := Button.new()
	save_btn.text = Localization.tr_key("kit_save")
	save_btn.custom_minimum_size = Vector2(280, 48)
	save_btn.modulate = Color(0.25, 0.95, 0.45)
	save_btn.pressed.connect(func():
		AudioManager.play_sfx("ui_click", 0.7)
		GameConfig.appearance = 0 if _body == 2 else Wardrobe.encode(_body == 1, _mask)
		GameConfig.avatar_style = _style
		GameConfig.char_preset = _sel_preset
		GameConfig.char_headgear = _sel_head
		GameConfig.char_vest = _sel_vest
		GameConfig.char_tint = _sel_tint
		GameConfig.save_config()
		GameConfig.settings_changed.emit()
		queue_free()
	)
	act_hb.add_child(save_btn)


func _make_option_row(parent: VBoxContainer, label_txt: String, items: Array, current_id: int, on_pick: Callable) -> OptionButton:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	parent.add_child(row)
	var lbl := Label.new()
	lbl.text = label_txt
	lbl.custom_minimum_size = Vector2(180, 34)
	row.add_child(lbl)

	var opt := OptionButton.new()
	opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for i in range(items.size()):
		opt.add_item(str(items[i]["name"]), i)
	_select_opt_id(opt, items, current_id)
	opt.item_selected.connect(func(idx: int):
		AudioManager.play_sfx("ui_click", 0.4)
		on_pick.call(int(items[idx]["id"]))
	)
	row.add_child(opt)
	return opt


func _select_opt_id(opt: OptionButton, items: Array, target_id: int) -> void:
	for i in range(items.size()):
		if int(items[i]["id"]) == target_id:
			opt.select(i)
			return
	opt.select(0)


func _build_preview_scene(svp: SubViewport) -> void:
	var root3d := Node3D.new()
	svp.add_child(root3d)

	var env_node := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sm := PanoramaSkyMaterial.new()
	sm.panorama = load("res://assets/textures/sunset_skybox.png")
	sky.sky_material = sm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.95
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env_node.environment = env
	root3d.add_child(env_node)

	var key_light := DirectionalLight3D.new()
	key_light.rotation_degrees = Vector3(-28.0, 28.0, 0.0)
	key_light.light_color = Color(1.0, 0.92, 0.80)
	key_light.light_energy = 1.35
	root3d.add_child(key_light)

	var rim_light := DirectionalLight3D.new()
	rim_light.rotation_degrees = Vector3(-16.0, -155.0, 0.0)
	rim_light.light_color = Color(1.0, 0.68, 0.34)
	rim_light.light_energy = 1.15
	root3d.add_child(rim_light)

	var cam := Camera3D.new()
	_camera = cam
	cam.fov = 40
	cam.look_at_from_position(Vector3(0.0, 1.08, 3.15), Vector3(0.0, 0.96, 0.0), Vector3.UP)
	cam.current = true
	root3d.add_child(cam)

	_preview_pivot = Node3D.new()
	root3d.add_child(_preview_pivot)

	var ped := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.72
	cyl.bottom_radius = 0.80
	cyl.height = 0.14
	ped.mesh = cyl
	ped.position.y = -0.07
	_preview_pivot.add_child(ped)


func _load_classic() -> void:
	var s_sc := load("res://assets/models/henry_soldier/scene.gltf") as PackedScene
	if s_sc:
		_preview_soldier = s_sc.instantiate()
		_preview_soldier.rotation.y = PI
		_preview_pivot.add_child(_preview_soldier)
		var ap := _preview_soldier.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if ap and ap.has_animation("rifle_idle"):
			var anim := ap.get_animation("rifle_idle")
			if anim: anim.loop_mode = Animation.LOOP_LINEAR
			ap.play("rifle_idle")
		var skel := _preview_soldier.find_child("Skeleton3D", true, false) as Skeleton3D
		var rf_sc := load("res://assets/models/t56_rifle.gltf") as PackedScene
		if skel and rf_sc:
			var ba := BoneAttachment3D.new()
			ba.bone_name = "HandR_3"
			skel.add_child(ba)
			var rf := rf_sc.instantiate()
			rf.position = Vector3(0.0, 0.06, 0.02)
			rf.rotation_degrees = Vector3(85.0, 0.0, 0.0)
			ba.add_child(rf)


func _style_changed() -> void:
	_style = _hair.selected | (Wardrobe.BEARD if _beard.button_pressed else 0) | (Wardrobe.SOFT_BROWS if _brows.button_pressed else 0)
	_mask &= ~1
	_portrait.set_pressed_no_signal(true)
	_preview_pivot.rotation.y = 0
	_refresh_preview()


func _update_camera() -> void:
	var close := _portrait.button_pressed
	_portrait.text = Localization.tr_key("style_whole" if close else "style_face")
	var y := (1.48 if _body == 1 else 1.59) if close else 0.94
	_camera.position = Vector3(0, y, 0.88 if close else 3.03)
	_camera.rotation = Vector3.ZERO


func _refresh_preview() -> void:
	_update_camera()
	_kit_panel.visible = _body != 2
	_legacy_panel.visible = _body == 2
	_reset.text = Localization.tr_key("kit_reset") if _body != 2 else "RESET TO PRESET GEAR"
	if _body != 2 and is_instance_valid(_preview_soldier):
		_preview_soldier.free()
	if is_instance_valid(_dressed):
		_dressed.free()
	if _body != 2:
		var style := Wardrobe.style_for(Wardrobe.encode(_body == 1, _mask), _style)
		_hair.select(style & 7)
		_beard.set_pressed_no_signal(bool(style & Wardrobe.BEARD))
		_brows.set_pressed_no_signal(bool(style & Wardrobe.SOFT_BROWS))
		_char_title_lbl.text = "01  ·  KOLAM" if _mask else Localization.tr_key("style_outfit")
		_char_sub_lbl.text = Localization.tr_key("starter_female" if _body == 1 else "starter_male")
		for i in _toggles.size():
			_toggles[i].set_pressed_no_signal((_mask & (1 << i)) != 0)
		_dressed = Wardrobe.create(Wardrobe.encode(_body == 1, _mask), style)
		_preview_pivot.add_child(_dressed)
		return
	if not is_instance_valid(_preview_soldier):
		_load_classic()
	var p: Dictionary = CharacterCustomizer.CHARACTER_PRESETS[clampi(_sel_preset, 0, CharacterCustomizer.CHARACTER_PRESETS.size() - 1)]
	_char_title_lbl.text = str(p["name"])
	_char_sub_lbl.text = str(p["sub"])
	for i in range(_preset_btns.size()):
		var col: Color = CharacterCustomizer.CHARACTER_PRESETS[i]["badge_color"]
		_preset_btns[i].modulate = col * 1.15 if i == _sel_preset else Color(0.85, 0.88, 0.92)
	if is_instance_valid(_preview_soldier):
		CharacterCustomizer.apply_character_look(_preview_soldier, _sel_preset, _sel_head, _sel_vest, _sel_tint)
