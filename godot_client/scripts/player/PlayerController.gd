extends CharacterBody3D
## 3rd-Person Free Fire / PUBG Tactical Controller:
## - Parallax-free world aiming from camera -> muzzle
## - Coyote time + jump buffer + floor snap + sprint lock + crouch + medkit channeling + real 3D grenade
## - Gyroscope + Aim Assist + Ground Pickups + Seated Vehicle Controls + Blob Shadow

enum PlayState { IN_PLANE, SKYDIVING, PARACHUTING, ON_FOOT, IN_VEHICLE }

signal hud_updated(data: Dictionary)
signal player_eliminated(killer_name: String, respawn_secs: float)
signal damage_popup(world_pos: Vector3, amount: int, is_headshot: bool)

var state: int = PlayState.ON_FOOT
var hp: float = 100.0
var max_hp: float = 100.0
var armor: float = 50.0
var max_armor: float = 100.0
var medkits: int = 2
var grenades: int = 2
var kills: int = 0
var headshots: int = 0
var score: int = 0

var cam_yaw: float = 0.0
var cam_pitch: float = -0.15
var is_ads: bool = false
var is_crouched: bool = false
var is_sprinting: bool = false
var spawn_shield: float = 0.0
var _dead_timer: float = 0.0

# Mobile & Vehicle touch channels driven by GameHUD
var touch_move: Vector2 = Vector2.ZERO
var touch_firing: bool = false
var veh_throttle: float = 0.0
var veh_steer: float = 0.0

var _jump_buffer: float = 0.0
var _coyote_timer: float = 0.0
var _heal_timer: float = 0.0
var _recoil_kick: float = 0.0

# Plane drop path
var plane_node: Node3D
var plane_start: Vector3
var plane_end: Vector3
var plane_t: float = 0.0
var plane_duration: float = 22.0

const WEAPONS := [
	{"id": "t56", "name": "T-56 Assault", "dmg": 28.0, "rate": 0.11, "mag": 30, "reserve": 120, "range": 230.0, "fov": 44.0, "sfx": "rifle_shot", "model": "t56_rifle"},
	{"id": "mp5", "name": "MP5-K SMG", "dmg": 21.0, "rate": 0.075, "mag": 35, "reserve": 140, "range": 135.0, "fov": 48.0, "sfx": "smg_shot", "model": "mp5_smg"},
	{"id": "awm", "name": "Lanka AWM 4x", "dmg": 92.0, "rate": 1.05, "mag": 5, "reserve": 25, "range": 450.0, "fov": 19.0, "sfx": "sniper_shot", "model": "sniper_awm"},
	{"id": "pistol", "name": "Tactical 9mm", "dmg": 23.0, "rate": 0.22, "mag": 15, "reserve": 60, "range": 95.0, "fov": 54.0, "sfx": "pistol_shot", "model": "pistol"},
]
var active_weapon: int = 0
var ammo_mag: Array[int] = [30, 35, 5, 15]
var ammo_res: Array[int] = [120, 140, 25, 60]
var fire_cooldown: float = 0.0
var reload_timer: float = 0.0

var current_vehicle: Node3D = null

# Rig & Camera nodes
var _cam_pivot: Node3D
var _spring_arm: SpringArm3D
var _camera: Camera3D
var _visual_root: Node3D
var _soldier_model: Node3D
var _parachute_vis: Node3D
var _blob_shadow: MeshInstance3D
var _weapon_anchor: Node3D
var _weapon_meshes: Array[Node3D] = []
var _muzzle_fx: CPUParticles3D
var _limb_nodes: Dictionary = {}
var _anim_player: AnimationPlayer
var _walk_phase: float = 0.0
var _step_timer: float = 0.0


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1 | 4
	floor_snap_length = 0.65
	floor_max_angle = deg_to_rad(52.0)
	add_to_group("players")

	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.42
	cap.height = 1.78
	col.shape = cap
	col.position.y = 0.90
	add_child(col)

	_visual_root = Node3D.new()
	add_child(_visual_root)

	if DisplayServer.get_name() != "headless":
		_build_visual_rig()
		_build_camera_rig()


