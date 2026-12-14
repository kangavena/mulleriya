extends Node3D
## Master 3D Match World: builds chunked Sri Lanka island, lighting/monsoon weather, C-130 plane,
## periodic supply airdrops, driveable vehicles, local player, distance-culled AI bots, and HUD.

var terrain_builder: Node3D
var c130_plane: Node3D
var local_player: CharacterBody3D
var hud: CanvasLayer
var _remote_puppets: Dictionary = {}
var _rain_fx: CPUParticles3D
var _monsoon_timer: float = 0.0
var _airdrop_timer: float = 25.0
var _raining: bool = false
var _zone_center: Vector2 = Vector2.ZERO
var _zone_radius: float = 1600.0
var _zone_ring: MeshInstance3D
var _zone_dmg_tick: float = 0.0


func _ready() -> void:
	_setup_environment()
	_build_world()
	_spawn_vehicles()
	_spawn_c130()

	if DisplayServer.get_name() != "headless" and not NetworkManager.is_dedicated_server:
		_spawn_local_player_and_hud()
		if GameConfig.graphics_quality >= 1:
			_spawn_tactical_bots()
		AudioManager.start_ambience()
	else:
		print("[MULLERIYA SERVER] Dedicated 3D Sri Lanka World ready with %d landmarks." % SriLankaGeo.landmarks.size())

	NetworkManager.remote_snapshot_received.connect(_on_remote_snapshot)
	NetworkManager.player_roster_changed.connect(_sync_remote_puppets)
	GameConfig.settings_changed.connect(_apply_gfx_settings)


func _setup_environment() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var env_node := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color("#76b8e3")
	sky_mat.sky_horizon_color = Color("#d2e7ef")
	sky_mat.ground_horizon_color = Color("#d2e7ef")
	sky.sky_material = sky_mat
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.85
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = GameConfig.graphics_quality >= 2
	env.glow_intensity = 0.25
	env.glow_bloom = 0.08
	env.fog_enabled = true
	env.fog_light_color = Color(0.72, 0.84, 0.91)
	env.fog_density = 0.00046
	env_node.environment = env
	add_child(env_node)

	var sun := DirectionalLight3D.new()
	sun.name = "TropicalSun"
	sun.rotation_degrees = Vector3(-48.0, -105.0, 0.0)
	sun.light_color = Color(1.0, 0.97, 0.91)
	sun.light_energy = 1.15
	sun.shadow_enabled = GameConfig.shadows_enabled
	sun.directional_shadow_max_distance = 130.0
	add_child(sun)

	_rain_fx = CPUParticles3D.new()
	_rain_fx.amount = 110
	_rain_fx.lifetime = 0.85
	_rain_fx.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_rain_fx.emission_box_extents = Vector3(16.0, 1.0, 16.0)
	_rain_fx.direction = Vector3(-0.15, -1.0, 0.05)
	_rain_fx.initial_velocity_min = 24.0
	_rain_fx.initial_velocity_max = 30.0
	_rain_fx.emitting = false
	var rm := BoxMesh.new()
	rm.size = Vector3(0.03, 0.70, 0.03)
	_rain_fx.mesh = rm
	var rmat := StandardMaterial3D.new()
	rmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rmat.albedo_color = Color(0.72, 0.86, 0.98, 0.45)
	rmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_rain_fx.material_override = rmat
	add_child(_rain_fx)


func _build_world() -> void:
	var tb_script := load("res://scripts/world/IslandTerrainBuilder.gd")
	terrain_builder = Node3D.new()
	terrain_builder.set_script(tb_script)
	terrain_builder.name = "IslandTerrainBuilder"
	add_child(terrain_builder)
	terrain_builder.build_island()


func _spawn_vehicles() -> void:
	var vscript := load("res://scripts/player/VehicleController.gd")
	for vd in SriLankaGeo.vehicles:
		var veh := CharacterBody3D.new()
		veh.set_script(vscript)
		veh.vehicle_id = str(vd["id"])
		veh.vehicle_type = str(vd["type"])
		veh.position = Vector3(float(vd["x"]), float(vd["y"]) + 0.5, float(vd["z"]))
		veh.rotation.y = float(vd.get("yaw", 0.0))
		add_child(veh)


