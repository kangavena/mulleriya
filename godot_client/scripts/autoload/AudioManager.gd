extends Node
## Pooled 2D & 3D spatialized sound effect manager for weapons, plane, parachute, vehicles, and UI.

var _streams: Dictionary = {}
var _players_2d: Array[AudioStreamPlayer] = []
var _ambience_player: AudioStreamPlayer
var _loop_player: AudioStreamPlayer
var _headless: bool = false


func _ready() -> void:
	_headless = DisplayServer.get_name() == "headless"
	if _headless:
		return
	var names := [
		"rifle_shot", "smg_shot", "sniper_shot", "pistol_shot", "reload",
		"empty_click", "hitmarker", "headshot", "explosion", "footstep",
		"plane_engine", "wind_skydive", "parachute_open", "tuktuk_engine",
		"tuktuk_horn", "bus_engine", "tropical_ambience", "ui_click",
		"outpost_capture", "alert_raid"
	]
	for n in names:
		var path := "res://assets/audio/%s.wav" % n
		if ResourceLoader.exists(path):
			_streams[n] = load(path)
	for i in range(10):
		var p := AudioStreamPlayer.new()
		add_child(p)
		_players_2d.append(p)
	_ambience_player = AudioStreamPlayer.new()
	add_child(_ambience_player)
	_loop_player = AudioStreamPlayer.new()
	add_child(_loop_player)


func play_sfx(name: String, volume_scale: float = 1.0, pitch: float = 1.0) -> void:
	if _headless or not _streams.has(name):
		return
	var p := _get_free_player()
	p.stream = _streams[name]
	p.volume_db = linear_to_db(maxf(0.001, GameConfig.sfx_vol * volume_scale))
	p.pitch_scale = pitch
	p.play()


func play_sfx_3d(name: String, world_pos: Vector3, max_dist: float = 140.0, volume_scale: float = 1.0) -> void:
	if _headless or not _streams.has(name):
		return
	var vp := get_viewport()
	if not vp:
		return
	var cam := vp.get_camera_3d()
	if cam and cam.global_position.distance_to(world_pos) > max_dist:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = _streams[name]
	p.max_distance = max_dist
	p.volume_db = linear_to_db(maxf(0.001, GameConfig.sfx_vol * volume_scale))
	get_tree().current_scene.add_child(p)
	p.global_position = world_pos
	p.finished.connect(p.queue_free)
	p.play()


func start_ambience() -> void:
	if _headless or not _streams.has("tropical_ambience"):
		return
	var st: AudioStream = _streams["tropical_ambience"]
	if st is AudioStreamWAV:
		st.loop_mode = AudioStreamWAV.LOOP_FORWARD
		st.loop_end = int(st.mix_rate * 2.0)
	_ambience_player.stream = st
	_ambience_player.volume_db = linear_to_db(maxf(0.001, GameConfig.ambience_vol * 0.55))
	if not _ambience_player.playing:
		_ambience_player.play()


func set_loop_sound(name: String, volume_scale: float = 0.7) -> void:
	if _headless:
		return
	if name.is_empty():
		_loop_player.stop()
		return
	if not _streams.has(name):
		return
	var st: AudioStream = _streams[name]
	if st is AudioStreamWAV:
		st.loop_mode = AudioStreamWAV.LOOP_FORWARD
		st.loop_end = int(st.mix_rate * 2.0)
	if _loop_player.stream != st or not _loop_player.playing:
		_loop_player.stream = st
		_loop_player.play()
	_loop_player.volume_db = linear_to_db(maxf(0.001, GameConfig.sfx_vol * volume_scale))


func stop_all_loops() -> void:
	if _headless:
		return
	if _loop_player:
		_loop_player.stop()
	if _ambience_player:
		_ambience_player.stop()


func _get_free_player() -> AudioStreamPlayer:
	for p in _players_2d:
		if not p.playing:
			return p
	return _players_2d[0]
