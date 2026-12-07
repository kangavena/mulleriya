extends CharacterBody3D
## Distance-throttled Tactical AI Combatant representing Sri Lanka's 9 Provinces.
## Active bots within 240m engage smoothly; distant bots across the 4km island sleep to 1 Hz!

var bot_name: String = "Bot"
var province_id: String = "dakuna"
var is_raider: bool = false
var hp: float = 100.0
var home_pos: Vector3 = Vector3.ZERO
var is_parachuting: bool = false

var _fire_cd: float = 0.5
var _move_target: Vector3 = Vector3.ZERO
var _retarget_timer: float = 0.0
var _sleep_timer: float = 0.0
var _parachute_vis: Node3D
var _soldier_vis: Node3D
var _hp_bar: MeshInstance3D


func setup_bot(bname: String, prov: String, anchor_pos: Vector3, raider_drop: bool) -> void:
	bot_name = bname
	province_id = prov
	is_raider = raider_drop
	home_pos = anchor_pos
	if raider_drop:
		global_position = anchor_pos + Vector3(randf_range(-42, 42), randf_range(125, 210), randf_range(-42, 42))
		is_parachuting = true
	else:
		global_position = anchor_pos + Vector3(randf_range(-28, 28), 0.5, randf_range(-28, 28))
		global_position.y = SriLankaGeo.get_height_at(global_position.x, global_position.z) + 0.4
		is_parachuting = false
	_move_target = anchor_pos


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	add_to_group("combat_targets")

	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.45
	cap.height = 1.80
	col.shape = cap
	col.position.y = 0.90
	add_child(col)

	if DisplayServer.get_name() != "headless":
		var sc := load("res://assets/models/henry_soldier/scene.gltf") as PackedScene
		if sc:
			_soldier_vis = sc.instantiate()
			add_child(_soldier_vis)
			CharacterCustomizer.apply_character_look(_soldier_vis, absi(hash(bot_name)) % 6)
			var ap := _soldier_vis.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if ap:
				for aname in ["rifle_idle", "rifle_run_forward", "rifle_idle_aiming"]:
					if ap.has_animation(aname):
						var anim := ap.get_animation(aname)
						if anim: anim.loop_mode = Animation.LOOP_LINEAR
				if ap.has_animation("rifle_idle_aiming"):
					ap.play("rifle_idle_aiming")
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
		var pc := load("res://assets/models/parachute.gltf") as PackedScene
		if pc:
			_parachute_vis = pc.instantiate()
			_parachute_vis.position.y = 1.3
			_parachute_vis.visible = is_parachuting
			add_child(_parachute_vis)

		var pinfo := SriLankaGeo.get_province_info(province_id)
		var pcol := Color(str(pinfo.get("color", "#EF4444")))
		_hp_bar = MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.85, 0.12, 0.12)
		_hp_bar.mesh = bm
		_hp_bar.position.y = 2.15
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = pcol
		_hp_bar.material_override = mat
		add_child(_hp_bar)


