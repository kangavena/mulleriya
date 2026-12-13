extends Node3D
## High-performance Chunked Sri Lanka 3D World Builder:
## - 8x12 frustum-culled terrain chunks with baked slope/biome AO + chunked physics colliders
## - 6x10 sector-culled MultiMesh foliage batches with quality-driven draw distance
## - Reference landmarks, OSM transport corridors, capture outposts, and loot

var outpost_nodes: Dictionary = {}
var _terrain_chunks: Array[MeshInstance3D] = []
var _landmark_nodes: Array[Node3D] = []
var _foliage_batches: Array[MultiMeshInstance3D] = []


func build_island() -> void:
	_build_chunked_terrain()
	_build_real_road_network()
	_build_rail_network()
	_build_osm_settlements()
	_build_ocean_and_lakes()
	_spawn_landmarks_outposts_and_loot()
	_spawn_chunked_foliage()
	apply_quality_settings()
	GameConfig.settings_changed.connect(apply_quality_settings)


func _build_osm_settlements() -> void:
	if DisplayServer.get_name() == "headless" or SriLankaGeo.buildings.is_empty():
		return
	# OSM has millions of footprints. The importer keeps local shape/use/density in
	# 5 m cells; reusable GLB archetypes draw the cells through sector MultiMeshes.
	var collision_chunks: Dictionary = {}
	var visual_batches: Dictionary = {}
	var model_meshes: Array[Mesh] = []
	var model_names := [
		"settlement_residential", "settlement_commercial", "settlement_industrial",
		"settlement_civic", "settlement_religious", "settlement_transport",
		"settlement_residential_north", "settlement_residential_highland",
		"settlement_residential_urban", "settlement_residential_south",
		"settlement_residential_wayamba", "settlement_residential_dryzone",
		"settlement_residential_eastern", "settlement_residential_sabaragamuwa",
		"settlement_residential_uva",
	]
	var model_sizes := [Vector2(8.35, 7.3), Vector2(8.2, 6.5), Vector2(8.2, 8.0), Vector2(8.2, 7.1), Vector2(8.0, 7.2), Vector2(8.2, 7.0), Vector2(8.3, 7.4), Vector2(8.4, 7.5), Vector2(7.7, 6.4), Vector2(8.3, 7.4), Vector2(8.5, 6.7), Vector2(8.5, 7.2), Vector2(8.4, 6.8), Vector2(8.3, 7.1), Vector2(8.4, 7.0)]
	var model_heights := [5.3, 6.7, 6.5, 4.9, 7.2, 4.2, 5.3, 6.5, 7.8, 5.0, 4.9, 5.1, 4.8, 5.2, 5.5]
	for model_name in model_names:
		var packed := _load_model_scene(model_name)
		var source_mesh: Mesh = null
		if packed:
			var model_root := packed.instantiate()
			source_mesh = _find_first_mesh(model_root)
			model_root.free()
		model_meshes.append(source_mesh)
	var rendered_buildings := 0
	var palette := [
		Color("#a9977d"), Color("#a7a5a0"), Color("#888d8b"),
		Color("#d2c19e"), Color("#d6c6a5"), Color("#8c9697"),
	]
	for record in SriLankaGeo.buildings:
		if not record is Array or record.size() < 10:
			continue
		var x := float(record[0])
		var z := float(record[1])
		var count := int(record[2])
		var levels := int(record[3])
		var kind := clampi(int(record[4]), 0, palette.size() - 1)
		var model_index := kind
		if kind == 0 and record.size() > 7:
			var province_index := int(record[7])
			if province_index == 0:
				model_index = 6
			elif province_index == 1:
				model_index = 10
			elif province_index == 2:
				model_index = 11
			elif province_index == 3:
				model_index = 12
			elif province_index == 4:
				model_index = 7
			elif province_index == 5:
				model_index = 8
			elif province_index == 6:
				model_index = 13
			elif province_index == 7:
				model_index = 14
			elif province_index == 8:
				model_index = 9
		var near_landmark := false
		for landmark in SriLankaGeo.landmarks:
			var clear_radius := clampf(float(landmark.get("pad_r", 70.0)) * 0.3, 20.0, 28.0)
			if Vector2(x, z).distance_squared_to(Vector2(float(landmark["x"]), float(landmark["z"]))) < clear_radius * clear_radius:
				near_landmark = true
				break
		if near_landmark:
			continue
		var bucket_x := floori(x / 400.0)
		var bucket_z := floori(z / 400.0)
		var sector_key := "%d_%d" % [bucket_x, bucket_z]
		var collision_key := sector_key
		if not collision_chunks.has(collision_key):
			collision_chunks[collision_key] = {
				"vertices": PackedVector3Array(),
				"normals": PackedVector3Array(),
				"colors": PackedColorArray(),
				"indices": PackedInt32Array(),
			}
		var chunk: Dictionary = collision_chunks[collision_key]
		# Count is the number of OSM footprints represented in this cell.
		var density := log(float(count) + 1.0) / log(2.0)
		# Projection compresses real geography; scale the mapped span for
		# ordinary buildings gameplay-sized while retaining OSM size variation.
		var width := clampf(float(record[8]) * 14.0, 1.4, 4.4)
		var depth := clampf(float(record[9]) * 14.0, 0.9, 4.0)
		var height := clampf(3.0 + float(maxi(levels - 1, 0)) * 0.38 + density * 0.25, 3.0, 14.0)
		# OSM importer keeps the selected source footprint's actual center and axis.
		var center_x := x
		var center_z := z
		var base_y := SriLankaGeo.get_height_at(center_x, center_z)
		var rotation := float(record[6])
		_append_building_box(chunk, Vector3(center_x, base_y, center_z), width, depth, height, rotation, palette[kind], kind)
		collision_chunks[collision_key] = chunk
		if model_index < model_meshes.size() and model_meshes[model_index]:
			var batch_key := "%s_%d" % [sector_key, model_index]
			if not visual_batches.has(batch_key):
				visual_batches[batch_key] = {"mesh": model_meshes[model_index], "transforms": [], "sector_x": bucket_x, "sector_z": bucket_z}
			var source_size: Vector2 = model_sizes[model_index]
			var sx := width / source_size.x
			var sz := depth / source_size.y
			var sy: float = height / float(model_heights[model_index])
			var sector_origin := Vector3((float(bucket_x) + 0.5) * 400.0, 0.0, (float(bucket_z) + 0.5) * 400.0)
			var basis := Basis(Vector3.UP, rotation).scaled(Vector3(sx, sy, sz))
			var batch: Dictionary = visual_batches[batch_key]
			var transforms: Array = batch["transforms"]
			transforms.append(Transform3D(basis, Vector3(center_x, base_y, center_z) - sector_origin))
			batch["transforms"] = transforms
			visual_batches[batch_key] = batch
		rendered_buildings += 1
	for batch_key in visual_batches:
		var batch: Dictionary = visual_batches[batch_key]
		var sector_origin := Vector3((float(batch["sector_x"]) + 0.5) * 400.0, 0.0, (float(batch["sector_z"]) + 0.5) * 400.0)
		var multimesh := MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = batch["mesh"]
		var transforms: Array = batch["transforms"]
		multimesh.instance_count = transforms.size()
		for i in range(transforms.size()):
			multimesh.set_instance_transform(i, transforms[i])
		var instances := MultiMeshInstance3D.new()
		instances.name = "OSM_BuildingModels_" + str(batch_key)
		instances.multimesh = multimesh
		instances.position = sector_origin
		instances.custom_aabb = AABB(Vector3(-205, -8, -205), Vector3(410, 180, 410))
		instances.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		instances.visibility_range_end = 1450.0
		add_child(instances)
	for key in collision_chunks:
		var chunk: Dictionary = collision_chunks[key]
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = chunk["vertices"]
		arrays[Mesh.ARRAY_NORMAL] = chunk["normals"]
		arrays[Mesh.ARRAY_COLOR] = chunk["colors"]
		arrays[Mesh.ARRAY_INDEX] = chunk["indices"]
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var building_body := StaticBody3D.new()
		building_body.name = "BuildingCollision_" + key
		building_body.collision_layer = 1
		building_body.collision_mask = 0
		var building_shape := CollisionShape3D.new()
		building_shape.shape = mesh.create_trimesh_shape()
		building_body.add_child(building_shape)
		add_child(building_body)
	print("[MULLERIYA] Rendered %d OSM model instances in %d sector batches." % [rendered_buildings, visual_batches.size()])


