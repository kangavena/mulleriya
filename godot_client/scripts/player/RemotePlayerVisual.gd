extends CharacterBody3D
## Smooth interpolated 3D puppet for remote human multiplayer peers.

var peer_id: int = 0
var province_id: String = ""
var target_pos: Vector3 = Vector3.ZERO
var target_yaw: float = 0.0
var hp: float = 100.0
var state_flags: int = 0
var _speed := -1.0

var _parachute_vis: Node3D
var _appearance := -1
var _soldier_vis: Node3D
var _anim_player: AnimationPlayer
var _label: Label3D


func setup_remote(pid: int, pname: String, prov: String) -> void:
	peer_id = pid
	province_id = prov
	set_meta("remote_peer_id", pid)
	name = "Remote_%d" % pid
	if _label:
		_label.text = pname


func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.45
	cap.height = 1.8
	col.shape = cap
	col.position.y = 0.9
	add_child(col)

	if DisplayServer.get_name() != "headless":
		var pc := load("res://assets/models/parachute.gltf") as PackedScene
		if pc:
			_parachute_vis = pc.instantiate()
			_parachute_vis.position.y = 1.3
			_parachute_vis.visible = false
			add_child(_parachute_vis)
		_label = Label3D.new()
		_label.position.y = 2.25
		_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		_label.font_size = 36
		var pinfo := SriLankaGeo.get_province_info(province_id)
		_label.modulate = Color(str(pinfo.get("color", "#FFFFFF")))
		add_child(_label)


func _show_avatar(code: int, style: int = -1) -> void:
	_appearance = code
	_soldier_vis = Wardrobe.create(code, style)
	if _soldier_vis:
		_soldier_vis.rotation.y = PI
	else:
		_soldier_vis = load("res://assets/models/henry_soldier/scene.gltf").instantiate()
		CharacterCustomizer.apply_character_look(_soldier_vis, absi(peer_id) % 6)
	add_child(_soldier_vis)
	_anim_player = _soldier_vis.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _anim_player:
		for aname in ["rifle_idle", "rifle_run_forward", "rifle_idle_crouching"]:
			if _anim_player.has_animation(aname):
				var anim := _anim_player.get_animation(aname)
				if anim: anim.loop_mode = Animation.LOOP_LINEAR
		if _anim_player.has_animation("rifle_idle"):
			_anim_player.play("rifle_idle")
	var skel := _soldier_vis.find_child("Skeleton3D", true, false) as Skeleton3D
	var rf_sc := load("res://assets/models/t56_rifle.gltf") as PackedScene
	if skel and rf_sc:
		var ba := BoneAttachment3D.new()
		ba.bone_name = "HandR_3"
		skel.add_child(ba)
		var rf := rf_sc.instantiate()
		rf.position = Vector3(0.0, 0.06, 0.02)
		rf.rotation_degrees = Vector3(85.0, 0.0, 0.0)
		ba.add_child(rf)


func apply_snapshot(s: Dictionary) -> void:
	if _appearance < 0 and DisplayServer.get_name() != "headless":
		_show_avatar(Wardrobe.valid(int(s.get("appearance", 0))), int(s.get("style", -1)))
	target_pos = s.get("pos", global_position)
	target_yaw = float(s.get("yaw", 0.0))
	hp = float(s.get("hp", 100.0))
	state_flags = int(s.get("state", 0))
	_speed = float(s.get("speed", -1.0))


func _process(delta: float) -> void:
	var move_dist := global_position.distance_to(target_pos)
	global_position = global_position.lerp(target_pos, clampf(delta * 15.0, 0.0, 1.0))
	rotation.y = lerp_angle(rotation.y, target_yaw, clampf(delta * 15.0, 0.0, 1.0))
	var base_st := state_flags & 0x0F
	var is_crouched := (state_flags & NetworkManager.CROUCH_FLAG) != 0
	var speed := _speed if _speed >= 0 else move_dist * 15.0
	if _parachute_vis:
		_parachute_vis.visible = (base_st == 2)
	if _soldier_vis:
		_soldier_vis.visible = (base_st != 0 and base_st != 4)
	if _anim_player:
		var anim_name := "rifle_idle"
		if base_st == 1 or base_st == 2 or (state_flags & NetworkManager.JUMP_FLAG) != 0:
			anim_name = "pistol_jump"
		elif is_crouched:
			anim_name = "rifle_idle_crouching"
		elif speed > 0.6:
			anim_name = "rifle_run_forward"
		if _appearance > 0:
			anim_name = Wardrobe.motion(anim_name, speed)
		if _anim_player.has_animation(anim_name) and _anim_player.current_animation != anim_name:
			_anim_player.play(anim_name, 0.15)


func get_province_id() -> String:
	return province_id
