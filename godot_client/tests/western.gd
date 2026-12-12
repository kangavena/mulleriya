extends SceneTree
## Validate the imported meshes at their gameplay scale, including vehicle and home spawns.

var footprints := {}
var failures := 0


func _initialize() -> void:
	call_deferred("_test")


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failures += 1


func add_site(model: String, point: Vector2) -> void:
	var scene := load("res://assets/models/%s.glb" % model) as PackedScene
	var site := scene.instantiate() as Node3D
	root.add_child(site)
	site.position = Vector3(point.x, 0, point.y)
	site.name = model
	var geo := root.get_node("SriLankaGeo")
	geo.register_site(site)
	var bounds: Rect2 = geo.western_footprints[site.name]
	var spawn: Vector3 = geo.ground_spawn(point.x, point.y, 0.4)
	check(not bounds.has_point(Vector2(spawn.x, spawn.z)), model + " blocked custom pin")
	var meshes := site.find_children("*", "MeshInstance3D", true, false)
	check(meshes.size() >= 2, model + " missing geometry")
	for mesh in meshes:
		for i in mesh.mesh.get_surface_count():
			var mat := mesh.mesh.surface_get_material(i) as StandardMaterial3D
			check(mat != null and mat.albedo_texture != null and mat.normal_texture != null and mat.roughness_texture != null, model + " incomplete PBR")
	for other in footprints:
		check(not bounds.grow(2).intersects(footprints[other]), model + " overlaps " + other)
	footprints[model] = bounds
	site.free()


func _test() -> void:
	var geo := root.get_node("SriLankaGeo")
	var homes: Array = geo.get_landmarks_for_province("basnahira")
	check(homes.size() == 11, "Unexpected Western landmark count")
	add_site("colombo_skyline", geo.SKYLINE)
	for lm in homes:
		add_site(lm.model, Vector2(lm.x, lm.z))
		check(geo.get_province_id_at(lm.x, lm.z) == "basnahira", lm.id + " outside Western")
		check(geo.get_nearest_landmark(lm.x, lm.z + 22).id == lm.id, lm.id + " wrong HUD at spawn")
	for model in footprints:
		var bounds: Rect2 = footprints[model]
		for lm in homes:
			check(not bounds.grow(2).has_point(Vector2(lm.x, lm.z + 22)), lm.id + " blocked home")
		for v in geo.vehicles:
			check(not bounds.grow(1).has_point(Vector2(v.x, v.z)), v.id + " inside " + model)
	print("Western sites checked ", footprints.size(), " failures ", failures)
	quit(1 if failures else 0)