func _find_first_mesh(node: Node) -> Mesh:
	if node is MeshInstance3D and node.mesh:
		return node.mesh
	for child in node.get_children():
		var found := _find_first_mesh(child)
		if found:
			return found
	return null


func _append_building_box(chunk: Dictionary, origin: Vector3, width: float, depth: float, height: float, angle: float, color: Color, kind: int) -> void:
	var hx := width * 0.5
	var hz := depth * 0.5
	var local := [
		Vector3(-hx, 0, -hz), Vector3(hx, 0, -hz), Vector3(hx, 0, hz), Vector3(-hx, 0, hz),
		Vector3(-hx, height, -hz), Vector3(hx, height, -hz), Vector3(hx, height, hz), Vector3(-hx, height, hz),
	]
	var face_indices := [
		[0, 4, 5, 1], [3, 2, 6, 7], [0, 3, 7, 4], [1, 5, 6, 2], [4, 7, 6, 5],
	]
	var face_normals := [Vector3.FORWARD, Vector3.BACK, Vector3.LEFT, Vector3.RIGHT, Vector3.UP]
	var verts: PackedVector3Array = chunk["vertices"]
	var normals: PackedVector3Array = chunk["normals"]
	var colors: PackedColorArray = chunk["colors"]
	var indices: PackedInt32Array = chunk["indices"]
	var cosine := cos(angle)
	var sine := sin(angle)
	for face in range(face_indices.size()):
		var base := verts.size()
		var side_color := color.lightened(0.13) if face == 4 else color.darkened(0.12 + float(face % 2) * 0.08)
		var normal: Vector3 = face_normals[face]
		var turned_normal := Vector3(normal.x * cosine - normal.z * sine, normal.y, normal.x * sine + normal.z * cosine)
		for vertex_idx in face_indices[face]:
			var p: Vector3 = local[vertex_idx]
			var turned := Vector3(p.x * cosine - p.z * sine, p.y, p.x * sine + p.z * cosine)
			verts.append(origin + turned)
			normals.append(turned_normal)
			colors.append(side_color)
		indices.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))
	chunk["vertices"] = verts
	chunk["normals"] = normals
	chunk["colors"] = colors
	chunk["indices"] = indices
	if kind != 4:
		var window_w := minf(0.8, width * 0.14)
		var window_h := minf(0.9, height * 0.17)
		var window_color := Color("#38515a")
		for window_y in [height * 0.48, height * 0.76]:
			for window_x in [-width * 0.23, width * 0.23]:
				var window_points := [
					Vector3(window_x - window_w * 0.5, window_y - window_h * 0.5, -hz - 0.025),
					Vector3(window_x + window_w * 0.5, window_y - window_h * 0.5, -hz - 0.025),
					Vector3(window_x + window_w * 0.5, window_y + window_h * 0.5, -hz - 0.025),
					Vector3(window_x - window_w * 0.5, window_y + window_h * 0.5, -hz - 0.025),
				]
				_append_detail_quad(chunk, origin, window_points, angle, window_color, Vector3.FORWARD)
		var door_height := minf(1.7, height * 0.45)
		var door_points := [
			Vector3(-0.4, 0.03, -hz - 0.03), Vector3(0.4, 0.03, -hz - 0.03),
			Vector3(0.4, door_height, -hz - 0.03), Vector3(-0.4, door_height, -hz - 0.03),
		]
		_append_detail_quad(chunk, origin, door_points, angle, Color("#594536"), Vector3.FORWARD)
	if kind == 0:
		# Small pitched roofs preserve the common low-rise house silhouette found
		# throughout Sri Lankan towns; civic and high-rise masses keep flat roofs.
		var ridge := minf(1.35, hz * 0.38)
		var roof_color := color.darkened(0.18)
		var roof_front := [
			Vector3(-hx, height, -hz), Vector3(hx, height, -hz),
			Vector3(hx, height + ridge, 0), Vector3(-hx, height + ridge, 0),
		]
		var roof_back := [
			Vector3(-hx, height, hz), Vector3(hx, height, hz),
			Vector3(hx, height + ridge, 0), Vector3(-hx, height + ridge, 0),
		]
		_append_detail_quad(chunk, origin, roof_front, angle, roof_color, Vector3(0, hz, -ridge).normalized())
		_append_detail_quad(chunk, origin, roof_back, angle, roof_color, Vector3(0, hz, ridge).normalized())
		_append_detail_triangle(chunk, origin, [Vector3(-hx, height, -hz), Vector3(-hx, height, hz), Vector3(-hx, height + ridge, 0)], angle, roof_color, Vector3.LEFT)
		_append_detail_triangle(chunk, origin, [Vector3(hx, height, -hz), Vector3(hx, height + ridge, 0), Vector3(hx, height, hz)], angle, roof_color, Vector3.RIGHT)