func _physics_process(delta: float) -> void:
	if hp <= 0.0:
		return

	# Distance throttling for mobile CPU optimization
	var cam := get_viewport().get_camera_3d() if DisplayServer.get_name() != "headless" else null
	if cam and cam.global_position.distance_to(global_position) > 250.0:
		visible = false
		_sleep_timer += delta
		if _sleep_timer < 0.8:
			return
		_sleep_timer = 0.0
		if is_parachuting:
			var gy_far := SriLankaGeo.get_height_at(global_position.x, global_position.z)
			global_position.y = maxf(gy_far + 0.3, global_position.y - 8.5)
			if global_position.y <= gy_far + 0.5:
				is_parachuting = false
		return

	visible = true
	_fire_cd = maxf(0.0, _fire_cd - delta)
	_retarget_timer -= delta

	if is_parachuting:
		var to_home := (home_pos - global_position)
		to_home.y = 0.0
		var horiz := to_home.normalized() * 14.0 if to_home.length() > 4.0 else Vector3.ZERO
		velocity = Vector3(horiz.x, -11.0, horiz.z)
		move_and_slide()
		var gy := SriLankaGeo.get_height_at(global_position.x, global_position.z)
		if is_on_floor() or global_position.y <= gy + 0.5:
			global_position.y = gy + 0.3
			is_parachuting = false
			if _parachute_vis:
				_parachute_vis.visible = false
		return

	var target: Node3D = _find_nearest_enemy()
	if target:
		var dist := global_position.distance_to(target.global_position)
		var look_p := Vector3(target.global_position.x, global_position.y, target.global_position.z)
		if global_position.distance_to(look_p) > 0.5:
			look_at(look_p, Vector3.UP)
		if dist > 26.0:
			var dir := (target.global_position - global_position)
			dir.y = 0.0
			velocity.x = dir.normalized().x * 5.2
			velocity.z = dir.normalized().z * 5.2
		else:
			var right := transform.basis.x
			velocity.x = right.x * 3.0 * sin(Time.get_ticks_msec() * 0.002)
			velocity.z = right.z * 3.0 * sin(Time.get_ticks_msec() * 0.002)
		if _fire_cd <= 0.0 and dist < 135.0:
			_fire_at(target)
	else:
		if _retarget_timer <= 0.0:
			_retarget_timer = randf_range(3.0, 6.0)
			_move_target = home_pos + Vector3(randf_range(-28, 28), 0, randf_range(-28, 28))
		var diff := _move_target - global_position
		diff.y = 0.0
		if diff.length() > 2.5:
			var dn := diff.normalized()
			velocity.x = dn.x * 4.2
			velocity.z = dn.z * 4.2
			look_at(global_position + dn, Vector3.UP)
		else:
			velocity.x = 0.0
			velocity.z = 0.0

	if not is_on_floor():
		velocity.y -= 22.0 * delta
	else:
		velocity.y = -0.5
	move_and_slide()
	var gh := SriLankaGeo.get_height_at(global_position.x, global_position.z)
	if global_position.y < maxf(0.2, gh):
		global_position.y = maxf(0.2, gh)
	var ap := _soldier_vis.find_child("AnimationPlayer", true, false) as AnimationPlayer if _soldier_vis else null
	if ap:
		var spd := Vector2(velocity.x, velocity.z).length()
		var tanim := "rifle_run_forward" if spd > 0.6 else "rifle_idle_aiming"
		if ap.has_animation(tanim) and ap.current_animation != tanim:
			ap.play(tanim, 0.15)


func _find_nearest_enemy() -> Node3D:
	var best: Node3D = null
	var best_d := 140.0
	for p in get_tree().get_nodes_in_group("players") + get_tree().get_nodes_in_group("combat_targets"):
		if not is_instance_valid(p) or p == self:
			continue
		if p.has_method("get_province_id") and p.get_province_id() == province_id:
			continue
		if float(p.get("hp")) <= 0.0:
			continue
		if p.get("state") != null and int(p.get("state")) == 0:
			continue
		var d := global_position.distance_to(p.global_position)
		if d < best_d:
			best_d = d
			best = p
	return best


func _fire_at(target: Node3D) -> void:
	_fire_cd = randf_range(0.50, 1.05)
	AudioManager.play_sfx_3d("rifle_shot", global_position, 120.0, 0.52)
	var space := get_world_3d().direct_space_state
	var from := global_position + Vector3(0, 1.4, 0)
	var aim := target.global_position + Vector3(randf_range(-0.65, 0.65), 1.1 + randf_range(-0.4, 0.4), randf_range(-0.65, 0.65))
	var q := PhysicsRayQueryParameters3D.create(from, aim)
	q.exclude = [self]
	q.collision_mask = 1 | 2
	var hit := space.intersect_ray(q)
	if not hit.is_empty() and hit["collider"] == target and target.has_method("take_damage"):
		target.take_damage(randf_range(6.0, 11.0), false, bot_name, province_id, "T-56 AI")


func take_damage(amount: float, is_head: bool, killer_name: String, killer_prov: String, weapon: String) -> void:
	if hp <= 0.0:
		return
	hp -= amount
	if _hp_bar:
		_hp_bar.scale.x = clampf(hp / 100.0, 0.05, 1.0)
	if hp <= 0.0:
		hp = 0.0
		NetworkManager.kill_feed_received.emit(killer_name, killer_prov, bot_name, province_id, weapon, false)
		NetworkManager.submit_war_points(killer_prov, 20 if is_head else 15)
		for pl in get_tree().get_nodes_in_group("players"):
			if is_instance_valid(pl):
				pl.kills += 1
				pl.score += 20 if is_head else 15
				if is_head:
					pl.headshots += 1
		visible = false
		set_physics_process(false)
		get_tree().create_timer(10.0).timeout.connect(_respawn)


func _respawn() -> void:
	hp = 100.0
	if _hp_bar:
		_hp_bar.scale.x = 1.0
	setup_bot(bot_name, province_id, home_pos, is_raider)
	visible = true
	set_physics_process(true)


func get_province_id() -> String:
	return province_id
