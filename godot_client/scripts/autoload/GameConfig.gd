extends Node
## Persistent game configuration, Free Fire style play/sensitivity/graphics presets, and Custom HUD layout.

const CFG_PATH := "user://mulleriya_config.cfg"

signal settings_changed

var player_name: String = "Veeraya_LK"
var player_uid: String = ""
var language: String = "en"  # "en", "si", "ta"

var home_province: String = "uthura"
var target_province: String = "dakuna"
var my_location_id: String = "jaffna_fort"
var my_location_x: float = -837.2
var my_location_z: float = -1648.0
var my_location_spawn_x: float = -837.2
var my_location_spawn_z: float = -1648.0
var play_role: String = "raid"    # "raid" or "defend"
var squad_mode: String = "squad"  # "solo" or "squad"

var network_mode: String = "offline"
var vps_host: String = "157.173.110.248"
var vps_udp_port: int = 27777
var vps_api_url: String = "http://157.173.110.248/mulleriya-api"

# Display & Optimization (default Standard = 1 for smooth 60 FPS on Android!)
var graphics_quality: int = 0   # Mobile/browser-safe default. Higher presets remain selectable.
var fps_limit: int = 60
var render_scale: float = 0.85  # 0.70 .. 1.00
var shadows_enabled: bool = false
var rain_enabled: bool = true

# Free Fire style Sensitivity (0..200 scale)
var sens_general: float = 100.0
var sens_red_dot: float = 90.0
var sens_awm_scope: float = 65.0
var sens_free_look: float = 100.0
var invert_y: bool = false
var gyro_mode: int = 0          # 0=Off, 1=Scope Only, 2=Always

# Free Fire style Play Controls
var aim_assist_mode: int = 2    # 0=Off, 1=Precision, 2=Full Default
var auto_pickup: bool = true
var left_fire_mode: int = 2     # 0=Off, 1=Scope Only, 2=Always
var vehicle_ctrl_mode: int = 0  # 0=2-Hand Pedals, 1=Joystick
var minimap_rotate: bool = false
var control_preset: int = 0     # 0=Default, 1=3-Finger Claw

# Custom HUD positions (offsets from bottom-right / bottom-left / center-bottom) & scales
var custom_hud: Dictionary = {
	"fire": {"x": -155.0, "y": -165.0, "s": 1.0},
	"left_fire": {"x": 65.0, "y": -320.0, "s": 0.9},
	"scope": {"x": -145.0, "y": -265.0, "s": 1.0},
	"jump": {"x": -250.0, "y": -148.0, "s": 1.0},
	"crouch": {"x": -250.0, "y": -68.0, "s": 1.0},
	"reload": {"x": -250.0, "y": -228.0, "s": 1.0},
	"sprint": {"x": 182.0, "y": -238.0, "s": 0.9},
}

# Audio
var master_vol: float = 0.90
var sfx_vol: float = 0.90
var ambience_vol: float = 0.65
var voice_vol: float = 0.85

# Compliance
var terms_accepted: bool = false
var blocked_players: Array[String] = []

# Character Skin & Gear Customization (0..5 Presets + Modular Overrides)
var appearance: int = 1
var avatar_style: int = -1
var char_preset: int = 0
var char_headgear: int = -1
var char_vest: int = -1
var char_tint: int = 0


func _ready() -> void:
	load_config()
	if OS.has_feature("web"):
		vps_api_url = "https://kangavena.com/mulleriya-api"
	if player_uid.is_empty():
		randomize()
		player_uid = "LK-%06X%04X" % [randi() % 0xFFFFFF, randi() % 0xFFFF]
		save_config()
	apply_runtime_settings()


func reset_hud_defaults() -> void:
	if control_preset == 1:
		# 3-Finger Claw: Left fire top-left for index finger!
		custom_hud = {
			"fire": {"x": -150.0, "y": -155.0, "s": 1.05},
			"left_fire": {"x": 180.0, "y": -480.0, "s": 1.0},
			"scope": {"x": -145.0, "y": -265.0, "s": 1.0},
			"jump": {"x": -250.0, "y": -148.0, "s": 1.0},
			"crouch": {"x": -250.0, "y": -68.0, "s": 1.0},
			"reload": {"x": -250.0, "y": -228.0, "s": 1.0},
			"sprint": {"x": 182.0, "y": -238.0, "s": 0.9},
		}
	else:
		custom_hud = {
			"fire": {"x": -155.0, "y": -165.0, "s": 1.0},
			"left_fire": {"x": 65.0, "y": -320.0, "s": 0.9},
			"scope": {"x": -145.0, "y": -265.0, "s": 1.0},
			"jump": {"x": -250.0, "y": -148.0, "s": 1.0},
			"crouch": {"x": -250.0, "y": -68.0, "s": 1.0},
			"reload": {"x": -250.0, "y": -228.0, "s": 1.0},
			"sprint": {"x": 182.0, "y": -238.0, "s": 0.9},
		}
	save_config()
	settings_changed.emit()