func _append_detail_quad(chunk: Dictionary, origin: Vector3, points: Array, angle: float, color: Color, normal: Vector3) -> void:
	var verts: PackedVector3Array = chunk["vertices"]
	var normals: PackedVector3Array = chunk["normals"]
	var colors: PackedColorArray = chunk["colors"]
	var indices: PackedInt32Array = chunk["indices"]
	var base := verts.size()
	var cosine := cos(angle)
	var sine := sin(angle)
	var turned_normal := Vector3(normal.x * cosine - normal.z * sine, normal.y, normal.x * sine + normal.z * cosine)
	for point in points:
		var turned := Vector3(point.x * cosine - point.z * sine, point.y, point.x * sine + point.z * cosine)
		verts.append(origin + turned)
		normals.append(turned_normal)
		colors.append(color)
	indices.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))
	chunk["vertices"] = verts
	chunk["normals"] = normals
	chunk["colors"] = colors
	chunk["indices"] = indices


func _append_detail_triangle(chunk: Dictionary, origin: Vector3, points: Array, angle: float, color: Color, normal: Vector3) -> void:
	var verts: PackedVector3Array = chunk["vertices"]
	var normals: PackedVector3Array = chunk["normals"]
	var colors: PackedColorArray = chunk["colors"]
	var indices: PackedInt32Array = chunk["indices"]
	var base := verts.size()
	var cosine := cos(angle)
	var sine := sin(angle)
	var turned_normal := Vector3(normal.x * cosine - normal.z * sine, normal.y, normal.x * sine + normal.z * cosine)
	for point in points:
		var turned := Vector3(point.x * cosine - point.z * sine, point.y, point.x * sine + point.z * cosine)
		verts.append(origin + turned)
		normals.append(turned_normal)
		colors.append(color)
	indices.append_array(PackedInt32Array([base, base + 1, base + 2]))
	chunk["vertices"] = verts
	chunk["normals"] = normals
	chunk["colors"] = colors
	chunk["indices"] = indices


