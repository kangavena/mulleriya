extends Node
## Authentic Sri Lanka island geographic dataset: O(1) bilinear terrain height,
## 9 provinces lookup, landmarks, outposts, trees, and vehicles.

var world_w: float = 2400.0
var world_h: float = 4000.0
var grid_nx: int = 241
var grid_nz: int = 401
var heights: PackedFloat32Array = PackedFloat32Array()

var provinces: Array = []
var landmarks: Array = []
var trees: Array = []
var vehicles: Array = []
var prov_lookup_w: int = 120
var prov_lookup_h: int = 200
var prov_lookup: PackedInt32Array = PackedInt32Array()


func _ready() -> void:
	_load_world_data()


func _load_world_data() -> void:
	var jf := FileAccess.open("res://assets/data/srilanka_world.json", FileAccess.READ)
	if jf:
		var parsed: Variant = JSON.parse_string(jf.get_as_text())
		if parsed is Dictionary:
			world_w = float(parsed.get("world_w", 2400.0))
			world_h = float(parsed.get("world_h", 4000.0))
			grid_nx = int(parsed.get("grid_nx", 241))
			grid_nz = int(parsed.get("grid_nz", 401))
			provinces = parsed.get("provinces", [])
			landmarks = parsed.get("landmarks", [])
			trees = parsed.get("trees", [])
			vehicles = parsed.get("vehicles", [])
			prov_lookup_w = int(parsed.get("prov_lookup_w", 120))
			prov_lookup_h = int(parsed.get("prov_lookup_h", 200))
			var pl: Array = parsed.get("prov_lookup", [])
			prov_lookup.resize(pl.size())
			for i in range(pl.size()):
				prov_lookup[i] = int(pl[i])

	var bf := FileAccess.open("res://assets/data/srilanka_heightmap.bin", FileAccess.READ)
	if bf:
		var _nx := bf.get_32()
		var _nz := bf.get_32()
		var _ww := bf.get_float()
		var _wh := bf.get_float()
		var count := grid_nx * grid_nz
		var raw := bf.get_buffer(count * 4)
		heights = raw.to_float32_array()


func get_height_at(x: float, z: float) -> float:
	if heights.is_empty():
		return 6.0
	var fx := clampf((x + world_w * 0.5) / world_w * float(grid_nx - 1), 0.0, float(grid_nx - 1))
	var fz := clampf((z + world_h * 0.5) / world_h * float(grid_nz - 1), 0.0, float(grid_nz - 1))
	var x0 := int(floor(fx))
	var z0 := int(floor(fz))
	var x1 := mini(x0 + 1, grid_nx - 1)
	var z1 := mini(z0 + 1, grid_nz - 1)
	var tx := fx - float(x0)
	var tz := fz - float(z0)
	var h00 := heights[z0 * grid_nx + x0]
	var h10 := heights[z0 * grid_nx + x1]
	var h01 := heights[z1 * grid_nx + x0]
	var h11 := heights[z1 * grid_nx + x1]
	var h0 := lerpf(h00, h10, tx)
	var h1 := lerpf(h01, h11, tx)
	return lerpf(h0, h1, tz)


func get_province_index_at(x: float, z: float) -> int:
	if prov_lookup.is_empty():
		return -1
	var ix := clampi(int(round((x + world_w * 0.5) / world_w * float(prov_lookup_w - 1))), 0, prov_lookup_w - 1)
	var iz := clampi(int(round((z + world_h * 0.5) / world_h * float(prov_lookup_h - 1))), 0, prov_lookup_h - 1)
	return prov_lookup[iz * prov_lookup_w + ix]


func get_province_id_at(x: float, z: float) -> String:
	var idx := get_province_index_at(x, z)
	if idx >= 0 and idx < provinces.size():
		return str(provinces[idx]["id"])
	return ""


func get_province_info(prov_id: String) -> Dictionary:
	for p in provinces:
		if str(p["id"]) == prov_id:
			return p
	return provinces[0] if not provinces.is_empty() else {}


func get_province_display_name(prov_id: String) -> String:
	var p := get_province_info(prov_id)
	if p.is_empty():
		return prov_id
	var key := "name_" + GameConfig.language
	return str(p.get(key, p.get("name_en", prov_id)))


func get_landmark_display_name(lm: Dictionary) -> String:
	var key := "name_" + GameConfig.language
	return str(lm.get(key, lm.get("name_en", "Landmark")))


func get_landmarks_for_province(prov_id: String) -> Array:
	var res := []
	for lm in landmarks:
		if str(lm["province"]) == prov_id:
			res.append(lm)
	return res


func get_nearest_landmark(x: float, z: float) -> Dictionary:
	var best := {}
	var best_d2 := 1e12
	for lm in landmarks:
		var dx := float(lm["x"]) - x
		var dz := float(lm["z"]) - z
		var d2 := dx * dx + dz * dz
		if d2 < best_d2:
			best_d2 = d2
			best = lm
	return best


func world_to_uv(x: float, z: float) -> Vector2:
	return Vector2((x + world_w * 0.5) / world_w, (z + world_h * 0.5) / world_h)


func uv_to_world(u: float, v: float) -> Vector2:
	return Vector2(u * world_w - world_w * 0.5, v * world_h - world_h * 0.5)
