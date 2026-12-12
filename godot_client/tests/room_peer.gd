extends SceneTree
## Launch twice against a running room with -- male|female ws://127.0.0.1:PORT (or enet:PORT).
var network
var avatar
var expected := 0
var observed := {}
var ready_at := 0

func _initialize() -> void:
	call_deferred("_join")

func _join() -> void:
	var args := OS.get_cmdline_user_args()
	var female := args[0] == "female"
	var config := root.get_node("GameConfig")
	config.appearance = Wardrobe.encode(female, Wardrobe.FULL)
	config.avatar_style = 20 if female else 3
	config.player_name = "Kit test " + args[0]
	config.play_role = "defend"
	expected = Wardrobe.encode(not female, Wardrobe.FULL)
	network = root.get_node("NetworkManager")
	network.remote_snapshot_received.connect(_snapshot)
	network.connection_succeeded.connect(func(): ready_at = Time.get_ticks_msec())
	network.connection_failed.connect(func(msg): printerr(msg); quit(1))
	if args[1].begins_with("enet:"):
		network.join_direct_ip("127.0.0.1", int(args[1].get_slice(":", 1)))
	else:
		network.join_web_room(args[1])

func _snapshot(pid: int, state: Dictionary) -> void:
	if state.appearance != expected:
		return
	if not avatar:
		avatar = load("res://scripts/player/RemotePlayerVisual.gd").new()
		root.add_child(avatar)
		avatar.setup_remote(pid, "Test", "basnahira")
		avatar._show_avatar(state.appearance, state.style)
		avatar.set_process(false)
		assert(avatar._soldier_vis.find_child("Cloth_Pants_Straps", true, false))
		assert(avatar._soldier_vis.find_child("Mask_Crown_Ears", true, false))
	avatar.apply_snapshot(state)
	avatar._process(0.05)
	var clip: String = avatar._anim_player.current_animation
	if not observed.has(clip):
		print("REMOTE ", pid, " outfit=", expected, " clip=", clip)
	observed[clip] = true

func _process(_delta: float) -> bool:
	var now := Time.get_ticks_msec()
	if now > 20000:
		printerr("FAIL ", observed)
		quit(1)
	elif ready_at:
		var step := int((now-ready_at) / 550) % 4
		var flags: int = 3 | (network.JUMP_FLAG if step == 2 else 0)
		var speed := [0.0, 7.4, 4.5, 2.5][step] as float
		network.push_local_state(Vector3(25, 4 if step == 2 else 3, 10), 0, 0, 100, flags, 0, speed)
		if now-ready_at > 5500 and observed.has_all(["Kolam_Idle","Kolam_Run","Kolam_Walk","Kolam_Jump"]):
			print("PASS: ", observed)
			network.stop_network()
			quit()
	return false
