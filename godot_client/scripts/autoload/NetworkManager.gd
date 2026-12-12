extends Node
## WebSocket browser rooms, ENet dedicated/LAN games and offline AI.
## Uses COMPRESS_RANGE_CODER, 20 Hz binary PackedByteArray snapshots, and 250m Spatial-Grid AOI culling.

const WEB_ROOM := "wss://kangavena.com/mulleriya-socket"
const CROUCH_FLAG := 0x10
const JUMP_FLAG := 0x20
const DEFAULT_GAME_PORT := 27777
const LAN_DISCOVERY_PORT := 47777
const AOI_CELL_SIZE := 250.0
const SNAPSHOT_INTERVAL := 0.05  # 20 Hz

signal connection_succeeded
signal connection_failed(reason: String)
signal server_disconnected
signal lan_room_discovered(room_info: Dictionary)
signal player_roster_changed
signal remote_snapshot_received(peer_id: int, state: Dictionary)
signal hit_event_received(attacker_id: int, target_id: int, damage: float, is_headshot: bool)
signal outpost_state_received(outpost_id: String, owner_prov: String, progress: float)
signal kill_feed_received(killer_name: String, killer_prov: String, victim_name: String, victim_prov: String, weapon: String, is_vendetta: bool)
signal quick_chat_received(sender_name: String, prov_id: String, message: String)
signal raid_alert_received(attacker_prov: String, target_prov: String)

var is_online: bool = false
var is_host: bool = false
var is_dedicated_server: bool = false

# Peer info: peer_id -> {name, uid, province, role, my_x, my_z, pos, yaw, pitch, hp, state, weapon, kills, deaths}
var peers_data: Dictionary = {}
# Outposts: outpost_id -> {owner_prov, capturing_prov, progress}
var outposts_state: Dictionary = {}
# Vendetta targets: attacker_uid -> {target_prov, expires_at}
var vendettas: Dictionary = {}

# LAN discovery UDP
var _lan_broadcaster: PacketPeerUDP
var _lan_listener: PacketPeerUDP
var _lan_broadcast_timer: float = 0.0
var _lan_room_name: String = ""
var _lan_hosting: bool = false
var _lan_listening: bool = false
var _discovered_rooms: Dictionary = {}

var _snapshot_accum: float = 0.0
var _local_state_cache: Dictionary = {}

const BAD_WORDS := ["slur1", "slur2", "hateword"]  # Extended server-side in control_plane too


func _ready() -> void:
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected_to_server)
	multiplayer.connection_failed.connect(_on_connection_failed)
	multiplayer.server_disconnected.connect(_on_server_disconnected)

	var args := OS.get_cmdline_args() + OS.get_cmdline_user_args()
	if "--server" in args or DisplayServer.get_name() == "headless":
		if "--server" in args:
			var port := DEFAULT_GAME_PORT
			for a in args:
				if a.begins_with("--port="):
					port = int(a.split("=")[1])
			call_deferred("start_web_server" if "--web-room" in args else "start_dedicated_server", port)


func _process(delta: float) -> void:
	if _lan_hosting:
		_lan_broadcast_timer += delta
		if _lan_broadcast_timer >= 1.0:
			_lan_broadcast_timer = 0.0
			_send_lan_beacon()
	if _lan_listening and _lan_listener:
		while _lan_listener.get_available_packet_count() > 0:
			var pkt := _lan_listener.get_packet()
			var sender_ip := _lan_listener.get_packet_ip()
			var txt := pkt.get_string_from_utf8()
			var parsed: Variant = JSON.parse_string(txt)
			if parsed is Dictionary and parsed.get("game") == "mulleriya":
				parsed["ip"] = sender_ip
				parsed["last_seen"] = Time.get_ticks_msec()
				var key := "%s:%d" % [sender_ip, int(parsed.get("port", DEFAULT_GAME_PORT))]
				_discovered_rooms[key] = parsed
				lan_room_discovered.emit(parsed)

	if is_online and multiplayer.has_multiplayer_peer():
		_snapshot_accum += delta
		if _snapshot_accum >= SNAPSHOT_INTERVAL:
			_snapshot_accum = 0.0
			if multiplayer.is_server():
				_broadcast_aoi_snapshots()
			elif not _local_state_cache.is_empty():
				_send_client_input_snapshot()


