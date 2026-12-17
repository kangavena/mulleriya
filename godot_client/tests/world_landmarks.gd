extends SceneTree
## Fast data/model integrity check for every province before a browser build.

var failures := 0

func _initialize() -> void:
	call_deferred("_check")

func _check() -> void:
	var geo := root.get_node("SriLankaGeo")
	assert(geo.provinces.size() == 9)
	assert(geo.landmarks.size() >= 61)
	assert(geo.roads.size() >= 11)
	assert(geo.road_widths.size() == geo.roads.size())
	assert(geo.road_widths.min() <= 2.6)
	assert(geo.road_widths.max() >= 7.0)
	assert(geo.rivers.size() >= 5)
	assert(geo.waterways.size() >= 10000)
	print("Hydro data: %d OSM routes, %d lakes after duplicate filtering" % [geo.waterways.size(), geo.lakes.size()])
	assert(geo.lakes.size() >= 50)
	assert(geo.buildings.size() > 0 and geo.buildings.size() <= 3000)
	var building_cells_by_province: Dictionary = {}
	for cell in geo.buildings:
		assert(cell.size() >= 7)
		assert(float(cell[5]) >= 1.0 and float(cell[5]) <= 6.0)
		assert(absf(float(cell[6])) <= 3.15)
		var province_id: String = geo.get_province_id_at(float(cell[0]), float(cell[1]))
		if not province_id.is_empty():
			building_cells_by_province[province_id] = int(building_cells_by_province.get(province_id, 0)) + 1
	for province in geo.provinces:
		assert(int(building_cells_by_province.get(str(province.id), 0)) > 0)
		var sx := float(province.seed_x)
		var sz := float(province.seed_z)
		var lookup_idx: int = geo.get_province_index_at(sx, sz)
		assert(lookup_idx >= 0)
		assert(str(geo.provinces[lookup_idx].id) == str(province.id))
		var safe_spawn: Vector3 = geo.ground_spawn(sx, sz, 0.4)
		assert(geo._has_land_clearance(Vector2(safe_spawn.x, safe_spawn.z)))
	for lm in geo.landmarks:
		var path := "res://assets/models/%s.glb" % str(lm.model)
		if not ResourceLoader.exists(path):
			path = "res://assets/models/%s.gltf" % str(lm.model)
		if not ResourceLoader.exists(path):
			push_error("Missing model for %s" % str(lm.id))
			failures += 1
		else:
			var packed := load(path) as PackedScene
			var model := packed.instantiate() as Node3D if packed else null
			if model:
				var pbr_surfaces := 0
				for mesh_node in model.find_children("*", "MeshInstance3D", true, false):
					if not mesh_node.mesh:
						continue
					for surface in range(mesh_node.mesh.get_surface_count()):
						var material := mesh_node.mesh.surface_get_material(surface) as StandardMaterial3D
						if material and material.albedo_texture and material.normal_texture and material.roughness_texture:
							pbr_surfaces += 1
				if pbr_surfaces == 0:
					push_error("No complete PBR surface in %s" % str(lm.model))
					failures += 1
				model.free()
		if geo.get_province_id_at(float(lm.x), float(lm.z)) != str(lm.province):
			push_error("Landmark outside province %s" % str(lm.id))
			failures += 1
		var lm_spawn: Vector3 = geo.ground_spawn(float(lm.x), float(lm.z), 0.4)
		if not geo._has_land_clearance(Vector2(lm_spawn.x, lm_spawn.z)):
			push_error("No capsule-safe land near landmark %s" % str(lm.id))
			failures += 1
	print("Sri Lanka world integrity: landmarks=%d roads=%d building_cells=%d water_routes=%d lakes=%d provinces=%d failures=%d" % [geo.landmarks.size(), geo.roads.size(), geo.buildings.size(), geo.waterways.size(), geo.lakes.size(), building_cells_by_province.size(), failures])
	quit(1 if failures else 0)