func load_config() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(CFG_PATH) != OK:
		return
	player_name = str(cfg.get_value("profile", "player_name", player_name))
	player_uid = str(cfg.get_value("profile", "player_uid", player_uid))
	language = str(cfg.get_value("profile", "language", language))
	home_province = str(cfg.get_value("profile", "home_province", home_province))
	target_province = str(cfg.get_value("profile", "target_province", target_province))
	my_location_id = str(cfg.get_value("profile", "my_location_id", my_location_id))
	my_location_x = float(cfg.get_value("profile", "my_location_x", my_location_x))
	my_location_z = float(cfg.get_value("profile", "my_location_z", my_location_z))
	my_location_spawn_x = float(cfg.get_value("profile", "my_location_spawn_x", my_location_x))
	my_location_spawn_z = float(cfg.get_value("profile", "my_location_spawn_z", my_location_z))
	play_role = str(cfg.get_value("profile", "play_role", play_role))
	squad_mode = str(cfg.get_value("profile", "squad_mode", squad_mode))
	vps_host = str(cfg.get_value("network", "vps_host", vps_host))
	vps_udp_port = int(cfg.get_value("network", "vps_udp_port", vps_udp_port))
	vps_api_url = str(cfg.get_value("network", "vps_api_url", vps_api_url))

	graphics_quality = clampi(int(cfg.get_value("gfx", "quality", graphics_quality)), 0, 3)
	fps_limit = int(cfg.get_value("gfx", "fps_limit", fps_limit))
	render_scale = float(cfg.get_value("gfx", "render_scale", render_scale))
	shadows_enabled = bool(cfg.get_value("gfx", "shadows", shadows_enabled))
	rain_enabled = bool(cfg.get_value("gfx", "rain", rain_enabled))

	sens_general = float(cfg.get_value("ctrl", "sens_general", sens_general))
	sens_red_dot = float(cfg.get_value("ctrl", "sens_red_dot", sens_red_dot))
	sens_awm_scope = float(cfg.get_value("ctrl", "sens_awm_scope", sens_awm_scope))
	sens_free_look = float(cfg.get_value("ctrl", "sens_free_look", sens_free_look))
	invert_y = bool(cfg.get_value("ctrl", "invert_y", invert_y))
	gyro_mode = int(cfg.get_value("ctrl", "gyro_mode", gyro_mode))
	aim_assist_mode = int(cfg.get_value("ctrl", "aim_assist_mode", aim_assist_mode))
	auto_pickup = bool(cfg.get_value("ctrl", "auto_pickup", auto_pickup))
	left_fire_mode = int(cfg.get_value("ctrl", "left_fire_mode", left_fire_mode))
	vehicle_ctrl_mode = int(cfg.get_value("ctrl", "vehicle_ctrl_mode", vehicle_ctrl_mode))
	minimap_rotate = bool(cfg.get_value("ctrl", "minimap_rotate", minimap_rotate))
	control_preset = int(cfg.get_value("ctrl", "control_preset", control_preset))

	if cfg.has_section_key("hud", "layout"):
		var saved_hud: Variant = cfg.get_value("hud", "layout", {})
		if saved_hud is Dictionary:
			for k in saved_hud.keys():
				custom_hud[k] = saved_hud[k]

	master_vol = float(cfg.get_value("audio", "master", master_vol))
	sfx_vol = float(cfg.get_value("audio", "sfx", sfx_vol))
	ambience_vol = float(cfg.get_value("audio", "ambience", ambience_vol))
	voice_vol = float(cfg.get_value("audio", "voice", voice_vol))
	terms_accepted = bool(cfg.get_value("legal", "terms_accepted", terms_accepted))
	appearance = Wardrobe.valid(int(cfg.get_value("char", "appearance", 0 if cfg.has_section_key("char", "preset") else 1)))
	avatar_style = int(cfg.get_value("char", "avatar_style", -1))
	char_preset = int(cfg.get_value("char", "preset", char_preset))
	char_headgear = int(cfg.get_value("char", "headgear", char_headgear))
	char_vest = int(cfg.get_value("char", "vest", char_vest))
	char_tint = int(cfg.get_value("char", "tint", char_tint))