func _build_real_road_network() -> void:
	if DisplayServer.get_name() == "headless" or SriLankaGeo.roads.is_empty():
		return
	var road_chunks: Dictionary = {}
	var bridge_chunks: Dictionary = {}
	for route_index in range(SriLankaGeo.roads.size()):
		var route: Array = SriLankaGeo.roads[route_index]
		var road_width := float(SriLankaGeo.road_widths[route_index]) if route_index < SriLankaGeo.road_widths.size() else 5.0
		var road_class := SriLankaGeo.road_surface_classes[route_index] if route_index < SriLankaGeo.road_surface_classes.size() else "paved"
		var is_bridge := route_index < SriLankaGeo.road_bridge_flags.size() and SriLankaGeo.road_bridge_flags[route_index]
		var is_tunnel := route_index < SriLankaGeo.road_tunnel_flags.size() and SriLankaGeo.road_tunnel_flags[route_index]
		for i in range(route.size() - 1):
			var a := Vector2(float(route[i]["x"]), float(route[i]["z"]))
			var b := Vector2(float(route[i + 1]["x"]), float(route[i + 1]["z"]))
			if a.distance_squared_to(b) < 1.0:
				continue
			var d := (b - a).normalized()
			var n := Vector2(-d.y, d.x) * road_width * 0.5
			# Group the national road network into a small number of spatial batches.
			# 200 m buckets created thousands of WebGL mesh submissions from OSM data.
			var key := "%d_%d_%s" % [floori((a.x + b.x) * .5 / 800.0), floori((a.y + b.y) * .5 / 800.0), road_class]
			if not road_chunks.has(key):
				road_chunks[key] = PackedVector3Array()
			var verts: PackedVector3Array = road_chunks[key]
			var surface_offset := 0.12 + (0.8 if is_bridge else 0.0) - (0.5 if is_tunnel else 0.0)
			var bridge_clearance := 1.1 if is_bridge else -10000.0
			var ya_left := maxf(SriLankaGeo.get_height_at(a.x + n.x, a.y + n.y) + surface_offset, bridge_clearance)
			var ya_right := maxf(SriLankaGeo.get_height_at(a.x - n.x, a.y - n.y) + surface_offset, bridge_clearance)
			var yb_right := maxf(SriLankaGeo.get_height_at(b.x - n.x, b.y - n.y) + surface_offset, bridge_clearance)
			var yb_left := maxf(SriLankaGeo.get_height_at(b.x + n.x, b.y + n.y) + surface_offset, bridge_clearance)
			verts.append(Vector3(a.x + n.x, ya_left, a.y + n.y))
			verts.append(Vector3(a.x - n.x, ya_right, a.y - n.y))
			verts.append(Vector3(b.x - n.x, yb_right, b.y - n.y))
			verts.append(Vector3(b.x + n.x, yb_left, b.y + n.y))
			road_chunks[key] = verts
			if is_bridge:
				if not bridge_chunks.has(key):
					bridge_chunks[key] = PackedVector3Array()
				var barriers: PackedVector3Array = bridge_chunks[key]
				var barrier_offset := road_width * 0.5 + 0.15
				_append_road_barrier(barriers, a, b, d, barrier_offset, ya_left + 0.05, yb_left + 0.05, 0.75)
				_append_road_barrier(barriers, a, b, d, -barrier_offset, ya_right + 0.05, yb_right + 0.05, 0.75)
				bridge_chunks[key] = barriers
	var road_materials := {}
	for surface_class in ["paved", "track", "path"]:
		var road_mat := StandardMaterial3D.new()
		road_mat.albedo_color = Color("#25282b") if surface_class == "paved" else (Color("#514a3d") if surface_class == "track" else Color("#756b58"))
		road_mat.roughness = 0.9
		road_materials[surface_class] = road_mat
	for key in road_chunks:
		var verts: PackedVector3Array = road_chunks[key]
		var chunk_arrays := []
		chunk_arrays.resize(Mesh.ARRAY_MAX)
		var chunk_indices := PackedInt32Array()
		for i in range(verts.size() / 4):
			var base := i * 4
			# Winding follows the terrain's upward normal so Compatibility renders
			# asphalt consistently instead of exposing the dark back face.
			chunk_indices.append_array([base, base + 2, base + 1, base, base + 3, base + 2])
		chunk_arrays[Mesh.ARRAY_VERTEX] = verts
		chunk_arrays[Mesh.ARRAY_INDEX] = chunk_indices
		var chunk_mesh := ArrayMesh.new()
		chunk_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, chunk_arrays)
		var road := MeshInstance3D.new()
		road.name = "RoadMesh_" + key
		road.mesh = chunk_mesh
		road.material_override = road_materials[str(key).get_slice("_", 2)]
		road.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		road.visibility_range_end = 2200.0
		add_child(road)
	var bridge_material := StandardMaterial3D.new()
	bridge_material.albedo_color = Color("#827c71")
	bridge_material.roughness = 0.88
	bridge_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	for key in bridge_chunks:
		var bridge_verts: PackedVector3Array = bridge_chunks[key]
		var bridge_arrays := []
		bridge_arrays.resize(Mesh.ARRAY_MAX)
		var bridge_indices := PackedInt32Array()
		for i in range(bridge_verts.size() / 4):
			var base := i * 4
			bridge_indices.append_array([base, base + 1, base + 2, base, base + 2, base + 3])
		bridge_arrays[Mesh.ARRAY_VERTEX] = bridge_verts
		bridge_arrays[Mesh.ARRAY_INDEX] = bridge_indices
		var bridge_mesh := ArrayMesh.new()
		bridge_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, bridge_arrays)
		var rails := MeshInstance3D.new()
		rails.name = "RoadBridgeRails_" + key
		rails.mesh = bridge_mesh
		rails.material_override = bridge_material
		rails.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		rails.visibility_range_end = 1800.0
		add_child(rails)
	_build_lakes_and_rivers()


func _append_road_barrier(vertices: PackedVector3Array, a: Vector2, b: Vector2, direction: Vector2, offset: float, base_a: float, base_b: float, height: float) -> void:
	var across := Vector2(-direction.y, direction.x)
	var side_a := a + across * offset
	var side_b := b + across * offset
	vertices.append(Vector3(side_a.x, base_a, side_a.y))
	vertices.append(Vector3(side_a.x, base_a + height, side_a.y))
	vertices.append(Vector3(side_b.x, base_b + height, side_b.y))
	vertices.append(Vector3(side_b.x, base_b, side_b.y))


func _build_rail_network() -> void:
	if DisplayServer.get_name() == "headless" or SriLankaGeo.railways.is_empty():
		return
	var chunks: Dictionary = {}
	var sleepers := 0
	for route in SriLankaGeo.railways:
		if bool(route.get("tunnel", false)):
			continue
		var points: Array = route.get("points", [])
		if points.size() < 2:
			continue
		var bridge_lift := 0.45 if bool(route.get("bridge", false)) else 0.0
		var sleeper_spacing := 8.0
		var sleeper_phase := 0.0
		for i in range(points.size() - 1):
			var a := Vector2(float(points[i]["x"]), float(points[i]["z"]))
			var b := Vector2(float(points[i + 1]["x"]), float(points[i + 1]["z"]))
			var segment_length := a.distance_to(b)
			if segment_length < 0.15:
				continue
			var direction := (b - a) / segment_length
			var across := Vector2(-direction.y, direction.x)
			var midpoint := (a + b) * 0.5
			var key := "%d_%d" % [floori(midpoint.x / 800.0), floori(midpoint.y / 800.0)]
			if not chunks.has(key):
				chunks[key] = {"vertices": PackedVector3Array(), "normals": PackedVector3Array(), "colors": PackedColorArray(), "indices": PackedInt32Array()}
			var chunk: Dictionary = chunks[key]
			var base_y_a := SriLankaGeo.get_height_at(a.x, a.y) + 0.18 + bridge_lift
			var base_y_b := SriLankaGeo.get_height_at(b.x, b.y) + 0.18 + bridge_lift
			for rail_index in range(2):
				var rail_offset: float = -0.62 if rail_index == 0 else 0.62
				var rail_a: Vector2 = a + across * (rail_offset - 0.07)
				var rail_b: Vector2 = a + across * (rail_offset + 0.07)
				var rail_c: Vector2 = b + across * (rail_offset + 0.07)
				var rail_d: Vector2 = b + across * (rail_offset - 0.07)
				_append_rail_quad(chunk, [Vector3(rail_a.x, base_y_a, rail_a.y), Vector3(rail_b.x, base_y_a, rail_b.y), Vector3(rail_c.x, base_y_b, rail_c.y), Vector3(rail_d.x, base_y_b, rail_d.y)], Color("#59636a"))
			var next_sleeper := sleeper_spacing - sleeper_phase
			while next_sleeper <= segment_length:
				var t := next_sleeper / segment_length
				var sleeper_center := a.lerp(b, t)
				var sleeper_y := lerpf(base_y_a, base_y_b, t) - 0.08
				var along := direction * 0.13
				var across_half := across * 1.05
				_append_rail_quad(chunk, [Vector3(sleeper_center.x - along.x - across_half.x, sleeper_y, sleeper_center.y - along.y - across_half.y), Vector3(sleeper_center.x - along.x + across_half.x, sleeper_y, sleeper_center.y - along.y + across_half.y), Vector3(sleeper_center.x + along.x + across_half.x, sleeper_y, sleeper_center.y + along.y + across_half.y), Vector3(sleeper_center.x + along.x - across_half.x, sleeper_y, sleeper_center.y + along.y - across_half.y)], Color("#493a2b"))
				next_sleeper += sleeper_spacing
				sleepers += 1
			sleeper_phase = fposmod(sleeper_phase + segment_length, sleeper_spacing)
	for key in chunks:
		var chunk: Dictionary = chunks[key]
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = chunk["vertices"]
		arrays[Mesh.ARRAY_NORMAL] = chunk["normals"]
		arrays[Mesh.ARRAY_COLOR] = chunk["colors"]
		arrays[Mesh.ARRAY_INDEX] = chunk["indices"]
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var material := StandardMaterial3D.new()
		material.vertex_color_use_as_albedo = true
		material.roughness = 0.72
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		var track := MeshInstance3D.new()
		track.name = "RailCorridor_" + key
		track.mesh = mesh
		track.material_override = material
		track.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		track.visibility_range_end = 2100.0
		add_child(track)
	print("[MULLERIYA] Rendered %d OSM railway corridors with %d sleepers." % [chunks.size(), sleepers])