func start_dedicated_server(port: int = DEFAULT_GAME_PORT) -> void:
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_server(port, 64)
	if err != OK:
		push_error("Failed to start dedicated server on port %d: %s" % [port, error_string(err)])
		return
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	multiplayer.multiplayer_peer = peer
	is_online = true
	is_host = true
	is_dedicated_server = true
	_init_outposts_state()
	print("[MULLERIYA SERVER] Headless Dedicated Server listening on UDP :%d (64 max players, AOI 250m)" % port)


func start_web_server(port: int) -> void:
	var peer := WebSocketMultiplayerPeer.new()
	var err := peer.create_server(port, "127.0.0.1")
	if err != OK:
		push_error("Web room failed to bind: " + error_string(err))
		get_tree().quit(1)
		return
	multiplayer.multiplayer_peer = peer
	is_online = true
	is_host = true
	is_dedicated_server = true
	_init_outposts_state()
	print("[MULLERIYA] Browser room listening on localhost:", port)


func join_web_room(url: String = WEB_ROOM) -> bool:
	stop_network()
	var peer := WebSocketMultiplayerPeer.new()
	if not OS.has_feature("web"):
		peer.handshake_headers = PackedStringArray(["User-Agent: Mulleriya-Godot/4.7.2"])
	var err := peer.create_client(url)
	if err != OK:
		connection_failed.emit(error_string(err))
		return false
	multiplayer.multiplayer_peer = peer
	is_online = true
	GameConfig.network_mode = "vps"
	return true


func start_vps_client() -> bool:
	if OS.has_feature("web"):
		return join_web_room()
	stop_network()
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(GameConfig.vps_host, GameConfig.vps_udp_port)
	if err != OK:
		connection_failed.emit("Cannot reach VPS %s:%d" % [GameConfig.vps_host, GameConfig.vps_udp_port])
		return false
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	multiplayer.multiplayer_peer = peer
	is_online = true
	is_host = false
	GameConfig.network_mode = "vps"
	return true


func start_lan_host(room_name: String = "", port: int = DEFAULT_GAME_PORT) -> bool:
	if OS.has_feature("web"):
		connection_failed.emit("LAN Wi-Fi Hotspot requires the Android APK.")
		return false
	stop_network()
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_server(port, 16)
	if err != OK:
		connection_failed.emit("LAN Host error: %s" % error_string(err))
		return false
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	multiplayer.multiplayer_peer = peer
	is_online = true
	is_host = true
	is_dedicated_server = false
	GameConfig.network_mode = "lan_host"
	_init_outposts_state()
	_register_local_peer(1)

	_lan_room_name = room_name if not room_name.is_empty() else ("%s's Sri Lanka Room" % GameConfig.player_name)
	_lan_broadcaster = PacketPeerUDP.new()
	_lan_broadcaster.set_broadcast_enabled(true)
	_lan_hosting = true
	_send_lan_beacon()
	connection_succeeded.emit()
	return true


func join_direct_ip(ip: String, port: int = DEFAULT_GAME_PORT) -> bool:
	if OS.has_feature("web"):
		connection_failed.emit("LAN direct IP requires the Android APK.")
		return false
	stop_network()
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(ip, port)
	if err != OK:
		connection_failed.emit("Cannot connect to %s:%d" % [ip, port])
		return false
	peer.host.compress(ENetConnection.COMPRESS_RANGE_CODER)
	multiplayer.multiplayer_peer = peer
	is_online = true
	is_host = false
	GameConfig.network_mode = "lan_join"
	return true


func join_by_room_code(code: String, port: int = DEFAULT_GAME_PORT) -> bool:
	# Room code "43-01" encodes last two octets onto current local subnet prefix (fallback 192.168)
	var clean := code.strip_edges().replace(" ", "")
	var parts := clean.split("-")
	if parts.size() != 2:
		return false
	var prefix := "192.168"
	for addr in IP.get_local_addresses():
		if addr.begins_with("192.168.") or addr.begins_with("10.") or addr.begins_with("172."):
			var octs := addr.split(".")
			if octs.size() == 4:
				prefix = "%s.%s" % [octs[0], octs[1]]
				break
	var ip := "%s.%d.%d" % [prefix, int(parts[0]), int(parts[1])]
	return join_direct_ip(ip, port)