func _build_visual_rig() -> void:
	_soldier_model = Wardrobe.create(GameConfig.appearance, GameConfig.avatar_style)
	if _soldier_model:
		_soldier_model.rotation.y = PI
	else:
		_soldier_model = load("res://assets/models/henry_soldier/scene.gltf").instantiate()
	if _soldier_model:
		_visual_root.add_child(_soldier_model)
		if GameConfig.appearance == 0:
			CharacterCustomizer.apply_character_look(_soldier_model, GameConfig.char_preset, GameConfig.char_headgear, GameConfig.char_vest, GameConfig.char_tint)
		for ln in ["Torso", "Head", "ArmL", "ArmR", "LegL", "LegR"]:
			var found := _soldier_model.find_child(ln, true, false)
			if found:
				_limb_nodes[ln] = found

		_anim_player = _soldier_model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if _anim_player:
			for aname in _anim_player.get_animation_list():
				var anim := _anim_player.get_animation(aname)
				if anim and not ("death" in aname) and not ("jump" in aname.to_lower()):
					anim.loop_mode = Animation.LOOP_LINEAR
			if _anim_player.has_animation("rifle_idle"):
				_anim_player.play("rifle_idle")

		_weapon_anchor = Node3D.new()
		var skel := _soldier_model.find_child("Skeleton3D", true, false) as Skeleton3D
		if skel:
			var ba := BoneAttachment3D.new()
			var bname := "HandR_3"
			if skel.find_bone(bname) == -1:
				for bi in range(skel.get_bone_count()):
					if "HandR" in skel.get_bone_name(bi):
						bname = skel.get_bone_name(bi)
						break
			ba.bone_name = bname
			skel.add_child(ba)
			ba.add_child(_weapon_anchor)
			_weapon_anchor.position = Vector3(0.0, 0.06, 0.02)
			_weapon_anchor.rotation_degrees = Vector3(85.0, 0.0, 0.0)
		elif _limb_nodes.has("ArmR"):
			_weapon_anchor.position = Vector3(-0.04, -0.38, -0.10)
			_limb_nodes["ArmR"].add_child(_weapon_anchor)
			_weapon_anchor.rotation_degrees = Vector3(-72.0, 0.0, 0.0)
		else:
			_weapon_anchor.position = Vector3(0.18, 1.15, -0.25)
			_visual_root.add_child(_weapon_anchor)

		for w in WEAPONS:
			var wp := "res://assets/models/%s.gltf" % str(w["model"])
			if ResourceLoader.exists(wp):
				var wm := (load(wp) as PackedScene).instantiate()
				wm.visible = false
				_weapon_anchor.add_child(wm)
				_weapon_meshes.append(wm)
		_refresh_weapon_mesh()

	var p_scene := load("res://assets/models/parachute.gltf") as PackedScene
	if p_scene:
		_parachute_vis = p_scene.instantiate()
		_parachute_vis.position.y = 1.4
		_parachute_vis.visible = false
		_visual_root.add_child(_parachute_vis)

	# Lightweight grounded blob shadow (0 GPU shadow-map overhead!)
	_blob_shadow = MeshInstance3D.new()
	var bm := CylinderMesh.new()
	bm.top_radius = 0.55
	bm.bottom_radius = 0.55
	bm.height = 0.03
	_blob_shadow.mesh = bm
	var bmat := StandardMaterial3D.new()
	bmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	bmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bmat.albedo_color = Color(0.02, 0.04, 0.06, 0.42)
	_blob_shadow.material_override = bmat
	_blob_shadow.position.y = 0.04
	add_child(_blob_shadow)

	_muzzle_fx = CPUParticles3D.new()
	_muzzle_fx.emitting = false
	_muzzle_fx.one_shot = true
	_muzzle_fx.amount = 8
	_muzzle_fx.lifetime = 0.07
	_muzzle_fx.explosiveness = 1.0
	_muzzle_fx.initial_velocity_min = 4.0
	_muzzle_fx.initial_velocity_max = 9.0
	_muzzle_fx.color = Color(1.0, 0.80, 0.25)
	var pm := SphereMesh.new()
	pm.radius = 0.05
	pm.height = 0.10
	_muzzle_fx.mesh = pm
	if _weapon_anchor:
		_weapon_anchor.add_child(_muzzle_fx)
		_muzzle_fx.position = Vector3(0, 0.05, -0.58)


func _build_camera_rig() -> void:
	_cam_pivot = Node3D.new()
	_cam_pivot.position = Vector3(0.45, 1.56, 0.0)
	add_child(_cam_pivot)

	_spring_arm = SpringArm3D.new()
	_spring_arm.spring_length = 4.2
	_spring_arm.collision_mask = 1
	_spring_arm.margin = 0.25
	_cam_pivot.add_child(_spring_arm)

	_camera = Camera3D.new()
	_camera.current = true
	_camera.fov = 70.0
	_camera.far = [680.0, 1050.0, 1550.0, 2400.0][clampi(GameConfig.graphics_quality, 0, 3)]
	_spring_arm.add_child(_camera)


func start_match_spawn(c130_plane: Node3D) -> void:
	hp = 100.0
	armor = 50.0
	medkits = 2
	grenades = 2
	plane_node = c130_plane

	if GameConfig.play_role == "defend":
		var sx := GameConfig.my_location_spawn_x
		var sz := GameConfig.my_location_spawn_z
		global_position = _find_clear_ground_spawn(sx, sz)
		state = PlayState.ON_FOOT
		spawn_shield = 4.0
		if plane_node:
			plane_node.visible = true
			_setup_plane_flight(GameConfig.target_province, GameConfig.home_province)
		AudioManager.play_sfx("alert_raid", 0.9)
		AudioManager.set_loop_sound("")
	else:
		state = PlayState.IN_PLANE
		_setup_plane_flight(GameConfig.home_province, GameConfig.target_province)
		if plane_node:
			plane_node.visible = true
			global_position = plane_start
		AudioManager.set_loop_sound("plane_engine", 0.55)


