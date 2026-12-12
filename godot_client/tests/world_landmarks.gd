extends SceneTree
## Fast data/model integrity check for every province before a browser build.

var failures := 0

func _initialize() -> void:
	call_deferred("_check")

func _check() -> void:
	var geo := root.get_node("SriLankaGeo")
	assert(geo.provinces.size() == 9)
	assert(geo.landmarks.size() == 43)
	assert(geo.roads.size() >= 11)
	assert(geo.rivers.size() >= 5)
	assert(geo.lakes.size() >= 5)
	for lm in geo.landmarks:
		var path := "res://assets/models/%s.gltf" % str(lm.model)
		if not ResourceLoader.exists(path):
			path = "res://assets/models/%s.glb" % str(lm.model)
		if not ResourceLoader.exists(path):
			push_error("Missing model for %s" % str(lm.id))
			failures += 1
		if geo.get_province_id_at(float(lm.x), float(lm.z)) != str(lm.province):
			push_error("Landmark outside province %s" % str(lm.id))
			failures += 1
	print("Sri Lanka world integrity: landmarks=%d roads=%d failures=%d" % [geo.landmarks.size(), geo.roads.size(), failures])
	quit(1 if failures else 0)
