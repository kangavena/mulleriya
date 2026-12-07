extends Area3D
## Strategic Outpost Beacon: captures when attacking/defending players hold inside 14m radius.

@export var outpost_id: String = ""
@export var outpost_name: String = ""
@export var owner_province: String = "basnahira"

var capturing_province: String = ""
var capture_progress: float = 0.0  # 0..1 (15s capture for punchy mobile matches)
var _flag_mesh: MeshInstance3D
var _beacon_ring: MeshInstance3D


func _ready() -> void:
	collision_layer = 0
	collision_mask = 2  # Player bodies layer 2
	var cs := CollisionShape3D.new()
	var sph := SphereShape3D.new()
	sph.radius = 15.0
	cs.shape = sph
	add_child(cs)

	if DisplayServer.get_name() != "headless":
		_beacon_ring = MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 14.5
		cyl.bottom_radius = 14.5
		cyl.height = 0.15
		_beacon_ring.mesh = cyl
		_beacon_ring.position.y = 0.25
		var mat := StandardMaterial3D.new()
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.albedo_color = _get_prov_color(owner_province, 0.28)
		mat.emission_enabled = true
		mat.emission = _get_prov_color(owner_province, 1.0)
		mat.emission_energy_multiplier = 0.65
		_beacon_ring.material_override = mat
		add_child(_beacon_ring)
		_flag_mesh = _find_flag_mesh(self)
		_refresh_flag_color()

	NetworkManager.outpost_state_received.connect(_on_net_outpost_state)


func _process(delta: float) -> void:
	if NetworkManager.is_online and not multiplayer.is_server():
		return
	var bodies := get_overlapping_bodies()
	var counts: Dictionary = {}
	for b in bodies:
		if b.has_method("get_province_id") and float(b.get("hp")) > 0.0:
			var pid: String = b.get_province_id()
			counts[pid] = int(counts.get(pid, 0)) + 1

	if counts.is_empty():
		capture_progress = maxf(0.0, capture_progress - delta * 0.04)
		return

	# Find dominant province inside zone
	var best_prov := ""
	var best_cnt := 0
	for p in counts.keys():
		if counts[p] > best_cnt:
			best_cnt = counts[p]
			best_prov = p

	if best_prov != "" and best_prov != owner_province:
		if capturing_province != best_prov:
			capturing_province = best_prov
			capture_progress = 0.0
		capture_progress += delta / 14.0
		if capture_progress >= 1.0:
			owner_province = best_prov
			capturing_province = ""
			capture_progress = 0.0
			_refresh_flag_color()
			AudioManager.play_sfx_3d("outpost_capture", global_position, 200.0)
			NetworkManager.submit_war_points(owner_province, 50)
			if NetworkManager.is_online and multiplayer.is_server():
				NetworkManager._rpc_sync_outpost.rpc(outpost_id, owner_province, 0.0)
			else:
				NetworkManager.outpost_state_received.emit(outpost_id, owner_province, 0.0)


func _on_net_outpost_state(oid: String, new_owner: String, prog: float) -> void:
	if oid != outpost_id:
		return
	owner_province = new_owner
	capture_progress = prog
	_refresh_flag_color()


func _refresh_flag_color() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var col := _get_prov_color(owner_province, 1.0)
	if _beacon_ring and _beacon_ring.material_override is StandardMaterial3D:
		var bm := _beacon_ring.material_override as StandardMaterial3D
		bm.albedo_color = Color(col.r, col.g, col.b, 0.28)
		bm.emission = col
	if _flag_mesh:
		var fm := StandardMaterial3D.new()
		fm.albedo_color = col
		fm.emission_enabled = true
		fm.emission = col
		fm.emission_energy_multiplier = 0.4
		_flag_mesh.material_override = fm


func _get_prov_color(pid: String, alpha: float) -> Color:
	var info := SriLankaGeo.get_province_info(pid)
	var c := Color(str(info.get("color", "#F59E0B")))
	c.a = alpha
	return c


func _find_flag_mesh(n: Node) -> MeshInstance3D:
	for ch in n.get_children():
		if "FlagBanner" in ch.name and ch is MeshInstance3D:
			return ch
		var r := _find_flag_mesh(ch)
		if r:
			return r
	return null
