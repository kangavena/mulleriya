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
var road_widths: Array = []
var road_surface_classes: Array[String] = []
var road_bridge_flags: Array[bool] = []
var road_tunnel_flags: Array[bool] = []
var railways: Array = []
var buildings: Array = []
var rivers: Array = []
var waterways: Array = []
var lakes: Array = []
var prov_lookup_w: int = 120
var prov_lookup_h: int = 200
var prov_lookup: PackedInt32Array = PackedInt32Array()
var _coast_mask: Image


func _ready() -> void:
	var coast_tex := load("res://assets/data/srilanka_coastline.png") as Texture2D
	if coast_tex:
		_coast_mask = coast_tex.get_image()
	_load_world_data()
	trees = trees.filter(_outside_western_sites)


func _outside_western_sites(tree: Dictionary) -> bool:
	var point := Vector2(tree.x, tree.z)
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
			road_widths.resize(roads.size())
			road_widths.fill(5.0)
			road_surface_classes.resize(roads.size())
			road_surface_classes.fill("paved")
			road_bridge_flags.resize(roads.size())
			road_bridge_flags.fill(false)
			road_tunnel_flags.resize(roads.size())
			road_tunnel_flags.fill(false)
			# OSM routes are already merged into world.json by tools/srilanka_geo.py.
			# Preserve their class widths from the sidecar without appending duplicates.
			var osm_path := "res://assets/data/srilanka_osm_roads.json"
			if FileAccess.file_exists(osm_path):
				var osm_file := FileAccess.open(osm_path, FileAccess.READ)
				var osm_data: Variant = JSON.parse_string(osm_file.get_as_text())
				if osm_data is Array:
					var route_offset: int = roads.size() - osm_data.size()
					for route_index in range(osm_data.size()):
						var route: Dictionary = osm_data[route_index]
						var points: Array = route.get("points", [])
						if points.size() >= 2 and route_offset + route_index < road_widths.size():
							road_widths[route_offset + route_index] = _road_width_for_type(str(route.get("type", "residential")))
							road_surface_classes[route_offset + route_index] = _road_surface_class(str(route.get("type", "residential")), str(route.get("surface", "")))
							road_bridge_flags[route_offset + route_index] = bool(route.get("bridge", false))
							road_tunnel_flags[route_offset + route_index] = bool(route.get("tunnel", false))
			var buildings_path := "res://assets/data/srilanka_buildings.json"
			if FileAccess.file_exists(buildings_path):
				var buildings_file := FileAccess.open(buildings_path, FileAccess.READ)
				var buildings_data: Variant = JSON.parse_string(buildings_file.get_as_text())
				if buildings_data is Dictionary:
					buildings = buildings_data.get("buildings", [])
			var railway_path := "res://assets/data/srilanka_railways.json"
			if FileAccess.file_exists(railway_path):
				var railway_file := FileAccess.open(railway_path, FileAccess.READ)
				var railway_data: Variant = JSON.parse_string(railway_file.get_as_text())
				if railway_data is Dictionary:
					railways = railway_data.get("routes", [])
			rivers = parsed.get("rivers", [])
			lakes = parsed.get("lakes", [])
			var water_path := "res://assets/data/srilanka_waterways.json"
			if FileAccess.file_exists(water_path):
				var water_file := FileAccess.open(water_path, FileAccess.READ)
				var water_data: Variant = JSON.parse_string(water_file.get_as_text())
				if water_data is Dictionary:
					waterways = water_data.get("routes", [])
					for lake in water_data.get("lakes", []):
						var duplicate := false
						for current_lake in lakes:
							var dx := float(lake.get("x", 0.0)) - float(current_lake.get("x", 0.0))
							var dz := float(lake.get("z", 0.0)) - float(current_lake.get("z", 0.0))
							if dx * dx + dz * dz < 55.0 * 55.0:
								duplicate = true
								break
						if not duplicate:
							lakes.append(lake)
			prov_lookup_w = int(parsed.get("prov_lookup_w", 120))
			prov_lookup_h = int(parsed.get("prov_lookup_h", 200))
			var lookup_path := "res://assets/data/%s" % str(parsed.get("prov_lookup_file", ""))
			if FileAccess.file_exists(lookup_path):
				var lookup_file := FileAccess.open(lookup_path, FileAccess.READ)
				var raw_lookup := lookup_file.get_buffer(lookup_file.get_length())
				prov_lookup.resize(raw_lookup.size())
				for i in range(raw_lookup.size()):
					prov_lookup[i] = int(raw_lookup[i]) - 1
			else:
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


func _road_width_for_type(road_type: String) -> float:
	match road_type:
		"motorway": return 7.0
		"trunk": return 6.3
		"primary": return 5.5
		"secondary": return 4.4
		"tertiary": return 3.4
		"living_street": return 2.0
		"residential", "unclassified": return 2.6
		"road": return 2.4
		"service": return 1.8
		"track": return 1.6
		"cycleway": return 1.1
		"footway", "path", "steps", "bridleway", "pedestrian": return 0.9
		_: return 3.0


func _road_surface_class(road_type: String, surface: String) -> String:
	if road_type in ["footway", "path", "cycleway", "steps", "bridleway", "pedestrian"]:
		return "path"
	if road_type in ["track", "service"] or surface in ["dirt", "earth", "gravel", "fine_gravel", "ground", "mud", "sand"]:
		return "track"
	return "paved"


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
	# Landmark coordinates are authoritative when an anchor lies on a province
	# raster boundary cell, such as Dondra Head Lighthouse.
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
	# Some GPS landmark anchors sit on the shoreline or on an island pixel that
	# rasterizes as sea. Never place a character over the open-water surface.
	if _coast_mask and not _has_land_clearance(Vector2(x, z)):
		var origin := Vector2(x, z)
		var found := false
		for radius in range(10, 201, 10):
			for step in range(24):
				var angle := TAU * float(step) / 24.0
				var candidate := origin + Vector2(cos(angle), sin(angle)) * float(radius)
				if _has_land_clearance(candidate):
					x = candidate.x
					z = candidate.y
					found = true
					break
			if found:
				break
	return Vector3(x, get_height_at(x, z) + lift, z)


func _is_land_at(x: float, z: float) -> bool:
	if not _coast_mask:
		return true
	var px := clampi(roundi((x + world_w * 0.5) / world_w * float(_coast_mask.get_width() - 1)), 0, _coast_mask.get_width() - 1)
	var py := clampi(roundi((z + world_h * 0.5) / world_h * float(_coast_mask.get_height() - 1)), 0, _coast_mask.get_height() - 1)
	return _coast_mask.get_pixel(px, py).r > 0.5


func _has_land_clearance(point: Vector2) -> bool:
	if not _is_land_at(point.x, point.y):
		return false
	# Keep the entire player footprint over contiguous terrain triangles.
	for offset in [Vector2(15, 0), Vector2(-15, 0), Vector2(0, 15), Vector2(0, -15), Vector2(11, 11), Vector2(-11, 11), Vector2(11, -11), Vector2(-11, -11)]:
		if not _is_land_at(point.x + offset.x, point.y + offset.y):
			return false
	return true