func get_local_room_code() -> String:
	for addr in IP.get_local_addresses():
		if addr == "127.0.0.1" or ":" in addr:
			continue
		var octs := addr.split(".")
		if octs.size() == 4:
			return "%02d-%02d" % [int(octs[2]), int(octs[3])]
	return "43-01"


func get_local_ipv4() -> String:
	for addr in IP.get_local_addresses():
		if addr == "127.0.0.1" or ":" in addr:
			continue
		if "." in addr:
			return addr
	return "192.168.43.1"


func start_lan_discovery() -> void:
	stop_lan_discovery()
	if OS.has_feature("web"):
		return
	_discovered_rooms.clear()
	_lan_listener = PacketPeerUDP.new()
	var err := _lan_listener.bind(LAN_DISCOVERY_PORT, "*")
	if err == OK:
		_lan_listening = true


func stop_lan_discovery() -> void:
	_lan_listening = false
	if _lan_listener:
		_lan_listener.close()
		_lan_listener = null


func start_offline_solo() -> void:
	stop_network()
	is_online = false
	is_host = true
	GameConfig.network_mode = "offline"
	_init_outposts_state()
	_register_local_peer(1)


func stop_network() -> void:
	_local_state_cache.clear()
	_lan_hosting = false
	if _lan_broadcaster:
		_lan_broadcaster.close()
		_lan_broadcaster = null
	stop_lan_discovery()
	if multiplayer.has_multiplayer_peer():
		multiplayer.multiplayer_peer.close()
		multiplayer.multiplayer_peer = null
	is_online = false
	is_host = false
	is_dedicated_server = false
	peers_data.clear()


func _send_lan_beacon() -> void:
	if not _lan_broadcaster:
		return
	var payload := JSON.stringify({
		"game": "mulleriya",
		"room": _lan_room_name,
		"host": GameConfig.player_name,
		"prov": GameConfig.home_province,
		"players": peers_data.size(),
		"port": DEFAULT_GAME_PORT,
		"code": get_local_room_code(),
	}).to_utf8_buffer()

	# 3-Tier LAN Discovery: global broadcast + multicast + every enumerated /24 subnet
	var targets: Array[String] = ["255.255.255.255", "239.255.77.77"]
	for addr in IP.get_local_addresses():
		if addr == "127.0.0.1" or ":" in addr:
			continue
		var octs := addr.split(".")
		if octs.size() == 4:
			var sub_bc := "%s.%s.%s.255" % [octs[0], octs[1], octs[2]]
			if not sub_bc in targets:
				targets.append(sub_bc)
	for t in targets:
		_lan_broadcaster.set_dest_address(t, LAN_DISCOVERY_PORT)
		_lan_broadcaster.put_packet(payload)


func _init_outposts_state() -> void:
	outposts_state.clear()
	for lm in SriLankaGeo.landmarks:
		if bool(lm.get("is_outpost", false)):
			outposts_state[str(lm["id"])] = {
				"owner_prov": str(lm["province"]),
				"capturing_prov": "",
				"progress": 0.0,
			}


func _register_local_peer(pid: int) -> void:
	peers_data[pid] = {
		"name": GameConfig.player_name,
		"uid": GameConfig.player_uid,
		"province": GameConfig.home_province,
		"target_province": GameConfig.target_province,
		"role": GameConfig.play_role,
		"my_x": GameConfig.my_location_x,
		"my_z": GameConfig.my_location_z,
		"pos": Vector3.ZERO,
		"yaw": 0.0,
		"pitch": 0.0,
		"hp": 100.0,
		"state": 0,
		"weapon": 0,
		"kills": 0,
	}


func _on_peer_connected(id: int) -> void:
	if multiplayer.is_server():
		for op_id in outposts_state.keys():
			var op: Dictionary = outposts_state[op_id]
			_rpc_sync_outpost.rpc_id(id, op_id, str(op["owner_prov"]), float(op["progress"]))


func _on_peer_disconnected(id: int) -> void:
	peers_data.erase(id)
	player_roster_changed.emit()