func _find_clear_ground_spawn(x: float, z: float) -> Vector3:
	var fallback := SriLankaGeo.ground_spawn(x, z, 0.02)
	var space := get_world_3d().direct_space_state
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.42
	capsule.height = 1.78
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = capsule
	query.collision_mask = 1 | 4
	query.collide_with_bodies = true
	query.collide_with_areas = false
	for radius in [0.0, 3.0, 6.0, 9.0, 12.0, 16.0, 24.0, 32.0]:
		var directions := 1 if radius == 0.0 else 24
		for step in range(directions):
			var angle := TAU * float(step) / float(directions)
			var candidate := SriLankaGeo.ground_spawn(x + cos(angle) * radius, z + sin(angle) * radius, 0.02)
			query.transform = Transform3D(Basis.IDENTITY, candidate + Vector3(0, 0.90, 0))
			var hits := space.intersect_shape(query, 1)
			# A capsule entirely inside a hollow triangle shell misses its walls.
			var roof := PhysicsRayQueryParameters3D.create(candidate + Vector3.UP * 16.0, candidate + Vector3.UP * 0.1, 1)
			if hits.is_empty() and space.intersect_ray(roof).is_empty():
				var ray_origin := candidate + Vector3(0.45, 1.58, 0.0)
				var best_yaw := cam_yaw
				var best_camera_clearance := 0.0
				for yaw_step in range(16):
					var candidate_yaw := TAU * float(yaw_step) / 16.0
					var camera_direction := Basis.from_euler(Vector3(cam_pitch, candidate_yaw, 0)) * Vector3.BACK
					var ray := PhysicsRayQueryParameters3D.create(ray_origin, ray_origin + camera_direction * 4.2, 1)
					var ray_hit := space.intersect_ray(ray)
					var clearance := 4.2 if ray_hit.is_empty() else ray_origin.distance_to(ray_hit["position"])
					if clearance > best_camera_clearance:
						best_camera_clearance = clearance
						best_yaw = candidate_yaw
				if best_camera_clearance >= 2.5:
					cam_yaw = best_yaw
					return candidate
	# If the saved pin has no nearby clear camera lane, use the province spawn.
	# The province seed is deliberately kept away from dense building clusters.
	var province := GameConfig.home_province
	var info := SriLankaGeo.get_province_info(province)
	var seed_x := float(info.get("seed_x", x))
	var seed_z := float(info.get("seed_z", z))
	for radius in [24.0, 40.0, 64.0, 96.0, 128.0, 180.0, 240.0]:
		for step in range(32):
			var angle := TAU * float(step) / 32.0
			var candidate := SriLankaGeo.ground_spawn(seed_x + cos(angle) * radius, seed_z + sin(angle) * radius, 0.02)
			query.transform = Transform3D(Basis.IDENTITY, candidate + Vector3.UP * 0.90)
			if space.intersect_shape(query, 1).is_empty():
				cam_yaw = atan2(-cos(angle), -sin(angle))
				return candidate
	return fallback


func _setup_plane_flight(from_prov: String, to_prov: String) -> void:
	var p_from := SriLankaGeo.get_province_info(from_prov)
	var p_to := SriLankaGeo.get_province_info(to_prov)
	var fx := float(p_from.get("seed_x", -700.0))
	var fz := float(p_from.get("seed_z", -1400.0))
	var tx := float(p_to.get("seed_x", -500.0))
	var tz := float(p_to.get("seed_z", 1600.0))
	var dir := Vector2(tx - fx, tz - fz)
	if dir.length() < 50.0:
		dir = Vector2(0.2, 1.0)
	dir = dir.normalized()
	plane_start = Vector3(fx - dir.x * 220.0, 340.0, fz - dir.y * 220.0)
	# End the transport route inside the selected province. Extending several
	# hundred metres beyond a coastal seed was dropping players into the sea.
	plane_end = Vector3(tx, 340.0, tz)
	plane_t = 0.0
	plane_duration = clampf(plane_start.distance_to(plane_end) / 150.0, 14.0, 26.0)
	if state == PlayState.IN_PLANE:
		cam_yaw = atan2(-dir.x, -dir.y)
		cam_pitch = -0.35


func jump_from_plane() -> void:
	if state != PlayState.IN_PLANE:
		return
	state = PlayState.SKYDIVING
	velocity = Vector3(0.0, -16.0, 0.0)
	AudioManager.set_loop_sound("wind_skydive", 0.60)
	if _spring_arm:
		_spring_arm.spring_length = 6.0


func open_parachute() -> void:
	if state != PlayState.SKYDIVING:
		return
	state = PlayState.PARACHUTING
	if _parachute_vis:
		_parachute_vis.visible = true
	AudioManager.play_sfx("parachute_open", 0.9)
	AudioManager.set_loop_sound("wind_skydive", 0.25)


func request_jump() -> void:
	if state == PlayState.IN_PLANE:
		jump_from_plane()
	elif state == PlayState.SKYDIVING:
		open_parachute()
	elif state == PlayState.ON_FOOT:
		_jump_buffer = 0.16


