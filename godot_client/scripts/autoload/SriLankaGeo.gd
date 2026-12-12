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
var western_footprints: Dictionary = {}
var trees: Array = []
var vehicles: Array = []
var roads: Array = []
var rivers: Array = []
var lakes: Array = []
var prov_lookup_w: int = 120
var prov_lookup_h: int = 200
var prov_lookup: PackedInt32Array = PackedInt32Array()


# Separate nearby sites on the compressed island. Shared by clients and servers.
const WESTERN_CENTRES := {
	"colombo_port": Vector2(-833, 795),
	"colombo_kotuwa": Vector2(-837, 849),
	"galle_face": Vector2(-835, 905),
	"lotus_tower": Vector2(-790, 849),
	"gangaramaya_lake": Vector2(-789, 899),
	"independence_hall": Vector2(-797, 949),
	"town_hall": Vector2(-742, 879),
	"nelum_pokuna": Vector2(-745, 930),
	"kelaniya_vihara": Vector2(-744, 822),
}
const SKYLINE := Vector2(-780, 795)


func _ready() -> void:
	_load_world_data()
	for lm in landmarks:
		if lm.id in WESTERN_CENTRES:
			var centre: Vector2 = WESTERN_CENTRES[lm.id]
			lm.x = centre.x
			lm.z = centre.y
			if GameConfig.my_location_id == lm.id:
				GameConfig.my_location_x = centre.x
				GameConfig.my_location_z = centre.y
	# Keep parked vehicles off the platforms, pier and spawn paths.
	var parking := {
		"veh_1_tuktuk": Vector2(-816, 925),
		"veh_2_trail_bike": Vector2(-766, 895),
		"veh_6_trail_bike": Vector2(-809, 917),
		"veh_9_tuktuk": Vector2(-778, 917),
	}
	for vehicle in vehicles:
		if vehicle.id in parking:
			var spot: Vector2 = parking[vehicle.id]
			vehicle.x = spot.x
			vehicle.z = spot.y
			vehicle.y = get_height_at(spot.x, spot.y) + 0.4
	trees = trees.filter(_outside_western_sites)


func _outside_western_sites(tree: Dictionary) -> bool:
	var point := Vector2(tree.x, tree.z)
	if point.distance_squared_to(SKYLINE) < 28.0 * 28.0:
		return false
	for lm in landmarks:
		if lm.province == "basnahira" and absf(tree.x - lm.x) < 22 and absf(tree.z - lm.z) < 24:
			return false
	return true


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
			roads = parsed.get("roads", [])
			var osm_path := "res://assets/data/srilanka_osm_roads.json"
			if FileAccess.file_exists(osm_path):
				var osm_file := FileAccess.open(osm_path, FileAccess.READ)
				var osm_data: Variant = JSON.parse_string(osm_file.get_as_text())
				if osm_data is Array:
					for route in osm_data:
						var points: Array = route.get("points", [])
						if points.size() >= 2:
							roads.append(points)
			rivers = parsed.get("rivers", [])
			lakes = parsed.get("lakes", [])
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
	# Landmark coordinates are authoritative where the coarse 120x200 province
	# raster falls across a border cell, especially around Sigiriya and Kataragama.
	for lm in landmarks:
		if absf(x - float(lm["x"])) < 2.0 and absf(z - float(lm["z"])) < 2.0:
			for idx in range(provinces.size()):
				if str(provinces[idx]["id"]) == str(lm["province"]):
					return idx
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

# Use imported extents so pins saved before the rebuild stay usable.
func register_site(site: Node3D) -> void:
	var bounds := Rect2(Vector2(site.global_position.x, site.global_position.z), Vector2.ZERO)
	for mesh in site.find_children("*", "MeshInstance3D", true, false):
		var box: AABB = mesh.global_transform * mesh.get_aabb()
		bounds = bounds.expand(Vector2(box.position.x, box.position.z))
		bounds = bounds.expand(Vector2(box.end.x, box.end.z))
	western_footprints[site.name] = bounds


func ground_spawn(x: float, z: float, lift: float) -> Vector3:
	for bounds: Rect2 in western_footprints.values():
		if bounds.grow(0.6).has_point(Vector2(x, z)):
			z = bounds.end.y + 1.5
			break
	return Vector3(x, get_height_at(x, z) + lift, z)