func _spawn_c130() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var p := load("res://assets/models/c130_plane.gltf") as PackedScene
	if p:
		c130_plane = p.instantiate()
		c130_plane.name = "C130DropPlane"
		c130_plane.visible = false
		add_child(c130_plane)


func _spawn_local_player_and_hud() -> void:
	var pscript := load("res://scripts/player/PlayerController.gd")
	local_player = CharacterBody3D.new()
	local_player.set_script(pscript)
	local_player.name = "LocalPlayer"
	add_child(local_player)
	# Let newly-created terrain/building shapes enter the physics space before
	# resolving a custom defend spawn against nearby buildings.
	await get_tree().physics_frame
	local_player.start_match_spawn(c130_plane)

	var hud_script := load("res://scripts/ui/GameHUD.gd")
	hud = CanvasLayer.new()
	hud.set_script(hud_script)
	add_child(hud)
	hud.bind_player(local_player, terrain_builder)


func _spawn_tactical_bots() -> void:
	var bscript := load("res://scripts/player/BotController.gd")
	var target_lms := SriLankaGeo.get_landmarks_for_province(GameConfig.target_province)
	var home_lms := SriLankaGeo.get_landmarks_for_province(GameConfig.home_province)

	var def_prov := GameConfig.home_province if GameConfig.play_role == "defend" else GameConfig.target_province
	var def_lms := home_lms if GameConfig.play_role == "defend" else target_lms
	var raid_prov := GameConfig.target_province if GameConfig.play_role == "defend" else GameConfig.home_province

	var idx := 1
	for lm in def_lms:
		var pos := Vector3(float(lm["x"]), SriLankaGeo.get_height_at(float(lm["x"]), float(lm["z"])), float(lm["z"]))
		for _k in range(2):
			var bot := CharacterBody3D.new()
			bot.set_script(bscript)
			add_child(bot)
			bot.setup_bot("%s_Def_%d" % [def_prov.substr(0, 3).to_upper(), idx], def_prov, pos, false)
			idx += 1

	var drop_anchor := Vector3(GameConfig.my_location_x, 0.0, GameConfig.my_location_z)
	if GameConfig.play_role == "raid" and not target_lms.is_empty():
		var tlm: Dictionary = target_lms[0]
		drop_anchor = Vector3(float(tlm["x"]), 0.0, float(tlm["z"]))
	for r in range(5):
		var bot := CharacterBody3D.new()
		bot.set_script(bscript)
		add_child(bot)
		bot.setup_bot("%s_Raid_%d" % [raid_prov.substr(0, 3).to_upper(), r + 1], raid_prov, drop_anchor, true)

	for lm in SriLankaGeo.landmarks:
		if str(lm["province"]) != def_prov and randf() < 0.25:
			var b2 := CharacterBody3D.new()
			b2.set_script(bscript)
			add_child(b2)
			var lp := Vector3(float(lm["x"]), float(lm["y"]), float(lm["z"]))
			b2.setup_bot("Patrol_%s" % str(lm["province"]).substr(0, 3).to_upper(), str(lm["province"]), lp, false)