func _physics_process(delta: float) -> void:
	if _dead_timer > 0.0:
		_dead_timer -= delta
		if _dead_timer <= 0.0:
			_respawn_at_my_location()
		return

	fire_cooldown = maxf(0.0, fire_cooldown - delta)
	spawn_shield = maxf(0.0, spawn_shield - delta)
	_jump_buffer = maxf(0.0, _jump_buffer - delta)
	_recoil_kick = maxf(0.0, _recoil_kick - delta * 6.0)

	if reload_timer > 0.0:
		reload_timer -= delta
		if reload_timer <= 0.0:
			_finish_reload()

	if _heal_timer > 0.0:
		_heal_timer -= delta
		if _heal_timer <= 0.0:
			hp = minf(max_hp, hp + 60.0)
			AudioManager.play_sfx("outpost_capture", 0.55, 1.35)

	# Gyroscope aim on Android when enabled
	if GameConfig.gyro_mode == 2 or (GameConfig.gyro_mode == 1 and is_ads):
		var gyro := Input.get_gyroscope()
		if gyro.length() > 0.002:
			var gyro_scale := GameConfig.sens_general / 100.0 if not is_ads else (GameConfig.sens_awm_scope if active_weapon == 2 else GameConfig.sens_red_dot) / 100.0
			cam_yaw += gyro.y * delta * 1.35 * gyro_scale
			var y_sign := -1.0 if GameConfig.invert_y else 1.0
			cam_pitch = clampf(cam_pitch + gyro.x * delta * 1.15 * y_sign * gyro_scale, -1.25, 1.15)

	# Update C-130 plane
	if plane_node and plane_node.visible:
		plane_t += delta / plane_duration
		if plane_t <= 1.0:
			var ppos := plane_start.lerp(plane_end, plane_t)
			plane_node.global_position = ppos
			var look_dir := (plane_end - plane_start).normalized()
			plane_node.look_at(ppos + look_dir, Vector3.UP)
			for pname in ["Prop1", "Prop2", "Prop3", "Prop4"]:
				var prop := plane_node.find_child(pname, true, false)
				if prop:
					prop.rotate_z(24.0 * delta)
		elif state == PlayState.IN_PLANE:
			jump_from_plane()

	match state:
		PlayState.IN_PLANE:
			if plane_node:
				global_position = plane_node.global_position + Vector3(0.0, -4.0, 0.0)
			if _spring_arm:
				_spring_arm.spring_length = 25.0
			_update_camera_rig(delta)

		PlayState.SKYDIVING:
			var inp := _get_move_vector()
			var fwd := Vector3(-sin(cam_yaw), 0.0, -cos(cam_yaw))
			var right := Vector3(cos(cam_yaw), 0.0, -sin(cam_yaw))
			var horiz := (fwd * -inp.y + right * inp.x) * 34.0
			velocity.x = horiz.x
			velocity.z = horiz.z
			velocity.y = move_toward(velocity.y, -44.0, 24.0 * delta)
			move_and_slide()
			var agl := global_position.y - SriLankaGeo.get_height_at(global_position.x, global_position.z)
			if agl <= 115.0:
				open_parachute()
			_update_camera_rig(delta)

		PlayState.PARACHUTING:
			var inp := _get_move_vector()
			var fwd := Vector3(-sin(cam_yaw), 0.0, -cos(cam_yaw))
			var right := Vector3(cos(cam_yaw), 0.0, -sin(cam_yaw))
			var glide_fwd := clampf(-inp.y, 0.2, 1.2)
			var horiz := fwd * (14.0 * glide_fwd) + right * (inp.x * 16.0)
			velocity.x = horiz.x
			velocity.z = horiz.z
			velocity.y = -11.0
			move_and_slide()
			var ground_y := SriLankaGeo.get_height_at(global_position.x, global_position.z)
			if is_on_floor() or global_position.y <= ground_y + 0.6:
				global_position.y = maxf(global_position.y, ground_y + 0.3)
				state = PlayState.ON_FOOT
				if _parachute_vis:
					_parachute_vis.visible = false
				AudioManager.set_loop_sound("")
				if _spring_arm:
					_spring_arm.spring_length = 4.2
			_update_camera_rig(delta)

		PlayState.ON_FOOT:
			_process_on_foot(delta)
			_update_camera_rig(delta)

		PlayState.IN_VEHICLE:
			if is_instance_valid(current_vehicle):
				var thr := veh_throttle
				var str_v := veh_steer
				if GameConfig.vehicle_ctrl_mode == 1 or absf(thr) < 0.01 and absf(str_v) < 0.01:
					var inp := _get_move_vector()
					if absf(inp.y) > 0.05 or absf(inp.x) > 0.05:
						thr = -inp.y
						str_v = inp.x
				current_vehicle.drive_step(thr, str_v, delta)
				global_position = current_vehicle.global_position + Vector3(0, 0.75, 0)
				if _visual_root:
					_visual_root.rotation.y = current_vehicle.rotation.y
			if _spring_arm:
				_spring_arm.spring_length = 7.4
			_update_camera_rig(delta)

	_animate_soldier(delta)
	_emit_hud_and_net()


func _process_on_foot(delta: float) -> void:
	var inp := _get_move_vector()
	# Auto-sprint when pushing virtual joystick far forward (or Sprint toggle!)
	var auto_spr := inp.y < -0.82
	var spd := 4.4 if is_crouched else (10.5 if (is_sprinting or auto_spr) and not is_ads else 7.4)
	var fwd := Vector3(-sin(cam_yaw), 0.0, -cos(cam_yaw))
	var right := Vector3(cos(cam_yaw), 0.0, -sin(cam_yaw))
	var move_dir := (fwd * -inp.y + right * inp.x)
	if move_dir.length() > 1.0:
		move_dir = move_dir.normalized()

	velocity.x = move_dir.x * spd
	velocity.z = move_dir.z * spd

	if is_on_floor():
		_coyote_timer = 0.12
	else:
		_coyote_timer = maxf(0.0, _coyote_timer - delta)

	if Input.is_action_just_pressed("jump"):
		_jump_buffer = 0.16

	if _jump_buffer > 0.0 and _coyote_timer > 0.0:
		velocity.y = 8.6
		_jump_buffer = 0.0
		_coyote_timer = 0.0
		is_crouched = false
	elif is_on_floor():
		velocity.y = -0.6
	else:
		velocity.y -= 23.0 * delta

	move_and_slide()

	var gh := SriLankaGeo.get_height_at(global_position.x, global_position.z)
	if global_position.y < maxf(0.15, gh):
		global_position.y = maxf(0.15, gh)
		velocity.y = maxf(0.0, velocity.y)

	if _blob_shadow:
		_blob_shadow.visible = (state == PlayState.ON_FOOT)
		_blob_shadow.global_position = Vector3(global_position.x, maxf(0.2, gh) + 0.05, global_position.z)

	if _visual_root:
		var target_yaw := cam_yaw if (is_ads or touch_firing or move_dir.length() < 0.1) else atan2(-move_dir.x, -move_dir.z)
		_visual_root.rotation.y = lerp_angle(_visual_root.rotation.y, target_yaw, 16.0 * delta)

	if is_on_floor() and Vector2(velocity.x, velocity.z).length() > 2.2:
		_step_timer += delta * (spd / 5.5)
		if _step_timer >= 0.42:
			_step_timer = 0.0
			AudioManager.play_sfx("footstep", 0.35, randf_range(0.92, 1.08))

	if touch_firing:
		try_fire()


