class_name CharacterCustomizer
extends RefCounted
## Applies any of the 6 signature Sri Lankan character presets + modular 3D headgear,
## chest armor, and accent tint onto a henry_soldier Skeleton3D instance.

const CHARACTER_PRESETS := [
	{
		"id": 0,
		"name": "01. SHADOW LANKA",
		"sub": "Colombo Night-Ops Commando",
		"tex": "res://assets/textures/characters/char_01_shadow.png",
		"default_head": 1,
		"default_vest": 0,
		"badge_color": Color(0.12, 0.88, 0.96),
	},
	{
		"id": 1,
		"name": "02. RAJARATA NILAME",
		"sub": "Royal Crimson & Gold Exo-Armor",
		"tex": "res://assets/textures/characters/char_02_nilame.png",
		"default_head": 2,
		"default_vest": 1,
		"badge_color": Color(0.92, 0.72, 0.20),
	},
	{
		"id": 2,
		"name": "03. KOLAM / RAKSHA STREET",
		"sub": "Fiery Raksha Mask & Neon Hoodie",
		"tex": "res://assets/textures/characters/char_03_raksha.png",
		"default_head": 3,
		"default_vest": 0,
		"badge_color": Color(0.55, 0.96, 0.20),
	},
	{
		"id": 3,
		"name": "04. BATIK STRIKE",
		"sub": "Blue-Flame Batik Tactical Rig",
		"tex": "res://assets/textures/characters/char_04_batik.png",
		"default_head": 4,
		"default_vest": 2,
		"badge_color": Color(0.95, 0.45, 0.14),
	},
	{
		"id": 4,
		"name": "05. KANDURATA HIGHLAND",
		"sub": "Emerald & Purple Mountain Parka",
		"tex": "res://assets/textures/characters/char_05_highland.png",
		"default_head": 5,
		"default_vest": 0,
		"badge_color": Color(0.10, 0.75, 0.48),
	},
	{
		"id": 5,
		"name": "06. TUK-TUK CREW",
		"sub": "Street Yellow-Red-Blue Crew Jacket",
		"tex": "res://assets/textures/characters/char_06_tuktuk.png",
		"default_head": 6,
		"default_vest": 0,
		"badge_color": Color(0.96, 0.78, 0.12),
	},
]

const HEADGEAR_OPTIONS := [
	{"id": -1, "name": "Preset Default", "path": ""},
	{"id": 0, "name": "None (Bare Head)", "path": ""},
	{"id": 1, "name": "Shadow Comms Headset", "path": "res://assets/models/gear/gear_headset.gltf"},
	{"id": 2, "name": "Rajarata Nilame Helmet", "path": "res://assets/models/gear/gear_nilame_helmet.gltf"},
	{"id": 3, "name": "Fiery Raksha Devil Mask", "path": "res://assets/models/gear/gear_raksha_mask.gltf"},
	{"id": 4, "name": "Batik Tactical Cap", "path": "res://assets/models/gear/gear_batik_cap.gltf"},
	{"id": 5, "name": "Kandurata Parka Hood", "path": "res://assets/models/gear/gear_highland_hood.gltf"},
	{"id": 6, "name": "Tuk-Tuk Cap & Shades", "path": "res://assets/models/gear/gear_crew_cap_shades.gltf"},
]

const VEST_OPTIONS := [
	{"id": -1, "name": "Preset Default", "path": ""},
	{"id": 0, "name": "None (Jacket / Tee Only)", "path": ""},
	{"id": 1, "name": "Nilame Armor + Skirt", "path": "res://assets/models/gear/gear_nilame_armor.gltf"},
	{"id": 2, "name": "Batik Plate Carrier", "path": "res://assets/models/gear/gear_tactical_vest.gltf"},
]

