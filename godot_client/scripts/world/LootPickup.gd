extends Area3D
## Interactive 3D Ground Loot Pickup (Medkit, Armor Vest, Ammo, Supply Airdrop).

signal picked_up(pickup_type: String)

@export var pickup_type: String = "ammo"  # "medkit", "armor", "ammo", "airdrop"
var _vis: Node3D
var _active: bool = true
var _respawn_t: float = 0.0
var _t: float = 0.0


func _ready() -> void:
	collision_layer = 8
	collision_mask = 2
	add_to_group("loot_pickups")

	var cs := CollisionShape3D.new()
	var sph := SphereShape3D.new()
	sph.radius = 2.4
	cs.shape = sph
	add_child(cs)

	if DisplayServer.get_name() != "headless":
		var models := {
			"medkit": "res://assets/models/pickup_medkit.gltf",
			"armor": "res://assets/models/pickup_armor.gltf",
			"ammo": "res://assets/models/pickup_ammo.gltf",
			"airdrop": "res://assets/models/airdrop_crate.gltf",
		}
		var path: String = models.get(pickup_type, "res://assets/models/pickup_ammo.gltf")
		if ResourceLoader.exists(path):
			_vis = (load(path) as PackedScene).instantiate()
			_vis.position.y = 0.35
			add_child(_vis)

		# Subtle glowing ground beacon ring
		var ring := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 1.05 if pickup_type == "airdrop" else 0.65
		cm.bottom_radius = cm.top_radius
		cm.height = 0.05
		ring.mesh = cm
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		var col := Color(0.2, 0.95, 0.45, 0.5) if pickup_type == "medkit" else (Color(0.25, 0.65, 1.0, 0.5) if pickup_type == "armor" else (Color(1.0, 0.3, 0.2, 0.65) if pickup_type == "airdrop" else Color(1.0, 0.85, 0.25, 0.45)))
		mat.albedo_color = col
		ring.material_override = mat
		add_child(ring)

	body_entered.connect(_on_body_entered)


func _process(delta: float) -> void:
	if not _active:
		_respawn_t -= delta
		if _respawn_t <= 0.0:
			_active = true
			visible = true
		return
	if _vis:
		_t += delta
		_vis.rotation.y += delta * 1.8
		_vis.position.y = 0.35 + sin(_t * 3.2) * 0.12


func _on_body_entered(body: Node3D) -> void:
	if not _active or not GameConfig.auto_pickup:
		return
	if body.is_in_group("players") and body.has_method("collect_pickup"):
		if body.collect_pickup(pickup_type):
			_consume()


func manual_collect(player: Node3D) -> bool:
	if not _active:
		return false
	if player.has_method("collect_pickup") and player.collect_pickup(pickup_type):
		_consume()
		return true
	return false


func _consume() -> void:
	_active = false
	visible = false
	_respawn_t = 35.0
	picked_up.emit(pickup_type)