func _append_rail_quad(chunk: Dictionary, points: Array, color: Color) -> void:
	var vertices: PackedVector3Array = chunk["vertices"]
	var normals: PackedVector3Array = chunk["normals"]
	var colors: PackedColorArray = chunk["colors"]
	var indices: PackedInt32Array = chunk["indices"]
	var base := vertices.size()
	for point in points:
		vertices.append(point)
		normals.append(Vector3.UP)
		colors.append(color)
	indices.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))
	chunk["vertices"] = vertices
	chunk["normals"] = normals
	chunk["colors"] = colors
	chunk["indices"] = indices


func _build_lakes_and_rivers() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var water := StandardMaterial3D.new()
	water.albedo_color = Color("#17677a")
	water.roughness = 0.18
	water.metallic = 0.08
	for lake in SriLankaGeo.lakes:
		var mesh := CylinderMesh.new()
		mesh.top_radius = 1.0
		mesh.bottom_radius = 1.0
		mesh.height = 0.16
		mesh.radial_segments = 48
		var surface := MeshInstance3D.new()
		surface.name = "Water_" + str(lake.id)
		surface.mesh = mesh
		surface.scale = Vector3(float(lake.rx), 1.0, float(lake.rz))
		surface.position = Vector3(float(lake.x), SriLankaGeo.get_height_at(float(lake.x), float(lake.z)) + 0.12, float(lake.z))
		surface.material_override = water
		add_child(surface)
	var water_chunks: Dictionary = {}
	for route in SriLankaGeo.rivers:
		var manual_points := PackedVector2Array()
		for point in route:
			manual_points.append(Vector2(float(point["x"]), float(point["z"])))
		_append_water_route(water_chunks, manual_points, 5.5)
	for waterway in SriLankaGeo.waterways:
		var osm_points := PackedVector2Array()
		for point in waterway.get("points", []):
			if point is Array and point.size() >= 2:
				osm_points.append(Vector2(float(point[0]), float(point[1])))
		var width := 4.8
		match str(waterway.get("type", "stream")):
			"canal": width = 3.2
			"stream": width = 1.5
		_append_water_route(water_chunks, osm_points, width)
	for key in water_chunks:
		var verts: PackedVector3Array = water_chunks[key]
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		var indices := PackedInt32Array()
		for i in range(verts.size() / 4):
			var base := i * 4
			indices.append_array(PackedInt32Array([base, base + 2, base + 1, base, base + 3, base + 2]))
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_INDEX] = indices
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var river := MeshInstance3D.new()
		river.name = "OSM_Waterway_" + key
		river.mesh = mesh
		river.material_override = water
		river.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		river.visibility_range_end = 2000.0
		add_child(river)
	print("[MULLERIYA] Rendered %d OSM water routes and %d reservoirs/lakes." % [SriLankaGeo.waterways.size(), SriLankaGeo.lakes.size()])


func _append_water_route(chunks: Dictionary, points: PackedVector2Array, width: float) -> void:
	if points.size() < 2:
		return
	for i in range(points.size() - 1):
		var a := points[i]
		var b := points[i + 1]
		var d := b - a
		if d.length_squared() < 0.04:
			continue
		var n := Vector2(-d.y, d.x).normalized() * width * 0.5
		var key := "%d_%d" % [floori((a.x + b.x) * 0.5 / 800.0), floori((a.y + b.y) * 0.5 / 800.0)]
		if not chunks.has(key):
			chunks[key] = PackedVector3Array()
		var verts: PackedVector3Array = chunks[key]
		verts.append(Vector3(a.x + n.x, SriLankaGeo.get_height_at(a.x + n.x, a.y + n.y) + 0.2, a.y + n.y))
		verts.append(Vector3(a.x - n.x, SriLankaGeo.get_height_at(a.x - n.x, a.y - n.y) + 0.2, a.y - n.y))
		verts.append(Vector3(b.x - n.x, SriLankaGeo.get_height_at(b.x - n.x, b.y - n.y) + 0.2, b.y - n.y))
		verts.append(Vector3(b.x + n.x, SriLankaGeo.get_height_at(b.x + n.x, b.y + n.y) + 0.2, b.y + n.y))
		chunks[key] = verts