func _update_camera_rig(delta: float) -> void:
	if not _cam_pivot or not _camera:
		return
	_cam_pivot.rotation.y = cam_yaw
	_cam_pivot.rotation.x = clampf(cam_pitch + _recoil_kick, -1.25, 1.15)
	_cam_pivot.position.y = 1.14 if is_crouched else 1.58

	var target_fov := 70.0
	if state == PlayState.ON_FOOT:
		if is_ads:
			target_fov = float(WEAPONS[active_weapon]["fov"])
		elif (is_sprinting or touch_move.y < -0.82) and Vector2(velocity.x, velocity.z).length() > 8.0:
			target_fov = 76.0
	_camera.fov = lerpf(_camera.fov, target_fov, 14.0 * delta)
	if state == PlayState.ON_FOOT and _spring_arm:
		_spring_arm.spring_length = lerpf(_spring_arm.spring_length, 2.0 if is_ads else 4.1, 13.0 * delta)


func _animate_soldier(delta: float) -> void:
	if _blob_shadow:
		_blob_shadow.visible = (state == PlayState.ON_FOOT and is_on_floor())
	if not _soldier_model:
		return
	_soldier_model.visible = state != PlayState.IN_PLANE
	var speed2d := Vector2(velocity.x, velocity.z).length()
	if _anim_player:
		var target_anim := "rifle_idle"
		if state == PlayState.SKYDIVING or state == PlayState.PARACHUTING or (state == PlayState.ON_FOOT and not is_on_floor()):
			target_anim = "pistol_jump"
		elif is_crouched:
			target_anim = "rifle_idle_crouching"
		elif speed2d > 0.6:
			var yaw_b := Basis(Vector3.UP, cam_yaw)
			var fwd_dir := -yaw_b.z
			var right_dir := yaw_b.x
			var f_dot := Vector2(velocity.x, velocity.z).normalized().dot(Vector2(fwd_dir.x, fwd_dir.z))
			var r_dot := Vector2(velocity.x, velocity.z).normalized().dot(Vector2(right_dir.x, right_dir.z))
			if f_dot > 0.45:
				target_anim = "rifle_run_forward_right" if r_dot > 0.4 else ("rifle_run_forward_left" if r_dot < -0.4 else "rifle_run_forward")
			elif f_dot < -0.45:
				target_anim = "rifle_run_backward_right" if r_dot > 0.4 else ("rifle_run_backward_left" if r_dot < -0.4 else "rifle_run_backward")
			else:
				target_anim = "rifle_run_right" if r_dot >= 0.0 else "rifle_run_left"
		elif is_ads or touch_firing:
			target_anim = "rifle_idle_aiming"
		if GameConfig.appearance != 0:
			target_anim = Wardrobe.motion(target_anim, speed2d)
		if _anim_player.has_animation(target_anim) and _anim_player.current_animation != target_anim:
			_anim_player.play(target_anim, 0.15)
		return
	if _limb_nodes.is_empty():
		return
	var arm_l: Node3D = _limb_nodes.get("ArmL")
	var arm_r: Node3D = _limb_nodes.get("ArmR")
	var leg_l: Node3D = _limb_nodes.get("LegL")
	var leg_r: Node3D = _limb_nodes.get("LegR")
	var torso: Node3D = _limb_nodes.get("Torso")

	if state == PlayState.IN_VEHICLE:
		_soldier_model.position.y = -0.35
		if leg_l: leg_l.rotation = Vector3(-1.35, 0, 0)
		if leg_r: leg_r.rotation = Vector3(-1.35, 0, 0)
		if arm_l: arm_l.rotation = Vector3(-1.1, 0, 0.25)
		if arm_r: arm_r.rotation = Vector3(-1.1, 0, -0.25)
		return

	_soldier_model.position.y = -0.25 if is_crouched else 0.0
	if state == PlayState.SKYDIVING:
		if arm_l: arm_l.rotation = Vector3(0.4, 0, -1.1)
		if arm_r: arm_r.rotation = Vector3(0.4, 0, 1.1)
		if leg_l: leg_l.rotation = Vector3(-0.3, 0, -0.2)
		if leg_r: leg_r.rotation = Vector3(-0.3, 0, 0.2)
	elif state == PlayState.PARACHUTING:
		if arm_l: arm_l.rotation = Vector3(-2.4, 0, -0.25)
		if arm_r: arm_r.rotation = Vector3(-2.4, 0, 0.25)
		if leg_l: leg_l.rotation = Vector3(0.35, 0, 0)
		if leg_r: leg_r.rotation = Vector3(0.15, 0, 0)
	else:
		if speed2d > 0.6:
			_walk_phase += delta * speed2d * 1.45
		else:
			_walk_phase = 0.0
		var swing := sin(_walk_phase) * (0.68 if speed2d > 0.6 else 0.0)
		if leg_l: leg_l.rotation.x = swing
		if leg_r: leg_r.rotation.x = -swing
		if reload_timer > 0.0:
			if arm_l: arm_l.rotation = Vector3(1.15 + sin(_walk_phase * 4.0) * 0.2, -0.35, 0.25)
			if arm_r: arm_r.rotation = Vector3(1.05, 0, -0.1)
		else:
			if arm_l: arm_l.rotation = Vector3(1.08, -0.42, 0.24)
			if arm_r: arm_r.rotation = Vector3(1.38 - cam_pitch * 0.55 if (is_ads or touch_firing) else 1.12, 0.1, 0.0)
		if torso: torso.position.y = 0.64 if is_crouched else 0.88