func save_config() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("profile", "player_name", player_name)
	cfg.set_value("profile", "player_uid", player_uid)
	cfg.set_value("profile", "language", language)
	cfg.set_value("profile", "home_province", home_province)
	cfg.set_value("profile", "target_province", target_province)
	cfg.set_value("profile", "my_location_id", my_location_id)
	cfg.set_value("profile", "my_location_x", my_location_x)
	cfg.set_value("profile", "my_location_z", my_location_z)
	cfg.set_value("profile", "my_location_spawn_x", my_location_spawn_x)
	cfg.set_value("profile", "my_location_spawn_z", my_location_spawn_z)
	cfg.set_value("profile", "play_role", play_role)
	cfg.set_value("profile", "squad_mode", squad_mode)
	cfg.set_value("network", "vps_host", vps_host)
	cfg.set_value("network", "vps_udp_port", vps_udp_port)
	cfg.set_value("network", "vps_api_url", vps_api_url)

	cfg.set_value("gfx", "quality", graphics_quality)
	cfg.set_value("gfx", "fps_limit", fps_limit)
	cfg.set_value("gfx", "render_scale", render_scale)
	cfg.set_value("gfx", "shadows", shadows_enabled)
	cfg.set_value("gfx", "rain", rain_enabled)

	cfg.set_value("ctrl", "sens_general", sens_general)
	cfg.set_value("ctrl", "sens_red_dot", sens_red_dot)
	cfg.set_value("ctrl", "sens_awm_scope", sens_awm_scope)
	cfg.set_value("ctrl", "sens_free_look", sens_free_look)
	cfg.set_value("ctrl", "invert_y", invert_y)
	cfg.set_value("ctrl", "gyro_mode", gyro_mode)
	cfg.set_value("ctrl", "aim_assist_mode", aim_assist_mode)
	cfg.set_value("ctrl", "auto_pickup", auto_pickup)
	cfg.set_value("ctrl", "left_fire_mode", left_fire_mode)
	cfg.set_value("ctrl", "vehicle_ctrl_mode", vehicle_ctrl_mode)
	cfg.set_value("ctrl", "minimap_rotate", minimap_rotate)
	cfg.set_value("ctrl", "control_preset", control_preset)
	cfg.set_value("hud", "layout", custom_hud)

	cfg.set_value("audio", "master", master_vol)
	cfg.set_value("audio", "sfx", sfx_vol)
	cfg.set_value("audio", "ambience", ambience_vol)
	cfg.set_value("audio", "voice", voice_vol)
	cfg.set_value("legal", "terms_accepted", terms_accepted)
	cfg.set_value("char", "appearance", appearance)
	cfg.set_value("char", "avatar_style", avatar_style)
	cfg.set_value("char", "preset", char_preset)
	cfg.set_value("char", "headgear", char_headgear)
	cfg.set_value("char", "vest", char_vest)
	cfg.set_value("char", "tint", char_tint)
	cfg.save(CFG_PATH)


func apply_quality_preset(q: int) -> void:
	graphics_quality = clampi(q, 0, 3)
	match graphics_quality:
		0:  # Smooth (Max FPS on 2GB RAM phones)
			render_scale = 0.72
			shadows_enabled = false
			rain_enabled = false
		1:  # Standard (Recommended Mobile 60 FPS)
			render_scale = 0.85
			shadows_enabled = false
			rain_enabled = true
		2:  # Ultra
			render_scale = 0.95
			shadows_enabled = true
			rain_enabled = true
		3:  # Max
			render_scale = 1.00
			shadows_enabled = true
			rain_enabled = true
	apply_runtime_settings()


func reset_account_data() -> void:
	if FileAccess.file_exists(CFG_PATH):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(CFG_PATH))
	player_name = "Veeraya_LK"
	terms_accepted = false
	blocked_players.clear()
	randomize()
	player_uid = "LK-%06X%04X" % [randi() % 0xFFFFFF, randi() % 0xFFFF]
	save_config()
	apply_runtime_settings()


func apply_runtime_settings() -> void:
	sens_general = clampf(sens_general, 10.0, 200.0)
	sens_red_dot = clampf(sens_red_dot, 10.0, 200.0)
	sens_awm_scope = clampf(sens_awm_scope, 10.0, 200.0)
	sens_free_look = clampf(sens_free_look, 10.0, 200.0)
	gyro_mode = clampi(gyro_mode, 0, 2)
	control_preset = clampi(control_preset, 0, 1)
	vehicle_ctrl_mode = clampi(vehicle_ctrl_mode, 0, 1)
	left_fire_mode = clampi(left_fire_mode, 0, 2)
	aim_assist_mode = clampi(aim_assist_mode, 0, 2)
	fps_limit = 60 if fps_limit >= 60 else 30
	graphics_quality = clampi(graphics_quality, 0, 3)
	render_scale = clampf(render_scale, 0.65, 1.0)
	save_config()
	if DisplayServer.get_name() == "headless":
		return
	Engine.max_fps = fps_limit
	var vp := get_viewport()
	if vp:
		vp.scaling_3d_scale = clampf(render_scale, 0.65, 1.0)
	var master_idx := AudioServer.get_bus_index("Master")
	if master_idx >= 0:
		AudioServer.set_bus_volume_db(master_idx, linear_to_db(maxf(0.001, master_vol)))
		AudioServer.set_bus_mute(master_idx, master_vol <= 0.01)
	settings_changed.emit()
