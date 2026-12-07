# AGENTS.md — මුල්ලේරියා (Mulleriya) | Sri Lanka 9-Province 3D Battleground

## Project Overview
**මුල්ලේරියා (Mulleriya)** is a 3D tactical military & tropical Sri Lanka open-world battleground game for Android (16:9 landscape) and headless Linux dedicated servers, built with **Godot 4.7.2 (GDScript)**.

## Core Architectural Invariants
1. **Engine & Renderer**: Godot 4.7.2 using GDScript. Mobile renderer uses `gl_compatibility` for broad Sri Lankan Android GPU compatibility (Adreno/Mali, 2 GB+ RAM), with PBR `StandardMaterial3D` textures, baked/directional tropical sun lighting, and `CPUParticles3D` (never `GPUParticles3D`).
2. **Real 3D Models & Textures**: All landmarks, characters, vehicles, weapons, trees, and structures are real multi-part `.glb` (glTF 2.0) models with real UV-mapped PBR textures (albedo + normal + roughness), never bare primitive boxes.
3. **Unified Binary (Dual-Mode Multiplayer)**:
   - One Godot project in `godot_client/` runs as:
     - **Online Mobile Client** (connecting to VPS Dedicated Server `157.173.110.248:27777` UDP + HTTP Control Plane)
     - **Zero-Data Local Wi-Fi / Hotspot Listen Server & Client** (ENet Listen Server + 3-tier `PacketPeerUDP` LAN discovery on port `47777` + `XX-YY` Room Code / Direct IP fallback)
     - **Headless Linux Dedicated Server** (`--headless --server`)
     - **Offline Solo Practice / AI Raid & Defend**
4. **Accurate 9-Province Sri Lanka Map**:
   - `2400 m × 4000 m` island world matching Sri Lanka's authentic teardrop coastline, Jaffna peninsula, lagoons, highway corridors, central highlands, and all 9 provinces with iconic recreated landmarks (Colombo Kotuwa & Lotus Tower, Galle Face, Galle Dutch Fort & Lighthouse, Jaffna Fort & Nallur, Kandy Maligawa & Lake, Athugala Rock, Ruwanwelisaya Stupa, Trinco Fort Frederick & Oil Tanks, Nine Arch Bridge, Ratnapura Clock Tower & Gem Pits).
5. **Two Core Modes — Attack vs Defend ("My Location")**:
   - **Attack (පහර දෙන්න / Air Raid)**: Players select a Target Province to invade, board a 3D tactical transport plane flying across Sri Lanka, jump, skydive, parachute, and land in the target province.
   - **Defend (ආරක්ෂා කරන්න / Home Defense)**: Players pick a Home Province, pin their **My Location** spawn base within it, spawn directly at their saved **My Location**, and defend their province against incoming raiders in the sky or on the ground.
6. **Inclusive Compliance & Safety**:
   - All-Island Tactical Championship framing across all 9 provinces; trilingual Sinhala / Tamil / English UI and quick-chat; UGC Report / Mute / Block controls; zero PII stored.