func _on_connected_to_server() -> void:
	_register_local_peer(multiplayer.get_unique_id())
	_rpc_register_player.rpc_id(
		1,
		GameConfig.player_name,
		GameConfig.player_uid,
		GameConfig.home_province,
		GameConfig.target_province,
		GameConfig.play_role,
		GameConfig.my_location_x,
		GameConfig.my_location_z
	)
	connection_succeeded.emit()


func _on_connection_failed() -> void:
	stop_network()
	connection_failed.emit("Connection timed out or rejected by server.")


func _on_server_disconnected() -> void:
	stop_network()
	server_disconnected.emit()


func push_local_state(pos: Vector3, yaw: float, pitch: float, hp: float, state_flags: int, weapon_idx: int, speed: float = -1.0) -> void:
	_local_state_cache = {
		"speed": speed,
		"appearance": GameConfig.appearance,
		"style": GameConfig.avatar_style,
		"pos": pos, "yaw": yaw, "pitch": pitch,
		"hp": hp, "state": state_flags, "weapon": weapon_idx
	}
	var my_id := 1 if not is_online else multiplayer.get_unique_id()
	if peers_data.has(my_id):
		peers_data[my_id]["pos"] = pos
		peers_data[my_id]["yaw"] = yaw
		peers_data[my_id]["hp"] = hp
		peers_data[my_id]["appearance"] = GameConfig.appearance
		peers_data[my_id]["style"] = GameConfig.avatar_style
		peers_data[my_id]["speed"] = speed
		peers_data[my_id]["state"] = state_flags
		peers_data[my_id]["weapon"] = weapon_idx


func _pack_snapshot(pid: int, d: Dictionary) -> PackedByteArray:
	var buf := PackedByteArray()
	buf.resize(28)
	buf.encode_s32(0, pid)
	var pos: Vector3 = d.get("pos", Vector3.ZERO)
	buf.encode_float(4, pos.x)
	buf.encode_float(8, pos.y)
	buf.encode_float(12, pos.z)
	buf.encode_s16(16, int(clampf(rad_to_deg(float(d.get("yaw", 0.0))) * 50.0, -32767.0, 32767.0)))
	buf.encode_s16(18, int(clampf(rad_to_deg(float(d.get("pitch", 0.0))) * 50.0, -32767.0, 32767.0)))
	buf.encode_u16(20, int(clampf(float(d.get("hp", 100.0)), 0.0, 200.0)))
	buf.encode_u8(22, int(d.get("state", 0)))
	buf.encode_u8(23, int(d.get("weapon", 0)))
	# Byte 24 was reserved. Keep packet size and legacy zero unchanged.
	var appearance := Wardrobe.valid(int(d.get("appearance", 0)))
	buf.encode_u8(24, appearance)
	buf.encode_u8(25, 1 + Wardrobe.style_for(appearance, int(d.get("style", -1))))
	# Horizontal speed in decimetres per second. Old packets use zero.
	var speed := float(d.get("speed", -1.0))
	buf.encode_u8(26, 0 if speed < 0 else 1 + clampi(roundi(speed * 10), 0, 254))
	return buf


func _unpack_snapshot(buf: PackedByteArray) -> Dictionary:
	return {
		"peer_id": buf.decode_s32(0),
		"speed": (buf.decode_u8(26) - 1) * 0.1 if buf.size() >= 27 and buf.decode_u8(26) else -1.0,
		"appearance": Wardrobe.valid(buf.decode_u8(24)) if buf.size() >= 25 else 0,
		"style": buf.decode_u8(25) - 1 if buf.size() >= 26 else -1,
		"pos": Vector3(buf.decode_float(4), buf.decode_float(8), buf.decode_float(12)),
		"yaw": deg_to_rad(float(buf.decode_s16(16)) / 50.0),
		"pitch": deg_to_rad(float(buf.decode_s16(18)) / 50.0),
		"hp": float(buf.decode_u16(20)),
		"state": int(buf.decode_u8(22)),
		"weapon": int(buf.decode_u8(23)),
	}


func _send_client_input_snapshot() -> void:
	var my_id := multiplayer.get_unique_id()
	var buf := _pack_snapshot(my_id, _local_state_cache)
	_rpc_client_snapshot.rpc_id(1, buf)