const TINT_OPTIONS := [
	{"id": 0, "name": "Original Colors", "color": Color(1.0, 1.0, 1.0)},
	{"id": 1, "name": "Shadow Cyan", "color": Color(0.82, 0.96, 1.0)},
	{"id": 2, "name": "Nilame Gold", "color": Color(1.0, 0.92, 0.78)},
	{"id": 3, "name": "Raksha Neon", "color": Color(0.92, 1.0, 0.84)},
	{"id": 4, "name": "Batik Sunset", "color": Color(1.0, 0.88, 0.80)},
	{"id": 5, "name": "Highland Mint", "color": Color(0.84, 1.0, 0.90)},
	{"id": 6, "name": "Bajaj Cobalt", "color": Color(0.86, 0.90, 1.0)},
]


static func apply_character_look(soldier_root: Node3D, preset_idx: int, headgear_override: int = -1, vest_override: int = -1, tint_idx: int = 0) -> void:
	if not is_instance_valid(soldier_root):
		return
	var p_idx := clampi(preset_idx, 0, CHARACTER_PRESETS.size() - 1)
	var preset: Dictionary = CHARACTER_PRESETS[p_idx]

	# 1. Apply custom baked character outfit texture + subtle tint on Skeleton MeshInstance3D
	var tex := load(str(preset["tex"])) as Texture2D
	var tint_col: Color = TINT_OPTIONS[clampi(tint_idx, 0, TINT_OPTIONS.size() - 1)]["color"]
	_apply_skin_recursive(soldier_root, tex, tint_col)

	# 2. Clear previous custom BoneAttachment gear nodes
	var skel := soldier_root.find_child("Skeleton3D", true, false) as Skeleton3D
	if not skel:
		return
	for ch in skel.get_children():
		if ch.name.begins_with("CustomGear"):
			ch.queue_free()

	# 3. Resolve effective Headgear & Armor Vest IDs
	var head_id := headgear_override if headgear_override >= 0 else int(preset["default_head"])
	var vest_id := vest_override if vest_override >= 0 else int(preset["default_vest"])

	for ho in HEADGEAR_OPTIONS:
		if int(ho["id"]) == head_id and not str(ho["path"]).is_empty():
			_attach_gear(skel, "Head_6", "CustomGearHead", str(ho["path"]))
			break

	for vo in VEST_OPTIONS:
		if int(vo["id"]) == vest_id and not str(vo["path"]).is_empty():
			_attach_gear(skel, "Chest_8", "CustomGearVest", str(vo["path"]))
			break


static func _apply_skin_recursive(node: Node, tex: Texture2D, tint: Color) -> void:
	if node is BoneAttachment3D:
		return
	if node is MeshInstance3D and node.mesh:
		if not node.get_parent().name.begins_with("CustomGear"):
			var base_mat: Material = node.get_surface_override_material(0)
			if not base_mat and node.mesh.get_surface_count() > 0:
				base_mat = node.mesh.surface_get_material(0)
			var mat := (base_mat.duplicate() as StandardMaterial3D) if base_mat is StandardMaterial3D else StandardMaterial3D.new()
			if tex:
				mat.albedo_texture = tex
			mat.albedo_color = tint
			node.set_surface_override_material(0, mat)
	for ch in node.get_children():
		if not (ch is BoneAttachment3D) and not ch.name.begins_with("CustomGear"):
			_apply_skin_recursive(ch, tex, tint)


static func _attach_gear(skel: Skeleton3D, bone_hint: String, node_name: String, gltf_path: String) -> void:
	if not ResourceLoader.exists(gltf_path):
		return
	var sc := load(gltf_path) as PackedScene
	if not sc:
		return
	var bname := bone_hint
	if skel.find_bone(bname) == -1:
		var prefix := bone_hint.split("_")[0]
		for bi in range(skel.get_bone_count()):
			if prefix in skel.get_bone_name(bi):
				bname = skel.get_bone_name(bi)
				break
	if skel.find_bone(bname) == -1:
		return
	var ba := BoneAttachment3D.new()
	ba.name = node_name
	ba.bone_name = bname
	skel.add_child(ba)
	var inst := sc.instantiate()
	ba.add_child(inst)
