# Mulleriya browser room

The Web export connects to the WebSocket room through the HTTPS host. Native ENet and LAN clients use separate rooms. This setup synchronizes player appearances and movement. AI runs locally on each game client.

Build from godot_client with Godot 4.7.2 after importing the assets.

```sh
godot --headless --import
godot --headless --export-release LinuxServer ../server_bin/web-room.x86_64
godot --headless --export-release Web ../dist/web/index.html
```

Install the service unit in systemd and include the Nginx location inside the kangavena.com HTTPS server. The socket listens on loopback. Run nginx -t before reloading. Publish the entire Web output in a fresh directory under /var/www/html/mulleriya/play and update the portal link and previous entry points together.

For a local test start a separate server with `godot --headless -- --server --web-room --port=28465` from godot_client. Run the two clients concurrently from the same directory.

```sh
for body in male female; do
  XDG_DATA_HOME="$(mktemp -d)" godot --headless --script res://tests/room_peer.gd -- "$body" ws://127.0.0.1:28465 &
done
wait
```

For ENet omit --web-room and use enet:28465. Both peers should report the other outfit and four clips. Snapshot byte 22 uses bit 4 for crouch and bit 5 for jumping. Byte 26 encodes horizontal speed in decimetres per second plus one, with zero reserved for older clients.