func _build_chunked_terrain() -> void:
	var nx: int = SriLankaGeo.grid_nx  # 241
	var nz: int = SriLankaGeo.grid_nz  # 401
	var ww: float = SriLankaGeo.world_w
	var wh: float = SriLankaGeo.world_h
	var hs: PackedFloat32Array = SriLankaGeo.heights
	if hs.is_empty():
		return
	# Clip terrain geometry and collision to the source coastline. Without this
	# mask the rectangular height grid looks like one enormous flat mainland.
	var coast_image: Image = (load("res://assets/data/srilanka_coastline.png") as Texture2D).get_image()

	var shared_mat: ShaderMaterial = null
	if DisplayServer.get_name() != "headless":
		var sh := load("res://assets/shaders/srilanka_terrain.gdshader") as Shader
		shared_mat = ShaderMaterial.new()
		shared_mat.shader = sh
		shared_mat.set_shader_parameter("splat_tex", load("res://assets/data/srilanka_splatmap.png"))
		shared_mat.set_shader_parameter("tex_grass", load("res://assets/textures/terrain_grass_albedo.png"))
		shared_mat.set_shader_parameter("tex_sand", load("res://assets/textures/terrain_sand_albedo.png"))
		shared_mat.set_shader_parameter("tex_rock", load("res://assets/textures/terrain_rock_albedo.png"))
		shared_mat.set_shader_parameter("tex_asphalt", load("res://assets/textures/terrain_asphalt_albedo.png"))
		shared_mat.set_shader_parameter("norm_detail", load("res://assets/textures/terrain_grass_normal.png"))

	# Split 240x400 quads into 8 x 12 = 96 frustum-culled terrain chunks (30x33 quads each)
	var chunks_x := 8
	var chunks_z := 12
	var step_x := (nx - 1) / chunks_x  # 30
	var step_z := (nz - 1) / chunks_z  # 33 (last row takes remainder)

	var physics_parent := StaticBody3D.new()
	physics_parent.name = "TerrainBody"
	physics_parent.collision_layer = 1
	physics_parent.collision_mask = 0
	add_child(physics_parent)

	for cz in range(chunks_z):
		var z0 := cz * step_z
		var z1 := (nz - 1) if cz == chunks_z - 1 else (cz + 1) * step_z
		for cx in range(chunks_x):
			var x0 := cx * step_x
			var x1 := (nx - 1) if cx == chunks_x - 1 else (cx + 1) * step_x
			var cw := x1 - x0 + 1
			var cd := z1 - z0 + 1

			var verts := PackedVector3Array()
			var uvs := PackedVector2Array()
			var cols := PackedColorArray()
			var norms := PackedVector3Array()
			var land_vertices := PackedByteArray()
			verts.resize(cw * cd)
			uvs.resize(cw * cd)
			cols.resize(cw * cd)
			norms.resize(cw * cd)
			land_vertices.resize(cw * cd)

			for lz in range(cd):
				var gz := z0 + lz
				var v := float(gz) / float(nz - 1)
				var wz := v * wh - wh * 0.5
				for lx in range(cw):
					var gx := x0 + lx
					var u := float(gx) / float(nx - 1)
					var wx := u * ww - ww * 0.5
					var h := hs[gz * nx + gx]
					var idx := lz * cw + lx
					var coast_x := clampi(roundi(u * float(coast_image.get_width() - 1)), 0, coast_image.get_width() - 1)
					var coast_y := clampi(roundi(v * float(coast_image.get_height() - 1)), 0, coast_image.get_height() - 1)
					var on_land := coast_image.get_pixel(coast_x, coast_y).r > 0.5
					land_vertices[idx] = 1 if on_land else 0
					verts[idx] = Vector3(wx, h if on_land else -24.0, wz)
					uvs[idx] = Vector2(u, v)

					# Compute exact central-difference normal & sun-baked biome tint!
					var hl := hs[gz * nx + maxi(0, gx - 1)]
					var hr := hs[gz * nx + mini(nx - 1, gx + 1)]
					var hu := hs[maxi(0, gz - 1) * nx + gx]
					var hd := hs[mini(nz - 1, gz + 1) * nx + gx]
					var n := Vector3(hl - hr, 20.0, hu - hd).normalized()
					norms[idx] = n
					var sun_dot := clampf(n.dot(Vector3(0.45, 0.80, -0.38).normalized()) * 0.45 + 0.65, 0.55, 1.15)
					var alt_tint := clampf(1.0 - (h - 60.0) * 0.0018, 0.85, 1.06)
					cols[idx] = Color(sun_dot * alt_tint, sun_dot, sun_dot * (1.03 if h > 55.0 else 0.98), 1.0)

			var indices := PackedInt32Array()
			indices.resize((cw - 1) * (cd - 1) * 6)
			var p := 0
			for lz in range(cd - 1):
				for lx in range(cw - 1):
					var i00 := lz * cw + lx
					var i10 := i00 + 1
					var i01 := (lz + 1) * cw + lx
					var i11 := i01 + 1
					# Retain a face only when its three corners are land. The resulting
					# 5 m coastline edge is also used for player collision.
					if land_vertices[i00] == 0 or land_vertices[i10] == 0 or land_vertices[i01] == 0 or land_vertices[i11] == 0:
						continue
					indices[p] = i00
					indices[p + 1] = i10
					indices[p + 2] = i11
					indices[p + 3] = i00
					indices[p + 4] = i11
					indices[p + 5] = i01
					p += 6

			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX] = verts
			arrays[Mesh.ARRAY_NORMAL] = norms
			arrays[Mesh.ARRAY_TEX_UV] = uvs
			arrays[Mesh.ARRAY_COLOR] = cols
			arrays[Mesh.ARRAY_INDEX] = indices

			var chunk_mesh := ArrayMesh.new()
			chunk_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)

			var cmi := MeshInstance3D.new()
			cmi.name = "TerrainChunk_%d_%d" % [cx, cz]
			cmi.mesh = chunk_mesh
			cmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if shared_mat:
				cmi.material_override = shared_mat
			add_child(cmi)
			_terrain_chunks.append(cmi)

			var col_shape := CollisionShape3D.new()
			col_shape.shape = chunk_mesh.create_trimesh_shape()
			physics_parent.add_child(col_shape)