func add_look_delta(dx: float, dy: float) -> void:
	var raw_sens: float = GameConfig.sens_general
	if state == PlayState.IN_PLANE or state == PlayState.SKYDIVING or state == PlayState.PARACHUTING:
		raw_sens = GameConfig.sens_free_look
	elif is_ads:
		raw_sens = GameConfig.sens_awm_scope if active_weapon == 2 else GameConfig.sens_red_dot
	var scale := (raw_sens / 100.0) * 0.0044
	var y_sign := -1.0 if GameConfig.invert_y else 1.0
	cam_yaw -= dx * scale
	cam_pitch = clampf(cam_pitch - dy * scale * y_sign, -1.25, 1.15)


func _get_move_vector() -> Vector2:
	var kv := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	if touch_move.length() > 0.05:
		return touch_move
	return kv


func select_weapon(idx: int) -> void:
	if idx < 0 or idx >= WEAPONS.size():
		return
	active_weapon = idx
	reload_timer = 0.0
	_refresh_weapon_mesh()
	AudioManager.play_sfx("ui_click", 0.5)


func _refresh_weapon_mesh() -> void:
	for i in range(_weapon_meshes.size()):
		_weapon_meshes[i].visible = (i == active_weapon)


func start_reload() -> void:
	if reload_timer > 0.0:
		return
	var max_m := int(WEAPONS[active_weapon]["mag"])
	if ammo_mag[active_weapon] >= max_m or ammo_res[active_weapon] <= 0:
		return
	reload_timer = 1.15
	AudioManager.play_sfx("reload", 0.8)


func _finish_reload() -> void:
	var max_m := int(WEAPONS[active_weapon]["mag"])
	var need := max_m - ammo_mag[active_weapon]
	var take := mini(need, ammo_res[active_weapon])
	ammo_mag[active_weapon] += take
	ammo_res[active_weapon] -= take


func try_fire() -> void:
	if state != PlayState.ON_FOOT or fire_cooldown > 0.0 or reload_timer > 0.0:
		return
	if ammo_mag[active_weapon] <= 0:
		fire_cooldown = 0.25
		AudioManager.play_sfx("empty_click", 0.6)
		start_reload()
		return

	_heal_timer = 0.0
	var w: Dictionary = WEAPONS[active_weapon]
	ammo_mag[active_weapon] -= 1
	var recoil_up := 0.022 if active_weapon == 2 else (0.008 if is_ads else 0.012)
	cam_pitch = clampf(cam_pitch + recoil_up, -1.25, 1.15)
	cam_yaw += randf_range(-0.004, 0.004)
	fire_cooldown = float(w["rate"])
	AudioManager.play_sfx(str(w["sfx"]), 0.9, randf_range(0.96, 1.04))
	if _muzzle_fx:
		_muzzle_fx.restart()

	_recoil_kick = minf(0.14, _recoil_kick + (0.045 if active_weapon == 2 else 0.015))
	_perform_ballistic_raycast(float(w["dmg"]), float(w["range"]), str(w["name"]))


func _spawn_bullet_tracer(from_p: Vector3, to_p: Vector3) -> void:
	var dist := from_p.distance_to(to_p)
	if dist < 1.5 or not is_inside_tree():
		return
	var seg_len := minf(dist, 95.0)
	var mid := from_p.lerp(to_p, 0.5 * (seg_len / dist))
	var tracer := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.035, 0.035, seg_len)
	tracer.mesh = bm
	var tmat := StandardMaterial3D.new()
	tmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tmat.albedo_color = Color(1.0, 0.88, 0.35, 0.92)
	tmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	tracer.material_override = tmat
	get_tree().current_scene.add_child(tracer)
	tracer.global_position = mid
	tracer.look_at(to_p, Vector3.UP)
	get_tree().create_timer(0.065).timeout.connect(func():
		if is_instance_valid(tracer): tracer.queue_free()
	)


