extends CharacterBody3D
## Driveable Sri Lankan Vehicles (Tuk-Tuk, CTB Express Bus, Trail Bike) with spinning wheels & horn.

@export var vehicle_type: String = "tuktuk"  # "tuktuk", "express_bus", "trail_bike"
@export var vehicle_id: String = ""

var max_speed: float = 24.0
var accel: float = 18.0
var turn_speed: float = 2.4
var current_speed: float = 0.0
var driver: Node3D = null

var _wheels: Array[Node3D] = []
var _horn_cooldown: float = 0.0


func _ready() -> void:
	collision_layer = 4
	collision_mask = 1
	add_to_group("vehicles")

	match vehicle_type:
		"tuktuk":
			max_speed = 24.0
			accel = 20.0
			turn_speed = 2.8
		"trail_bike":
			max_speed = 30.0
			accel = 26.0
			turn_speed = 3.1
		"express_bus":
			max_speed = 22.0
			accel = 12.0
			turn_speed = 1.5

	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(2.4, 2.2, 7.6) if vehicle_type == "express_bus" else (Vector3(0.9, 1.3, 2.0) if vehicle_type == "trail_bike" else Vector3(1.5, 1.8, 2.6))
	cs.shape = box
	cs.position.y = box.size.y * 0.5
	add_child(cs)

	if DisplayServer.get_name() != "headless":
		var path := "res://assets/models/%s.gltf" % vehicle_type
		if ResourceLoader.exists(path):
			var sc := (load(path) as PackedScene).instantiate()
			add_child(sc)
			_collect_wheels(sc)


func _collect_wheels(node: Node) -> void:
	for ch in node.get_children():
		if "Wheel" in ch.name and ch is Node3D:
			_wheels.append(ch)
		_collect_wheels(ch)


func drive_step(throttle: float, steer: float, delta: float) -> void:
	_horn_cooldown = maxf(0.0, _horn_cooldown - delta)
	var target := throttle * max_speed
	current_speed = move_toward(current_speed, target, accel * delta)
	if absf(current_speed) > 0.6:
		var dir_sign := 1.0 if current_speed >= 0.0 else -1.0
		rotation.y -= steer * turn_speed * dir_sign * delta * clampf(absf(current_speed) / 8.0, 0.35, 1.0)

	var fwd := -transform.basis.z
	velocity.x = fwd.x * current_speed
	velocity.z = fwd.z * current_speed
	if not is_on_floor():
		velocity.y -= 24.0 * delta
	else:
		velocity.y = -1.0

	move_and_slide()
	# Keep securely above ocean floor / terrain
	var gh := SriLankaGeo.get_height_at(global_position.x, global_position.z)
	if global_position.y < maxf(0.5, gh):
		global_position.y = maxf(0.5, gh)

	for w in _wheels:
		w.rotate_x(-current_speed * delta * 2.4)


func honk_horn() -> void:
	if _horn_cooldown > 0.0:
		return
	_horn_cooldown = 0.85
	AudioManager.play_sfx_3d("tuktuk_horn", global_position, 160.0, 0.95)
