extends CanvasLayer
## Zero-Data Wi-Fi / Mobile Hotspot LAN Lobby Browser (3-Tier UDP Discovery + Room Code + Direct IP).

signal lan_match_started

var _rooms_box: VBoxContainer
var _status_lbl: Label
var _code_input: LineEdit
var _ip_input: LineEdit
var _seen_keys: Dictionary = {}


func _ready() -> void:
	layer = 35
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.02, 0.04, 0.08, 0.85)
	add_child(bg)

	var panel := PanelContainer.new()
	panel.theme = Localization.ui_theme
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(780, 520)
	panel.position = Vector2(-390, -260)
	add_child(panel)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	panel.add_child(vb)

	var header := HBoxContainer.new()
	vb.add_child(header)
	var title := Label.new()
	title.text = Localization.tr_key("lan_play")
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color(1.0, 0.82, 0.25))
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)

	var close_btn := Button.new()
	close_btn.text = "✕"
	close_btn.pressed.connect(func():
		NetworkManager.stop_lan_discovery()
		queue_free()
	)
	header.add_child(close_btn)

	_status_lbl = Label.new()
	_status_lbl.text = "Local IP: %s  |  Your Room Code: %s  |  Scanning Wi-Fi / Hotspot..." % [NetworkManager.get_local_ipv4(), NetworkManager.get_local_room_code()]
	_status_lbl.add_theme_color_override("font_color", Color(0.45, 0.92, 0.98))
	vb.add_child(_status_lbl)

	# Host Room Button
	var host_btn := Button.new()
	host_btn.text = "📡 HOST ZERO-DATA LAN ROOM (Share Code: %s)" % NetworkManager.get_local_room_code()
	host_btn.custom_minimum_size = Vector2(0, 48)
	host_btn.modulate = Color(0.45, 1.0, 0.65)
	host_btn.pressed.connect(func():
		if NetworkManager.start_lan_host():
			lan_match_started.emit()
			queue_free()
	)
	vb.add_child(host_btn)

	# Room Code & Direct IP Fallback Row
	var join_row := HBoxContainer.new()
	join_row.add_theme_constant_override("separation", 8)
	vb.add_child(join_row)

	_code_input = LineEdit.new()
	_code_input.placeholder_text = "Room Code (e.g. 43-01)"
	_code_input.custom_minimum_size = Vector2(180, 38)
	join_row.add_child(_code_input)

	var code_btn := Button.new()
	code_btn.text = "JOIN BY CODE"
	code_btn.pressed.connect(func():
		if NetworkManager.join_by_room_code(_code_input.text):
			_status_lbl.text = "Connecting via Room Code %s..." % _code_input.text
	)
	join_row.add_child(code_btn)

	_ip_input = LineEdit.new()
	_ip_input.placeholder_text = "Or Direct IP (e.g. 192.168.43.1)"
	_ip_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	join_row.add_child(_ip_input)

	var ip_btn := Button.new()
	ip_btn.text = "JOIN IP"
	ip_btn.pressed.connect(func():
		if not _ip_input.text.strip_edges().is_empty():
			NetworkManager.join_direct_ip(_ip_input.text.strip_edges())
			_status_lbl.text = "Connecting to %s..." % _ip_input.text.strip_edges()
	)
	join_row.add_child(ip_btn)

	var lbl_found := Label.new()
	lbl_found.text = "Discovered Local Wi-Fi / Hotspot Games:"
	vb.add_child(lbl_found)

	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(sc)
	_rooms_box = VBoxContainer.new()
	_rooms_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(_rooms_box)

	NetworkManager.lan_room_discovered.connect(_on_room_found)
	NetworkManager.connection_succeeded.connect(func():
		lan_match_started.emit()
		queue_free()
	)
	NetworkManager.connection_failed.connect(func(r): _status_lbl.text = "Error: " + r)
	NetworkManager.start_lan_discovery()


func _on_room_found(info: Dictionary) -> void:
	var ip := str(info.get("ip", ""))
	var port := int(info.get("port", 27777))
	var key := "%s:%d" % [ip, port]
	if _seen_keys.has(key):
		return
	_seen_keys[key] = true
	var btn := Button.new()
	btn.text = "JOIN: %s  |  Province: %s  |  IP: %s  |  Code: %s" % [
		str(info.get("room", "LAN Room")),
		str(info.get("prov", "")).to_upper(),
		ip,
		str(info.get("code", ""))
	]
	btn.pressed.connect(func():
		NetworkManager.join_direct_ip(ip, port)
		_status_lbl.text = "Joining %s..." % ip
	)
	_rooms_box.add_child(btn)