func _build_ocean_and_lakes() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var plane := PlaneMesh.new()
	plane.size = Vector2(7000.0, 8000.0)
	plane.subdivide_width = 8
	plane.subdivide_depth = 8

	var ocean := MeshInstance3D.new()
	ocean.name = "IndianOcean"
	ocean.mesh = plane
	ocean.position = Vector3(0.0, 0.25, 0.0)
	ocean.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var sh := load("res://assets/shaders/tropical_ocean.gdshader") as Shader
	var sm := ShaderMaterial.new()
	sm.shader = sh
	sm.set_shader_parameter("water_normal", load("res://assets/textures/water_normal.png"))
	ocean.material_override = sm
	add_child(ocean)

func _spawn_landmarks_outposts_and_loot() -> void:
	SriLankaGeo.western_footprints.clear()
	var OutpostScript := load("res://scripts/world/OutpostBeacon.gd")
	var LootScript := load("res://scripts/world/LootPickup.gd")
	var loot_scene := load("res://assets/models/loot_crate.gltf") as PackedScene
	var sandbag_scene := load("res://assets/models/sandbag_wall.gltf") as PackedScene
	var flag_scene := load("res://assets/models/outpost_flag.gltf") as PackedScene
	var skyline_scene := _load_model_scene("colombo_skyline")
	var rock_scene := load("res://assets/models/cc0_rock/rock_boulder_dry.gltf") as PackedScene
	var rail_scene := load("res://assets/models/road_guardrail.gltf") as PackedScene

	var pickup_cycle := ["ammo", "medkit", "armor"]

	for idx in range(SriLankaGeo.landmarks.size()):
		var lm: Dictionary = SriLankaGeo.landmarks[idx]
		var lx := float(lm["x"])
		var lz := float(lm["z"])
		var ly := SriLankaGeo.get_height_at(lx, lz)
		var western: bool = lm.province == "basnahira"
		var model_name := str(lm.get("model", "clock_tower_plaza"))
		var pscene := _load_model_scene(model_name)
		if pscene:
			var inst := pscene.instantiate()
			inst.name = "LM_" + str(lm["id"])
			if western or (model_name in ["koneswaram_temple", "fort_frederick"]):
				# Preserve actual GPS spacing inside dense Colombo while keeping its
				# landmark silhouettes recognizable in compressed city clusters.
				var dense_scale := 0.34 if model_name == "lotus_tower" else 0.46
				if model_name in ["koneswaram_temple", "fort_frederick"]:
					dense_scale = 0.42
				inst.scale = Vector3.ONE * dense_scale
			elif model_name in ["jetavanaramaya", "ruwanwelisaya_great_stupa"]:
				# The two Anuradhapura stupas are nearby; reduce both to preserve their silhouettes.
				inst.scale = Vector3.ONE * 0.58
			elif model_name in ["muthiyangana_vihara", "clock_tower_plaza", "waterfall_outpost"] and lm.province == "uva":
				inst.scale = Vector3.ONE * 0.58
			inst.position = Vector3(lx, ly - (0.01 if western else 1.2), lz)
			add_child(inst)
			if western:
				SriLankaGeo.register_site(inst)
			# Decorative landmark GLBs contain high-detail meshes and are costly as
			# convex triangle colliders in mobile/WebGL. Keep collision on nearby
			# combat geometry only; landmarks remain fully visible and interactive.
			if western or model_name in ["koneswaram_temple", "fort_frederick"]:
				_add_trimesh_colliders(inst)
			_landmark_nodes.append(inst)

		# Tactical sandbags & crates
		if loot_scene:
			var crate := loot_scene.instantiate()
			var cx := lx + 12.0
			var cz := lz + (17.0 if western else 10.0)
			crate.position = Vector3(cx, SriLankaGeo.get_height_at(cx, cz), cz)
			add_child(crate)
			_landmark_nodes.append(crate)

		if sandbag_scene:
			var sb := sandbag_scene.instantiate()
			var sx := lx + 16.0
			var sz := lz - (18.0 if western else 10.0)
			sb.position = Vector3(sx, SriLankaGeo.get_height_at(sx, sz), sz)
			sb.rotation.y = 0.6
			add_child(sb)
			_add_trimesh_colliders(sb)
			_landmark_nodes.append(sb)

		# 3 Interactive Pickups around each landmark (Medkit, Armor, Ammo!)
		for k in range(3):
			var pk := Area3D.new()
			pk.set_script(LootScript)
			pk.pickup_type = pickup_cycle[(idx + k) % pickup_cycle.size()]
			var ang := float(k) * 2.1
			var px := lx + cos(ang) * 19.0
			var pz := lz + sin(ang) * 19.0
			if western:
				px = lx + [-12.0, -6.0, 6.0][k]
				pz = lz + 18.0
			pk.position = Vector3(px, SriLankaGeo.get_height_at(px, pz) + 0.1, pz)
			add_child(pk)

		if bool(lm.get("is_outpost", false)) and flag_scene:
			var op := Area3D.new()
			op.set_script(OutpostScript)
			op.name = "OP_" + str(lm["id"])
			var fx := lx + 20.0
			var fz := lz + 16.0
			op.position = Vector3(fx, SriLankaGeo.get_height_at(fx, fz), fz)
			op.outpost_id = str(lm["id"])
			op.outpost_name = SriLankaGeo.get_landmark_display_name(lm)
			op.owner_province = str(lm["province"])
			var flag_vis := flag_scene.instantiate()
			op.add_child(flag_vis)
			add_child(op)
			outpost_nodes[op.outpost_id] = op

		var lm_id := str(lm["id"])
		if lm_id == "lotus_tower" and skyline_scene:
			var site := Vector2(lx - 34.0, lz - 52.0)
			var sk := skyline_scene.instantiate()
			sk.position = Vector3(site.x, SriLankaGeo.get_height_at(site.x, site.y), site.y)
			add_child(sk)
			SriLankaGeo.register_site(sk)
			_add_trimesh_colliders(sk)
			_landmark_nodes.append(sk)

		# Coastal granite boulder clusters around shorelines
		if lm_id in ["galle_face", "galle_fort", "galle_lighthouse", "fort_frederick", "jaffna_fort", "matara_pier", "colombo_port"] and rock_scene:
			for r_idx in range(3):
				var ang := float(r_idx) * 1.45 - 0.8
				var rx := lx + cos(ang) * 26.0
				var rz := lz + sin(ang) * 26.0
				var ry := SriLankaGeo.get_height_at(rx, rz)
				if ry >= -1.2 and ry <= 5.5:
					var rk := rock_scene.instantiate()
					rk.position = Vector3(rx, ry - 0.2, rz)
					rk.rotation.y = ang * 1.3
					rk.scale = Vector3.ONE * (0.95 + float(r_idx) * 0.22)
					add_child(rk)
					_landmark_nodes.append(rk)

		# Coastal highway guardrails + warm golden street lamps
		if lm_id in ["colombo_kotuwa", "galle_face", "galle_fort", "ratnapura_clock", "kandy_maligawa", "kurunegala_clock"] and rail_scene:
			for g_idx in range(2):
				var gx := lx + (18.0 if g_idx == 0 else -18.0)
				var gz := lz + (14.0 if g_idx == 0 else -16.0)
				var gy := SriLankaGeo.get_height_at(gx, gz)
				if gy > 0.4:
					var rl := rail_scene.instantiate()
					rl.position = Vector3(gx, gy - 0.08, gz)
					rl.rotation.y = 0.25 if g_idx == 0 else -0.6
					add_child(rl)
					_landmark_nodes.append(rl)