func _process(delta: float) -> void:
	if DisplayServer.get_name() == "headless":
		return
	if _rain_fx and is_instance_valid(local_player):
		_rain_fx.global_position = local_player.global_position + Vector3(0, 14.0, 0)
		_monsoon_timer += delta
		if _monsoon_timer >= 40.0:
			_monsoon_timer = 0.0
			_raining = not _raining
		_rain_fx.emitting = _raining and GameConfig.rain_enabled

	# Periodic Supply Airdrop near active combat zone
	_airdrop_timer -= delta
	if _airdrop_timer <= 0.0 and is_instance_valid(local_player):
		_airdrop_timer = 75.0
		_spawn_supply_airdrop()

	# Shrinking Battle Royale Safe Zone Ring (centered on defended/target province)
	if _zone_ring == null:
		var z_prov_id := GameConfig.home_province if GameConfig.play_role == "defend" else GameConfig.target_province
		var t_prov := SriLankaGeo.get_province_info(z_prov_id)
		_zone_center = Vector2(float(t_prov.get("seed_x", -750.0)), float(t_prov.get("seed_z", 900.0)))
		_zone_ring = MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 1.0
		cyl.bottom_radius = 1.0
		cyl.height = 180.0
		cyl.rings = 1
		cyl.radial_segments = 32
		_zone_ring.mesh = cyl
		var zmat := StandardMaterial3D.new()
		zmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		zmat.albedo_color = Color(0.15, 0.65, 1.0, 0.22)
		zmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		zmat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_zone_ring.material_override = zmat
		_zone_ring.position = Vector3(_zone_center.x, 70.0, _zone_center.y)
		add_child(_zone_ring)
	_zone_radius = maxf(120.0, _zone_radius - delta * 4.5)
	_zone_ring.scale = Vector3(_zone_radius, 1.0, _zone_radius)
	if is_instance_valid(local_player) and local_player.state == 3:
		var p2 := Vector2(local_player.global_position.x, local_player.global_position.z)
		if p2.distance_to(_zone_center) > _zone_radius:
			_zone_dmg_tick += delta
			if _zone_dmg_tick >= 1.0:
				_zone_dmg_tick = 0.0
				if local_player.has_method("take_damage"):
					local_player.take_damage(4.0, "SAFE ZONE", "zone", "STORM", false)


func _spawn_supply_airdrop() -> void:
	var LootScript := load("res://scripts/world/LootPickup.gd")
	var ax := local_player.global_position.x + randf_range(-60.0, 60.0)
	var az := local_player.global_position.z + randf_range(-60.0, 60.0)
	var ay := SriLankaGeo.get_height_at(ax, az)
	if ay < 2.0:
		return
	var pk := Area3D.new()
	pk.set_script(LootScript)
	pk.pickup_type = "airdrop"
	pk.position = Vector3(ax, ay + 80.0, az)
	add_child(pk)
	var tw := get_tree().create_tween()
	tw.tween_property(pk, "position:y", ay + 0.1, 6.0)
	NetworkManager.raid_alert_received.emit("SUPPLY", "AIRDROP")


func _sync_remote_puppets() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var my_id := 1 if not NetworkManager.is_online else multiplayer.get_unique_id()
	for pid in _remote_puppets.keys():
		if not NetworkManager.peers_data.has(pid):
			_remote_puppets[pid].queue_free()
			_remote_puppets.erase(pid)
	var rscript := load("res://scripts/player/RemotePlayerVisual.gd")
	for pid in NetworkManager.peers_data.keys():
		if pid == my_id or pid == 1 and NetworkManager.is_dedicated_server:
			continue
		if not _remote_puppets.has(pid):
			var d: Dictionary = NetworkManager.peers_data[pid]
			var pup := CharacterBody3D.new()
			pup.set_script(rscript)
			add_child(pup)
			pup.setup_remote(pid, str(d.get("name", "Player")), str(d.get("province", "basnahira")))
			_remote_puppets[pid] = pup


func _on_remote_snapshot(pid: int, state: Dictionary) -> void:
	if not _remote_puppets.has(pid):
		_sync_remote_puppets()
	if _remote_puppets.has(pid) and is_instance_valid(_remote_puppets[pid]):
		_remote_puppets[pid].apply_snapshot(state)


func _apply_gfx_settings() -> void:
	var sun := get_node_or_null("TropicalSun") as DirectionalLight3D
	if sun:
		sun.shadow_enabled = GameConfig.shadows_enabled
	var cam := get_viewport().get_camera_3d()
	if cam:
		cam.far = [680.0, 1050.0, 1550.0, 2400.0][clampi(GameConfig.graphics_quality, 0, 3)]