func _broadcast_aoi_snapshots() -> void:
	for receiver_id in peers_data.keys():
		if receiver_id == 1 and is_dedicated_server:
			continue
		var recv_pos: Vector3 = peers_data[receiver_id].get("pos", Vector3.ZERO)
		var rcx := int(floor(recv_pos.x / AOI_CELL_SIZE))
		var rcz := int(floor(recv_pos.z / AOI_CELL_SIZE))
		for src_id in peers_data.keys():
			if src_id == receiver_id or not peers_data[src_id].has("appearance"):
				continue
			var src_pos: Vector3 = peers_data[src_id].get("pos", Vector3.ZERO)
			var scx := int(floor(src_pos.x / AOI_CELL_SIZE))
			var scz := int(floor(src_pos.z / AOI_CELL_SIZE))
			# 3x3 Spatial-Grid AOI culling (750m x 750m neighborhood around player)
			if abs(scx - rcx) <= 1 and abs(scz - rcz) <= 1:
				var pkt := _pack_snapshot(src_id, peers_data[src_id])
				if receiver_id == 1:
					remote_snapshot_received.emit(src_id, _unpack_snapshot(pkt))
				else:
					_rpc_server_snapshot.rpc_id(receiver_id, pkt)


@rpc("any_peer", "reliable")
func _rpc_register_player(p_name: String, p_uid: String, p_prov: String, p_target: String, p_role: String, mx: float, mz: float) -> void:
	if not multiplayer.is_server():
		return
	var sid := multiplayer.get_remote_sender_id()
	peers_data[sid] = {
		"name": p_name.substr(0, 20),
		"uid": p_uid,
		"province": p_prov,
		"target_province": p_target,
		"role": p_role,
		"my_x": mx,
		"my_z": mz,
		"pos": Vector3(mx, SriLankaGeo.get_height_at(mx, mz) + 1.2, mz),
		"yaw": 0.0,
		"pitch": 0.0,
		"hp": 100.0,
		"state": 0,
		"weapon": 0,
		"kills": 0,
	}
	if p_role == "raid":
		_rpc_raid_alert.rpc(p_prov, p_target)
	# Sync roster to all peers
	for pid in peers_data.keys():
		var d: Dictionary = peers_data[pid]
		_rpc_peer_meta.rpc(pid, str(d["name"]), str(d["province"]), str(d["role"]))
	player_roster_changed.emit()


@rpc("authority", "reliable")
func _rpc_peer_meta(pid: int, p_name: String, p_prov: String, p_role: String) -> void:
	if not peers_data.has(pid):
		peers_data[pid] = {}
	peers_data[pid]["name"] = p_name
	peers_data[pid]["province"] = p_prov
	peers_data[pid]["role"] = p_role
	player_roster_changed.emit()


@rpc("any_peer", "unreliable_ordered")
func _rpc_client_snapshot(pkt: PackedByteArray) -> void:
	if pkt.size() != 28 or not multiplayer.is_server():
		return
	var sid := multiplayer.get_remote_sender_id()
	var s := _unpack_snapshot(pkt)
	if peers_data.has(sid):
		# A peer chooses one appearance per connection. Avoid per-frame model reloads.
		if not peers_data[sid].has("appearance"):
			peers_data[sid]["appearance"] = s["appearance"]
			peers_data[sid]["style"] = s["style"]
		peers_data[sid]["pos"] = s["pos"]
		peers_data[sid]["yaw"] = s["yaw"]
		peers_data[sid]["pitch"] = s["pitch"]
		peers_data[sid]["hp"] = s["hp"]
		peers_data[sid]["speed"] = s["speed"]
		peers_data[sid]["state"] = s["state"]
		peers_data[sid]["weapon"] = s["weapon"]


@rpc("authority", "unreliable_ordered")
func _rpc_server_snapshot(pkt: PackedByteArray) -> void:
	if pkt.size() != 28:
		return
	var s := _unpack_snapshot(pkt)
	var pid := int(s["peer_id"])
	if peers_data.has(pid):
		peers_data[pid]["pos"] = s["pos"]
		peers_data[pid]["yaw"] = s["yaw"]
		peers_data[pid]["hp"] = s["hp"]
		peers_data[pid]["state"] = s["state"]
		peers_data[pid]["weapon"] = s["weapon"]
	remote_snapshot_received.emit(pid, s)


