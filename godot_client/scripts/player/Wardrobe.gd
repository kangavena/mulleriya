class_name Wardrobe
extends RefCounted
## Appearance codes fit in one reserved snapshot byte. Zero keeps legacy presets.
const SLOTS := ["mask", "hoodie", "gloves", "cargo", "sneakers"]
const REGIONS := [
	["Base_Head", "Body_Undersuit", "Mask_"],
	["Base_Top", "Base_Arm", "Cloth_Hoodie", "Sleeve"],
	["Base_Hands", "Body_Hands", "Gear_Gloves"],
	["Base_Legs", "Cloth_Cargo", "Cloth_Pants"],
	["Base_Feet", "Shoes_"],
]
const FULL := 31
const HAIR := ["", "Buzzed", "BuzzedFemale", "SimpleParted", "Buns", "Long"]
const BEARD := 8
const SOFT_BROWS := 16


static func style_for(code: int, style: int) -> int:
	if style < 0 or style > 31 or (style & 7) >= HAIR.size():
		return (4 | SOFT_BROWS) if code > 32 else 3
	return style


static func head_piece_visible(part: String, style: int) -> bool:
	if not part.begins_with("Base_Head_"):
		return true
	var piece := part.trim_prefix("Base_Head_")
	if piece == "Beard":
		return bool(style & BEARD)
	if piece == "Regular" or piece == "Female":
		return (piece == "Female") == bool(style & SOFT_BROWS)
	return piece == "Eyes" or piece == HAIR[style & 7]



static func valid(code: int) -> int:
	return code if code >= 1 and code <= 64 else 0


static func encode(female: bool, pieces: int) -> int:
	return 1 + (32 if female else 0) + (pieces & FULL)


static func slot_for(part: String) -> int:
	for i in REGIONS.size():
		for prefix in REGIONS[i]:
			if part.begins_with(prefix):
				return i
	return -1


static func create(code: int, style: int = -1) -> Node3D:
	if not valid(code):
		return null
	var female := code > 32
	var mask := (code - 1) & FULL
	var base := "avatar_female" if female else "avatar_male"
	var kit := "kolam_female" if female else "kolam_character"
	var root := _model(kit if mask == FULL else base)
	if mask != 0 and mask != FULL:
		var skeleton := root.find_child("Skeleton3D", true, false) as Skeleton3D
		for mesh in root.find_children("*", "MeshInstance3D"):
			if _selected(mesh.name, mask):
				mesh.free()
		var donor := _model(kit)
		for mesh in donor.find_children("*", "MeshInstance3D"):
			if _selected(mesh.name, mask):
				# Both exports use the same rest transforms and named skin bindings.
				mesh.owner = null
				mesh.reparent(skeleton, false)
				mesh.owner = root
				mesh.skeleton = NodePath("..")
		donor.free()
	style = style_for(code, style)
	for mesh in root.find_children("Base_Head_*", "MeshInstance3D"):
		if not head_piece_visible(mesh.name, style):
			mesh.free()
	var player := root.find_child("AnimationPlayer", true, false) as AnimationPlayer
	for clip in player.get_animation_list():
		if clip != "Kolam_Jump":
			player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	player.autoplay = "Kolam_Idle"
	return root


static func _model(stem: String) -> Node3D:
	var scene := load("res://assets/models/%s.glb" % stem) as PackedScene
	return scene.instantiate() as Node3D


static func _selected(part: String, mask: int) -> bool:
	var slot := slot_for(part)
	return slot >= 0 and (mask & (1 << slot)) != 0


static func motion(action: String, speed: float) -> String:
	if action.contains("jump"):
		return "Kolam_Jump"
	if action.contains("run"):
		return "Kolam_Run" if speed > 4.0 else "Kolam_Walk"
	if action.contains("aiming"):
		return "Kolam_Combat_Aim"
	return "Kolam_Idle"