func _load_model_scene(model_name: String) -> PackedScene:
	var glb_path := "res://assets/models/%s.glb" % model_name
	if ResourceLoader.exists(glb_path):
		return load(glb_path) as PackedScene
	var gltf_path := "res://assets/models/%s.gltf" % model_name
	if ResourceLoader.exists(gltf_path):
		return load(gltf_path) as PackedScene
	return null


func _add_trimesh_colliders(node: Node) -> void:
	for ch in node.get_children():
		if ch is MeshInstance3D and ch.mesh and not ch.name.begins_with("Detail"):
			ch.create_trimesh_collision()
		_add_trimesh_colliders(ch)


func _spawn_chunked_foliage() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var model_paths := {
		"coconut": "res://assets/models/coconut_palm.gltf",
		"palmyra": "res://assets/models/palmyra_palm.gltf",
		"tropical_tree": "res://assets/models/tropical_tree.gltf",
		"tea_bush": "res://assets/models/tea_bush.gltf",
	}
	var sample_meshes: Dictionary = {}
	for k in model_paths.keys():
		var pscene := load(model_paths[k]) as PackedScene
		if pscene:
			var sample := pscene.instantiate()
			var mi := _find_first_mesh_instance(sample)
			if mi and mi.mesh:
				sample_meshes[k] = mi.mesh
			sample.queue_free()

	# Partition trees into 6 x 10 spatial grid sectors for aggressive frustum & distance culling!
	var sectors: Dictionary = {}
	var quality := clampi(GameConfig.graphics_quality, 0, 3)
	var stride: int = [4, 2, 1, 1][quality]
	for tree_index in range(0, SriLankaGeo.trees.size(), stride):
		var t: Dictionary = SriLankaGeo.trees[tree_index]
		var tx := float(t["x"])
		var tz := float(t["z"])
		var k := str(t.get("k", "tropical_tree"))
		if not sample_meshes.has(k):
			continue
		var sx := clampi(int((tx + 1200.0) / 400.0), 0, 5)
		var sz := clampi(int((tz + 2000.0) / 400.0), 0, 9)
		var key := "%s_%d_%d" % [k, sx, sz]
		if not sectors.has(key):
			sectors[key] = {"kind": k, "items": []}
		sectors[key]["items"].append(t)

	for key in sectors.keys():
		var sec: Dictionary = sectors[key]
		var arr: Array = sec["items"]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = sample_meshes[sec["kind"]]
		mm.instance_count = arr.size()
		for i in range(arr.size()):
			var td: Dictionary = arr[i]
			var s := float(td.get("s", 1.0))
			var basis := Basis(Vector3.UP, float(td.get("r", 0.0))).scaled(Vector3(s, s, s))
			mm.set_instance_transform(i, Transform3D(basis, Vector3(float(td["x"]), float(td["y"]) - 0.15, float(td["z"]))))

		var mmi := MultiMeshInstance3D.new()
		mmi.name = "Fol_" + key
		mmi.multimesh = mm
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mmi)
		_foliage_batches.append(mmi)


func apply_quality_settings() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var q := clampi(GameConfig.graphics_quality, 0, 3)
	# Browser and mobile defaults keep the nearest province detailed while
	# preventing all 61 landmark scenes from rendering at once.
	var chunk_dists := [300.0, 500.0, 850.0, 1450.0]
	var fol_dists := [90.0, 140.0, 230.0, 380.0]
	var lm_dists := [220.0, 400.0, 700.0, 1200.0]

	for c in _terrain_chunks:
		if is_instance_valid(c):
			c.visibility_range_end = chunk_dists[q]
	for f in _foliage_batches:
		if is_instance_valid(f):
			f.visibility_range_end = fol_dists[q]
			f.visible = true
	for lm in _landmark_nodes:
		if is_instance_valid(lm):
			_set_vis_range_recursive(lm, lm_dists[q], q >= 2)


func _set_vis_range_recursive(n: Node, dist: float, cast_sh: bool) -> void:
	if n is GeometryInstance3D:
		n.visibility_range_end = dist
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for ch in n.get_children():
		_set_vis_range_recursive(ch, dist, cast_sh)


func _find_first_mesh_instance(node: Node) -> MeshInstance3D:
	if node is MeshInstance3D:
		return node
	for ch in node.get_children():
		var found := _find_first_mesh_instance(ch)
		if found:
			return found
	return null