func _perform_ballistic_raycast(dmg: float, max_range: float, wname: String) -> void:
	if not _camera:
		return
	var space := get_world_3d().direct_space_state
	var cam_origin := _camera.global_position
	var cam_dir := -_camera.global_transform.basis.z

	# Parallax-free Step 1: find true aim target ahead of the player (skip objects behind/beside camera)
	var cam_start := cam_origin + cam_dir * 3.2
	var cam_q := PhysicsRayQueryParameters3D.create(cam_start, cam_origin + cam_dir * max_range)
	cam_q.exclude = [self]
	cam_q.collision_mask = 1 | 2 | 4
	var cam_hit := space.intersect_ray(cam_q)
	var aim_point := cam_origin + cam_dir * max_range if cam_hit.is_empty() else Vector3(cam_hit["position"])

	# Mobile Aim Assist cone (Off / Precision / Full Default)
	if GameConfig.aim_assist_mode > 0:
		var cone := 0.996 if GameConfig.aim_assist_mode == 2 else 0.9985
		var best_dot := cone
		for bot in get_tree().get_nodes_in_group("combat_targets"):
			if not is_instance_valid(bot) or bot == self:
				continue
			if bot.has_method("get_province_id") and bot.get_province_id() == GameConfig.home_province:
				continue
			if float(bot.get("hp")) <= 0.0:
				continue
			var tp: Vector3 = bot.global_position + Vector3(0, 1.32, 0)
			var to_t := (tp - cam_origin).normalized()
			var d := cam_dir.dot(to_t)
			if d > best_dot and cam_origin.distance_to(tp) < max_range:
				best_dot = d
				aim_point = tp

	# Step 2: Raycast from player eyes/muzzle to aim_point
	var muzzle_origin := global_position + Vector3(0.0, 1.15 if is_crouched else 1.48, 0.0)
	var shot_dir := (aim_point - muzzle_origin).normalized()
	var query := PhysicsRayQueryParameters3D.create(muzzle_origin, muzzle_origin + shot_dir * max_range)
	query.exclude = [self]
	query.collision_mask = 1 | 2 | 4
	var hit := space.intersect_ray(query)
	var end_pt := aim_point
	if not hit.is_empty():
		end_pt = hit["position"]
	_spawn_bullet_tracer(muzzle_origin, end_pt)
	if not hit.is_empty():
		var collider = hit["collider"]
		var is_head := false
		if collider is Node and collider.has_method("take_damage"):
			var rel_y: float = end_pt.y - collider.global_position.y
			is_head = rel_y > 1.38
			var final_dmg := dmg * (1.8 if is_head else 1.0)
			collider.take_damage(final_dmg, is_head, GameConfig.player_name, GameConfig.home_province, wname)
			AudioManager.play_sfx("headshot" if is_head else "hitmarker", 0.95)
			hud_updated.emit({"hit_event": true, "is_headshot": is_head})
			damage_popup.emit(end_pt, int(round(final_dmg)), is_head)
		elif collider is Node and collider.has_meta("remote_peer_id"):
			var rpid := int(collider.get_meta("remote_peer_id"))
			is_head = (end_pt.y - collider.global_position.y) > 1.38
			var final_dmg := dmg * (1.8 if is_head else 1.0)
			NetworkManager.report_hit_to_server(rpid, final_dmg, is_head, wname)
			AudioManager.play_sfx("headshot" if is_head else "hitmarker", 0.95)
			hud_updated.emit({"hit_event": true, "is_headshot": is_head})
			damage_popup.emit(end_pt, int(round(final_dmg)), is_head)
		_spawn_impact_sparks(end_pt)

	_spawn_tracer(muzzle_origin + shot_dir * 0.7, end_pt)


func _spawn_impact_sparks(pos: Vector3) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var sp := CPUParticles3D.new()
	sp.emitting = true
	sp.one_shot = true
	sp.amount = 8
	sp.lifetime = 0.22
	sp.explosiveness = 1.0
	sp.initial_velocity_min = 3.0
	sp.initial_velocity_max = 7.0
	sp.color = Color(1.0, 0.75, 0.35)
	var m := SphereMesh.new()
	m.radius = 0.04
	m.height = 0.08
	sp.mesh = m
	get_tree().current_scene.add_child(sp)
	sp.global_position = pos
	get_tree().create_timer(0.3).timeout.connect(sp.queue_free)


func _spawn_tracer(a: Vector3, b: Vector3) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var mi := MeshInstance3D.new()
	var im := ImmediateMesh.new()
	im.surface_begin(Mesh.PRIMITIVE_LINES)
	im.surface_add_vertex(a)
	im.surface_add_vertex(b)
	im.surface_end()
	mi.mesh = im
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1.0, 0.90, 0.45, 0.9)
	mi.material_override = mat
	get_tree().current_scene.add_child(mi)
	get_tree().create_timer(0.06).timeout.connect(mi.queue_free)


func use_medkit() -> void:
	if medkits <= 0 or hp >= max_hp or _heal_timer > 0.0 or state != PlayState.ON_FOOT:
		return
	medkits -= 1
	_heal_timer = 1.8
	AudioManager.play_sfx("ui_click", 0.6)


func throw_grenade() -> void:
	if grenades <= 0 or not _camera or state != PlayState.ON_FOOT:
		return
	grenades -= 1
	var start_pos := global_position + Vector3(0, 1.5, 0)
	var throw_dir := (-_camera.global_transform.basis.z + Vector3(0, 0.28, 0)).normalized()
	var g_vis: Node3D = null
	if ResourceLoader.exists("res://assets/models/grenade.gltf"):
		g_vis = (load("res://assets/models/grenade.gltf") as PackedScene).instantiate()
		get_tree().current_scene.add_child(g_vis)
		g_vis.global_position = start_pos

	# Parabolic 0.95s animated throw
	var vel := throw_dir * 20.0
	var tw := get_tree().create_tween()
	tw.tween_method(func(t: float):
		if is_instance_valid(g_vis):
			var p := start_pos + vel * t + Vector3(0, -0.5 * 14.0 * t * t, 0)
			var gh := SriLankaGeo.get_height_at(p.x, p.z)
			p.y = maxf(p.y, gh + 0.12)
			g_vis.global_position = p
			g_vis.rotate_x(0.25)
	, 0.0, 0.95, 0.95)
	tw.tween_callback(func():
		var blast_pos := start_pos + vel * 0.95 + Vector3(0, -0.5 * 14.0 * 0.9025, 0)
		blast_pos.y = maxf(blast_pos.y, SriLankaGeo.get_height_at(blast_pos.x, blast_pos.z) + 0.2)
		if is_instance_valid(g_vis):
			blast_pos = g_vis.global_position
			g_vis.queue_free()
		_spawn_explosion_fx(blast_pos)
		AudioManager.play_sfx_3d("explosion", blast_pos, 240.0, 1.0)
		for b in get_tree().get_nodes_in_group("combat_targets"):
			if is_instance_valid(b) and b.global_position.distance_to(blast_pos) < 13.0:
				var d: float = (1.0 - float(b.global_position.distance_to(blast_pos)) / 13.0) * 125.0
				b.take_damage(d, false, GameConfig.player_name, GameConfig.home_province, "Frag Grenade")
	)