func report_hit_to_server(target_peer_id: int, damage: float, is_headshot: bool, weapon_name: String) -> void:
	if is_online and not multiplayer.is_server():
		_rpc_report_hit.rpc_id(1, target_peer_id, damage, is_headshot, weapon_name)
	elif is_online and multiplayer.is_server():
		_process_authoritative_hit(1, target_peer_id, damage, is_headshot, weapon_name)


@rpc("any_peer", "reliable")
func _rpc_report_hit(target_peer_id: int, damage: float, is_headshot: bool, weapon_name: String) -> void:
	if not multiplayer.is_server():
		return
	var attacker := multiplayer.get_remote_sender_id()
	_process_authoritative_hit(attacker, target_peer_id, clampf(damage, 1.0, 140.0), is_headshot, weapon_name)


func _process_authoritative_hit(attacker_id: int, target_id: int, damage: float, is_headshot: bool, weapon_name: String) -> void:
	if not peers_data.has(target_id) or not peers_data.has(attacker_id):
		return
	var td: Dictionary = peers_data[target_id]
	var ad: Dictionary = peers_data[attacker_id]
	td["hp"] = maxf(0.0, float(td.get("hp", 100.0)) - damage)
	_rpc_hit_confirmed.rpc(attacker_id, target_id, damage, is_headshot)
	if float(td["hp"]) <= 0.0:
		ad["kills"] = int(ad.get("kills", 0)) + 1
		td["hp"] = 100.0
		var is_vend := vendettas.has(str(td.get("uid", "")))
		vendettas[str(ad.get("uid", ""))] = {"target_prov": str(td.get("province", "")), "t": Time.get_ticks_msec()}
		_rpc_kill_feed.rpc(str(ad["name"]), str(ad["province"]), str(td["name"]), str(td["province"]), weapon_name, is_vend)
		submit_war_points(str(ad["province"]), 25 if is_vend else 15)


@rpc("authority", "reliable")
func _rpc_hit_confirmed(attacker_id: int, target_id: int, damage: float, is_headshot: bool) -> void:
	hit_event_received.emit(attacker_id, target_id, damage, is_headshot)


@rpc("authority", "reliable")
func _rpc_kill_feed(kname: String, kprov: String, vname: String, vprov: String, weapon: String, is_vend: bool) -> void:
	kill_feed_received.emit(kname, kprov, vname, vprov, weapon, is_vend)


@rpc("authority", "reliable")
func _rpc_raid_alert(att_prov: String, tgt_prov: String) -> void:
	raid_alert_received.emit(att_prov, tgt_prov)


@rpc("authority", "reliable")
func _rpc_sync_outpost(op_id: String, owner_prov: String, progress: float) -> void:
	outposts_state[op_id] = {"owner_prov": owner_prov, "progress": progress}
	outpost_state_received.emit(op_id, owner_prov, progress)


func send_quick_chat(msg: String) -> void:
	var clean := msg.strip_edges().substr(0, 80)
	for bw in BAD_WORDS:
		clean = clean.replacen(bw, "***")
	if is_online and multiplayer.has_multiplayer_peer():
		_rpc_quick_chat.rpc(GameConfig.player_name, GameConfig.home_province, clean)
	else:
		quick_chat_received.emit(GameConfig.player_name, GameConfig.home_province, clean)


@rpc("any_peer", "call_local", "reliable")
func _rpc_quick_chat(sender: String, prov_id: String, msg: String) -> void:
	if sender in GameConfig.blocked_players:
		return
	quick_chat_received.emit(sender, prov_id, msg)


func submit_war_points(prov_id: String, pts: int) -> void:
	if GameConfig.vps_api_url.is_empty():
		return
	var http := HTTPRequest.new()
	add_child(http)
	http.request_completed.connect(func(_res, _code, _hdrs, _body): http.queue_free())
	var body := JSON.stringify({
		"province_id": prov_id,
		"points": pts,
		"player_uid": GameConfig.player_uid,
		"player_name": GameConfig.player_name,
	})
	http.request(GameConfig.vps_api_url + "/war/score", ["Content-Type: application/json"], HTTPClient.METHOD_POST, body)
