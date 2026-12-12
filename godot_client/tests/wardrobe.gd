extends SceneTree
## Run with an isolated XDG_DATA_HOME and godot --headless --script res://tests/wardrobe.gd.

func _initialize() -> void:
	if OS.get_environment("XDG_DATA_HOME").is_empty():
		printerr("Use a temporary XDG_DATA_HOME for the save test.")
		quit(1)
		return
	call_deferred("_test")


func _test() -> void:
	var network := root.get_node("NetworkManager")
	for code in range(1, 65):
		var model := Wardrobe.create(code)
		root.add_child(model)
		var rig := model.find_child("Skeleton3D", true, false) as Skeleton3D
		assert(rig.get_bone_count() == 18)
		var bits := (code - 1) & Wardrobe.FULL
		var seen := 0
		for mesh in model.find_children("*", "MeshInstance3D"):
			var slot := Wardrobe.slot_for(mesh.name)
			assert(slot >= 0)
			seen |= 1 << slot
			assert(mesh.name.begins_with("Base_") == ((bits & (1 << slot)) == 0))
			assert(mesh.get_node(mesh.skeleton) == rig)
			assert(mesh.skin != null)
			for index in mesh.mesh.get_surface_count():
				var material := mesh.mesh.surface_get_material(index) as StandardMaterial3D
				assert(material and material.albedo_texture and material.normal_texture and material.roughness_texture)
			for i in mesh.skin.get_bind_count():
				assert(rig.find_bone(mesh.skin.get_bind_name(i)) >= 0)
		assert(seen == Wardrobe.FULL)
		var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		assert(player.get_animation_list().size() == 5)
		for clip in player.get_animation_list():
			player.play(clip)
			player.advance(0.25)
		model.free()
		var packet: PackedByteArray = network._pack_snapshot(2, {"appearance": code})
		assert(packet.size() == 28 and network._unpack_snapshot(packet).appearance == code)
	for code in [1, 33]:
		for hair in Wardrobe.HAIR.size():
			var style: int = hair | Wardrobe.BEARD | Wardrobe.SOFT_BROWS
			var avatar := Wardrobe.create(code, style)
			assert(avatar.find_child("Base_Head_Beard", true, false))
			assert(avatar.find_child("Base_Head_Female", true, false))
			assert(not avatar.find_child("Base_Head_Regular", true, false))
			for name in Wardrobe.HAIR.slice(1):
				assert((avatar.find_child("Base_Head_" + name, true, false) != null) == (name == Wardrobe.HAIR[hair]))
			var data: PackedByteArray = network._pack_snapshot(2, {"appearance":code, "style":style})
			assert(network._unpack_snapshot(data).style == style)
			avatar.free()
	assert(Wardrobe.valid(65) == 0)
	var panel = load("res://scripts/ui/CharacterCustomizeModal.gd").new()
	root.add_child(panel)
	for body in [0, 1, 2, 1]:
		panel._body = body
		panel._mask = 21
		panel._refresh_preview()
	panel._hair.select(5)
	panel._style_changed()
	assert(panel._mask == 20 and panel._portrait.button_pressed)
	panel._mask = 21
	var config := root.get_node("GameConfig")
	var save: Button
	for control in panel._root.find_children("*", "Button", true, false):
		if control.text == root.get_node("Localization").tr_key("kit_save"):
			save = control
	assert(save != null)
	save.pressed.emit()
	assert(config.appearance == Wardrobe.encode(true, 21))
	config.appearance = 0
	config.avatar_style = -1
	config.load_config()
	assert((config.avatar_style & 7) == 5)
	assert(config.appearance == Wardrobe.encode(true, 21))
	var remote = load("res://scripts/player/RemotePlayerVisual.gd").new()
	root.add_child(remote)
	remote._show_avatar(config.appearance)
	assert(remote._anim_player.has_animation("Kolam_Idle"))
	remote.free()
	var player = load("res://scripts/player/PlayerController.gd").new()
	root.add_child(player)
	player._build_visual_rig()
	assert(player._anim_player.has_animation("Kolam_Idle"))
	player.free()
	print("PASS: 64 appearances, five clips, snapshots and preview switching")
	quit()