func _spawn_explosion_fx(pos: Vector3) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var ex := CPUParticles3D.new()
	ex.emitting = true
	ex.one_shot = true
	ex.amount = 24
	ex.lifetime = 0.55
	ex.explosiveness = 1.0
	ex.initial_velocity_min = 6.0
	ex.initial_velocity_max = 15.0
	ex.color = Color(1.0, 0.45, 0.12)
	var sm := SphereMesh.new()
	sm.radius = 0.28
	sm.height = 0.56
	ex.mesh = sm
	get_tree().current_scene.add_child(ex)
	ex.global_position = pos
	get_tree().create_timer(0.8).timeout.connect(ex.queue_free)


func collect_pickup(ptype: String) -> bool:
	AudioManager.play_sfx("ui_click", 0.7, 1.2)
	match ptype:
		"medkit":
			medkits += 1
			return true
		"armor":
			if armor >= max_armor:
				return false
			armor = minf(max_armor, armor + 50.0)
			return true
		"ammo":
			ammo_res[0] += 45
			ammo_res[1] += 45
			ammo_res[2] += 10
			return true
		"airdrop":
			armor = max_armor
			medkits += 2
			grenades += 2
			ammo_res[0] += 90
			ammo_res[2] += 15
			score += 25
			return true
	return false


func try_manual_pickup() -> void:
	for pk in get_tree().get_nodes_in_group("loot_pickups"):
		if is_instance_valid(pk) and pk.global_position.distance_to(global_position) < 3.5:
			if pk.has_method("manual_collect") and pk.manual_collect(self):
				break


func toggle_vehicle() -> void:
	if state == PlayState.IN_VEHICLE:
		if is_instance_valid(current_vehicle):
			current_vehicle.driver = null
			global_position = current_vehicle.global_position + Vector3(2.4, 0.5, 0)
		current_vehicle = null
		veh_throttle = 0.0
		veh_steer = 0.0
		state = PlayState.ON_FOOT
		AudioManager.set_loop_sound("")
		if _spring_arm:
			_spring_arm.spring_length = 4.2
		return

	if state != PlayState.ON_FOOT:
		return
	var best_v: Node3D = null
	var best_d := 6.5
	for v in get_tree().get_nodes_in_group("vehicles"):
		if is_instance_valid(v):
			var d := global_position.distance_to(v.global_position)
			if d < best_d:
				best_d = d
				best_v = v
	if best_v:
		current_vehicle = best_v
		current_vehicle.driver = self
		state = PlayState.IN_VEHICLE
		var snd := "bus_engine" if best_v.vehicle_type == "express_bus" else "tuktuk_engine"
		AudioManager.set_loop_sound(snd, 0.5)


func take_damage(amount: float, _is_head: bool, killer_name: String, _killer_prov: String, _weapon: String) -> void:
	if spawn_shield > 0.0 or _dead_timer > 0.0:
		return
	var absorbed := minf(armor, amount * 0.45)
	armor -= absorbed
	hp -= (amount - absorbed)
	hud_updated.emit({"damaged": true})
	if hp <= 0.0:
		hp = 0.0
		_dead_timer = 3.0
		touch_firing = false
		_heal_timer = 0.0
		if state == PlayState.IN_VEHICLE:
			toggle_vehicle()
		player_eliminated.emit(killer_name, 3.0)


func _respawn_at_my_location() -> void:
	hp = 100.0
	armor = 50.0
	spawn_shield = 4.0
	var rx := GameConfig.my_location_spawn_x
	var rz := GameConfig.my_location_spawn_z
	global_position = SriLankaGeo.ground_spawn(rx, rz, 0.6)
	state = PlayState.ON_FOOT


func get_province_id() -> String:
	return GameConfig.home_province


func _emit_hud_and_net() -> void:
	var near_veh := false
	if state == PlayState.ON_FOOT:
		for v in get_tree().get_nodes_in_group("vehicles"):
			if is_instance_valid(v) and global_position.distance_to(v.global_position) < 6.5:
				near_veh = true
				break
	var state_flags := state | (NetworkManager.CROUCH_FLAG if is_crouched else 0)
	if state == PlayState.ON_FOOT and not is_on_floor():
		state_flags |= NetworkManager.JUMP_FLAG
	NetworkManager.push_local_state(global_position, cam_yaw, cam_pitch, hp, state_flags, active_weapon, Vector2(velocity.x, velocity.z).length())

	hud_updated.emit({
		"hp": hp,
		"armor": armor,
		"medkits": medkits,
		"grenades": grenades,
		"kills": kills,
		"headshots": headshots,
		"score": score,
		"state": state,
		"ammo_mag": ammo_mag[active_weapon],
		"ammo_res": ammo_res[active_weapon],
		"weapon_name": WEAPONS[active_weapon]["name"],
		"weapon_idx": active_weapon,
		"is_ads": is_ads,
		"is_crouched": is_crouched,
		"is_sprinting": is_sprinting or (touch_move.y < -0.82),
		"near_vehicle": near_veh,
		"veh_speed": int(absf(current_vehicle.current_speed) * 3.6) if is_instance_valid(current_vehicle) else 0,
		"agl": maxf(0.0, global_position.y - SriLankaGeo.get_height_at(global_position.x, global_position.z)),
		"pos": global_position,
		"yaw": cam_yaw,
		"reloading": reload_timer > 0.0,
		"reload_pct": 1.0 - (reload_timer / 1.15) if reload_timer > 0.0 else 0.0,
		"healing": _heal_timer > 0.0,
		"heal_pct": 1.0 - (_heal_timer / 1.8) if _heal_timer > 0.0 else 0.0,
	})
