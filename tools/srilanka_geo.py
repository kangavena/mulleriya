#!/usr/bin/env python3
"""
Authentic Sri Lanka 9-Province geographic projection, dense GPS coastline + lagoons,
airtight topological province borders, rivers/tanks, on-land highway network,
heightmap, splatmap, and minimap/warmap generator.
"""

import json
import os
import struct
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt

try:
    with open(os.path.join(os.path.dirname(__file__), "..", "godot_client", "assets", "data", "srilanka_osm_roads.json"), encoding="utf-8") as _road_file:
        OSM_ROADS = json.load(_road_file)
except (OSError, json.JSONDecodeError):
    OSM_ROADS = []

WORLD_W = 2400.0  # X: -1200 .. +1200 (West to East)
WORLD_H = 4000.0  # Z: -2000 .. +2000 (North to South)

LAT_MIN, LAT_MAX = 5.91, 9.84
LON_MIN, LON_MAX = 79.64, 81.89
LAT_CENTER = 0.5 * (LAT_MIN + LAT_MAX)
LON_CENTER = 0.5 * (LON_MIN + LON_MAX)
DEG_TO_METERS = 920.0


def latlon_to_xz(lat: float, lon: float):
    x = (lon - LON_CENTER) * DEG_TO_METERS
    z = (LAT_CENTER - lat) * DEG_TO_METERS
    return float(x), float(z)


def pt(lat: float, lon: float):
    x, z = latlon_to_xz(lat, lon)
    return (round(x, 1), round(z, 1))


def chaikin_subdivide(pts, iterations=1):
    res = list(pts)
    for _ in range(iterations):
        nxt = []
        n = len(res)
        for i in range(n):
            p0 = res[i]
            p1 = res[(i + 1) % n]
            nxt.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
            nxt.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
        res = nxt
    return res


# Authentic clockwise Sri Lanka GPS coastline (68 control points capturing Point Pedro,
# Jaffna Peninsula, Elephant Pass, Trinco Koddiyar Bay, Batticaloa, Yala, Dondra Head,
# Galle, Colombo, Negombo, Kalpitiya Peninsula, Puttalam Lagoon & Mannar Island)
MAIN_COAST_LATLON = [
    # North (Jaffna Peninsula North Coast: Point Pedro -> Chavakachcheri -> Elephant Pass)
    (9.832, 80.228), (9.818, 80.295), (9.740, 80.352), (9.655, 80.425),
    (9.580, 80.445), (9.505, 80.460), (9.455, 80.405), (9.435, 80.465),
    # Northeast (Mullaitivu -> Kokkilai -> Pulmoddai -> Nilaveli -> Trincomalee Koddiyar Bay)
    (9.280, 80.815), (9.020, 80.960), (8.835, 81.085), (8.665, 81.205),
    (8.580, 81.258), (8.532, 81.236), (8.555, 81.168), (8.480, 81.195), (8.458, 81.288),
    # East Coast (Kalkudah -> Batticaloa -> Kalmunai -> Pottuvil/Arugam Bay -> Yala East)
    (8.230, 81.455), (7.935, 81.575), (7.725, 81.718), (7.410, 81.828),
    (7.145, 81.868), (6.845, 81.842), (6.545, 81.728), (6.335, 81.545),
    # South Coast (Hambantota -> Tangalle -> Matara -> Dondra Head -> Weligama -> Galle)
    (6.125, 81.145), (6.025, 80.825), (5.920, 80.592), (5.942, 80.455),
    (5.975, 80.320), (6.025, 80.212),
    # Southwest / West Coast (Hikkaduwa -> Bentota -> Kalutara -> Colombo -> Negombo -> Chilaw)
    (6.145, 80.095), (6.425, 79.992), (6.585, 79.955), (6.795, 79.882),
    (6.935, 79.840), (7.055, 79.855), (7.215, 79.832), (7.575, 79.798),
    (7.845, 79.805),
    # Kalpitiya Spit & Puttalam Lagoon mouth -> Wilpattu coast
    (8.055, 79.725), (8.245, 79.748), (8.210, 79.812), (8.025, 79.825),
    (8.225, 79.875), (8.455, 79.915), (8.695, 79.928),
    # Mannar Island causeway + Palk Bay -> Pooneryn -> Jaffna Fort peninsula
    (8.925, 79.975), (9.035, 79.765), (9.085, 79.865), (9.005, 80.025),
    (9.215, 80.095), (9.435, 80.105), (9.495, 80.215), (9.520, 80.125),
    (9.555, 80.025), (9.660, 79.975), (9.740, 79.910), (9.812, 80.025),
    (9.835, 80.125),
]

# Airtight shared-edge 9-province topological partition (zero gaps/slivers)
PROVINCES = [
    {
        "id": "uthura",
        "name_en": "Northern (Uthura Chargers)",
        "name_si": "උතුර (උතුරු චාර්ජර්ස්)",
        "name_ta": "வடக்கு (உதுர சார்ஜர்ஸ்)",
        "faction": "Uthura Chargers",
        "color": "#F97316",
        "capital": "Jaffna",
        "seed_xz": latlon_to_xz(9.20, 80.42),
        "poly_latlon": [
            (8.75, 79.50), (9.98, 79.50), (9.98, 81.25), (8.95, 81.25),
            (8.88, 80.88), (8.72, 80.42), (8.72, 80.15),
        ],
        "underdog_mult": 1.45,
    },
    {
        "id": "wayamba",
        "name_en": "North Western (Wayamba Hawks)",
        "name_si": "වයඹ (වයඹ හෝක්ස්)",
        "name_ta": "வடமேல் (வயம்ப ஹாக்ஸ்)",
        "faction": "Wayamba Hawks",
        "color": "#14B8A6",
        "capital": "Kurunegala",
        "seed_xz": latlon_to_xz(7.78, 80.12),
        "poly_latlon": [
            (7.30, 79.50), (8.75, 79.50), (8.72, 80.15), (8.25, 80.22),
            (7.92, 80.52), (7.62, 80.48), (7.28, 80.44), (7.30, 80.18),
        ],
        "underdog_mult": 1.12,
    },
    {
        "id": "uthuru_mada",
        "name_en": "North Central (Rajarata Sentinels)",
        "name_si": "උතුරු මැද (රජරට සෙන්ටිනල්ස්)",
        "name_ta": "வடமத்திய (ரஜரட்ட சென்டினல்ஸ்)",
        "faction": "Rajarata Sentinels",
        "color": "#D97706",
        "capital": "Anuradhapura",
        "seed_xz": latlon_to_xz(8.35, 80.55),
        "poly_latlon": [
            (8.72, 80.15), (8.72, 80.42), (8.88, 80.88), (8.38, 81.06),
            (7.86, 80.94), (7.92, 80.52), (8.25, 80.22),
        ],
        "underdog_mult": 1.31,
    },
    {
        "id": "nagenahira",
        "name_en": "Eastern (Trinco Sharks)",
        "name_si": "නැගෙනහිර (ත්‍රිකුණා ෂාර්ක්ස්)",
        "name_ta": "கிழக்கு (திருகோணமலை ஷார்க்ஸ்)",
        "faction": "Trinco Sharks",
        "color": "#06B6D4",
        "capital": "Trincomalee",
        "seed_xz": latlon_to_xz(7.85, 81.45),
        "poly_latlon": [
            (8.88, 80.88), (8.95, 81.25), (8.95, 82.05), (6.50, 82.05),
            (6.50, 81.65), (7.15, 81.55), (7.58, 81.28), (7.48, 81.02),
            (7.86, 80.94), (8.38, 81.06),
        ],
        "underdog_mult": 1.16,
    },
    {
        "id": "madhyama",
        "name_en": "Central (Kandurata Tuskers)",
        "name_si": "මධ්‍යම (කඳුරට ටස්කර්ස්)",
        "name_ta": "மத்திய (கந்துரட்ட டஸ்கர்ஸ்)",
        "faction": "Kandurata Tuskers",
        "color": "#9333EA",
        "capital": "Kandy",
        "seed_xz": latlon_to_xz(7.28, 80.68),
        "poly_latlon": [
            (7.92, 80.52), (7.86, 80.94), (7.48, 81.02), (7.10, 80.98),
            (6.78, 80.80), (6.82, 80.48), (7.28, 80.44), (7.62, 80.48),
        ],
        "underdog_mult": 1.05,
    },
    {
        "id": "basnahira",
        "name_en": "Western (Metro Vipers)",
        "name_si": "බස්නාහිර (මෙට්‍රෝ වයිපර්ස්)",
        "name_ta": "மேல் (மெட்ரோ வைப்பர்ஸ்)",
        "faction": "Metro Vipers",
        "color": "#1E90FF",
        "capital": "Colombo",
        "seed_xz": latlon_to_xz(6.93, 79.96),
        "poly_latlon": [
            (7.30, 79.50), (7.30, 80.18), (7.08, 80.22), (6.82, 80.24),
            (6.50, 80.18), (6.43, 80.04), (6.43, 79.50),
        ],
        "underdog_mult": 1.00,
    },
    {
        "id": "sabaragamuwa",
        "name_en": "Sabaragamuwa (Ratna Wolves)",
        "name_si": "සබරගමුව (රත්න වුල්ව්ස්)",
        "name_ta": "சபரகமுவா (ரத்ன வுல்வ்ஸ்)",
        "faction": "Ratna Wolves",
        "color": "#2563EB",
        "capital": "Ratnapura",
        "seed_xz": latlon_to_xz(6.72, 80.44),
        "poly_latlon": [
            (7.30, 80.18), (7.28, 80.44), (6.82, 80.48), (6.78, 80.80),
            (6.36, 80.82), (6.36, 80.32), (6.43, 80.04), (6.50, 80.18),
            (6.82, 80.24), (7.08, 80.22),
        ],
        "underdog_mult": 1.10,
    },
    {
        "id": "uva",
        "name_en": "Uva (Uva Falcons)",
        "name_si": "ඌව (ඌව ෆැල්කන්ස්)",
        "name_ta": "ஊவா (ஊவா பால்கன்ஸ்)",
        "faction": "Uva Falcons",
        "color": "#16A34A",
        "capital": "Badulla",
        "seed_xz": latlon_to_xz(6.92, 81.18),
        "poly_latlon": [
            (7.48, 81.02), (7.58, 81.28), (7.15, 81.55), (6.50, 81.65),
            (6.40, 81.15), (6.36, 80.82), (6.78, 80.80), (7.10, 80.98),
        ],
        "underdog_mult": 1.31,
    },
    {
        "id": "dakuna",
        "name_en": "Southern (Ruhuna Raiders)",
        "name_si": "දකුණ (රුහුණු රේඩර්ස්)",
        "name_ta": "தென் (ருஹுணு ரெய்டர்ஸ்)",
        "faction": "Ruhuna Raiders",
        "color": "#DC2626",
        "capital": "Galle",
        "seed_xz": latlon_to_xz(6.08, 80.58),
        "poly_latlon": [
            (6.43, 79.50), (6.43, 80.04), (6.36, 80.32), (6.36, 80.82),
            (6.40, 81.15), (6.50, 81.65), (6.50, 82.05), (5.80, 82.05), (5.80, 79.50),
        ],
        "underdog_mult": 1.08,
    },
]


def _lm(lid, prov, en, si, ta, lat, lon, model, pad=75.0, outpost=True, spawn_offset_z=0.0):
    x, z = latlon_to_xz(lat, lon)
    return {
        "id": lid, "province": prov, "name_en": en, "name_si": si, "name_ta": ta,
        "x": round(x, 1), "z": round(z, 1), "pad_r": pad, "model": model,
        "is_outpost": outpost, "my_loc": True,
        "spawn_x": round(x, 1), "spawn_z": round(z + spawn_offset_z, 1),
    }


LANDMARKS = [
    # Western Province (Basnahira)
    _lm("colombo_kotuwa", "basnahira", "Colombo Kotuwa", "කොළඹ කොටුව", "கொழும்பு கோட்டை", 6.935, 79.855, "kotuwa_fort_building", 90.0, True),
    _lm("galle_face", "basnahira", "Galle Face Green", "ගාලු මුවදොර", "காலி முகத்திடல்", 6.912, 79.865, "galle_face_promenade", 85.0, True),
    _lm("lotus_tower", "basnahira", "Lotus Tower Spire", "නෙළුම් කුළුණ", "தாமரை கோபுரம்", 6.928, 79.888, "lotus_tower", 75.0, False),
    _lm("colombo_port", "basnahira", "Colombo Port Terminal", "කොළඹ වරාය", "கொழும்பு துறைமுகம்", 6.956, 79.865, "port_terminal", 85.0, True),
    _lm("negombo_base", "basnahira", "Negombo BIA Airfield", "මීගමුව කඳවුර", "நீர்கொழும்பு தளம்", 7.180, 79.885, "airfield_hangar", 85.0, False),
    _lm("independence_hall", "basnahira", "Independence Memorial Hall", "නිදහස් චතුරශ්‍රය", "சுதந்திர சதுக்கம்", 6.903, 79.920, "independence_hall", 70.0, True),
    _lm("gangaramaya_lake", "basnahira", "Beira Lake & Seema Malaka", "බේරේ වැව සහ සීමා මාලකය", "பீரா ஏரி சீமா மாலகா", 6.915, 79.895, "gangaramaya_lake", 65.0, False),
    _lm("kelaniya_vihara", "basnahira", "Kelaniya Raja Maha Vihara", "කැලණි රජමහා විහාරය", "களனி ரஜமஹா விகாரை", 6.952, 79.935, "kelaniya_vihara", 70.0, True),
    _lm("kalutara_bodhiya", "basnahira", "Kalutara Bodhiya & Chaitya", "කළුතර බෝධිය", "களுத்துறை போதி", 6.588, 79.978, "kalutara_bodhiya", 75.0, True),
    _lm("nelum_pokuna", "basnahira", "Nelum Pokuna Theatre", "නෙළුම් පොකුණ රඟහල", "நெலும் பொகுண அரங்கம்", 6.910, 79.940, "nelum_pokuna", 65.0, False),
    _lm("town_hall", "basnahira", "Colombo Town Hall", "කොළඹ නගර ශාලාව", "கொழும்பு நகர மண்டபம்", 6.920, 79.915, "town_hall", 65.0, False),
    _lm("red_mosque", "basnahira", "Jami Ul-Alfar Red Mosque", "ජාමි උල් අල්ෆර් රතු පල්ලිය", "ஜாமி உல் அல்ஃபர் சிவப்பு பள்ளிவாசல்", 6.9385, 79.8518, "red_mosque", 60.0, False),
    _lm("sri_lanka_parliament", "basnahira", "Parliament of Sri Lanka", "ශ්‍රී ලංකා පාර්ලිමේන්තුව", "இலங்கை பாராளுமன்றம்", 6.8868008, 79.9186098, "sri_lanka_parliament", 90.0, True),

    # Southern Province (Dakuna)
    _lm("galle_fort", "dakuna", "Galle Dutch Fort", "ගාල්ල කොටුව", "காலி கோட்டை", 6.038, 80.220, "galle_fort_bastion", 95.0, True),
    _lm("galle_lighthouse", "dakuna", "Galle Lighthouse", "ගාල්ල ප්‍රදීපාගාරය", "காலி கலங்கரை விளக்கம்", 6.032, 80.260, "lighthouse", 65.0, False),
    _lm("matara_pier", "dakuna", "Matara Star Fort & Pier", "මාතර තාරකා කොටුව", "மாத்தறை நட்சத்திர கோட்டை", 5.952, 80.548, "matara_star_fort", 85.0, True),
    _lm("hambantota_port", "dakuna", "Hambantota Harbor", "හම්බන්තොට වරාය", "அம்பாந்தோட்டை துறைமுகம்", 6.135, 81.120, "hambantota_port", 90.0, True),
    _lm("yala_base", "dakuna", "Yala Frontier Camp", "යාල කඳවුර", "யால முகாம்", 6.365, 81.460, "yala_frontier_camp", 80.0, True),
    _lm("dondra_lighthouse", "dakuna", "Dondra Head Lighthouse", "දෙවුන්දර ප්‍රදීපාගාරය", "தெவுந்தர கலங்கரை விளக்கம்", 5.9213083, 80.5940917, "dondra_lighthouse", 65.0, False),
    _lm("weherahena_viharaya", "dakuna", "Weherahena Rajamaha Viharaya", "වෙහෙරහේන රජමහා විහාරය", "வெஹெரஹேன ராஜமகா விகாரை", 5.9528924, 80.5753886, "weherahena_viharaya", 80.0, True),

    # Northern Province (Uthura)
    _lm("jaffna_fort", "uthura", "Jaffna Dutch Fort", "යාපනය කොටුව", "யாழ்ப்பாணம் கோட்டை", 9.665, 80.015, "jaffna_dutch_star_fort", 90.0, True),
    _lm("nallur_temple", "uthura", "Nallur Gopuram Plaza", "නල්ලූර් මන්දිරය", "நல்லூர் கோபுரம்", 9.674, 80.058, "nallur_kandaswamy_complex", 80.0, True),
    _lm("jaffna_library", "uthura", "Jaffna Library Dome", "යාපනය පුස්තකාලය", "யாழ்ப்பாணம் நூலகம்", 9.662, 80.038, "jaffna_public_library", 65.0, False),
    _lm("elephant_pass", "uthura", "Elephant Pass Causeway", "අලිමංකඩ පාලම", "ஆனையிறவு பாலம்", 9.505, 80.415, "elephant_pass_causeway", 80.0, True),
    _lm("mannar_fort", "uthura", "Mannar Island Fort", "මන්නාරම බලකොටුව", "மன்னார் கோட்டை", 8.980, 79.920, "mannar_star_fort", 80.0, True),
    _lm("vavuniya_tank", "uthura", "Vavuniya Tank", "වවුනියාව වැව", "வவுனியா குளம்", 8.765, 80.495, "vavuniya_tank_complex", 80.0, True),
    _lm("keerimalai_temple", "uthura", "Keerimalai Naguleswaram Temple", "කීරிமලේ නාගුලේශ්වරම් කෝවිල", "கீரிமலை நகுலேஸ்வரம் கோயில்", 9.8134984, 80.0125066, "keerimalai_temple", 65.0, False),
    _lm("nagadeepa_viharaya", "uthura", "Nagadeepa Rajamaha Viharaya", "නාගදීප රජමහා විහාරය", "நயினாதீவு நாகதீப ராஜமகா விகாரை", 9.6191654, 79.7741327, "nagadeepa_viharaya", 75.0, False),

    # Central Province (Madhyama)
    # Keep the landmark at the temple; place its home spawn beyond the south
    # entrance approach so players do not begin inside the precinct walls.
    _lm("kandy_maligawa", "madhyama", "Kandy Maligawa & Lake", "මහනුවර මාලිගාව", "கண்டி தலதா மாளிகை", 7.293632, 80.641387, "kandy_maligawa", 95.0, True, 44.0),
    _lm("kandy_clock", "madhyama", "Kandy Town Clock", "මහනුවර ඔරලෝසු කණුව", "கண்டி கடிகார கோபுரம்", 7.290, 80.600, "clock_tower_plaza", 70.0, False),
    _lm("nuwara_eliya_ridge", "madhyama", "Pedro Tea Factory & Estate", "පේදුරු තේ කර්මාන්තශාලාව හා වත්ත", "பேதுரு தேயிலைத் தொழிற்சாலை மற்றும் தோட்டம்", 6.96996, 80.79562, "tea_factory_tower", 85.0, True),
    _lm("sigiriya_rock", "madhyama", "Sigiriya Lion Rock", "සීගිරිය පර්වතය", "சிகிரியா சிங்கக் குன்று", 7.95694, 80.75972, "sigiriya_rock", 110.0, True),
    _lm("dambulla_cave_temple", "madhyama", "Dambulla Cave Temple", "දඹුල්ල රජමහා විහාරය", "தம்புள்ளை குகைக் கோயில்", 7.8565844, 80.6484247, "dambulla_cave_temple", 85.0, True),
    _lm("ambuluwawa_tower", "madhyama", "Ambuluwawa Biodiversity Complex", "අම්බුළුවාව ජෛව විවිධත්ව සංකීර්ණය", "அம்புலுவாவ பல்லுயிர் மையம்", 7.1615218, 80.5473552, "ambuluwawa_tower", 85.0, True),

    # North Western Province (Wayamba)
    _lm("athugala_rock", "wayamba", "Athugala Elephant Rock", "ඇතුගල පර්වතය", "அத்துகல யானைக் குன்று", 7.486, 80.375, "athugala_elephant_rock", 85.0, True),
    _lm("kurunegala_clock", "wayamba", "Kurunegala Tower", "කුරුණෑගල නගරය", "குருநாகல் நகரம்", 7.485, 80.340, "kurunegala_war_memorial_tower", 75.0, True),
    _lm("puttalam_wind", "wayamba", "Kalpitiya & Puttalam Wind", "පුත්තලම සුළං බලාගාරය", "புத்தளம் காற்றாலை", 8.035, 79.845, "kalpitiya_wind_farm", 90.0, True),
    _lm("yapahuwa_rock", "wayamba", "Yapahuwa Rock Fortress", "යාපහුව පර්වත බලකොටුව", "யாப்பஹுவா பாறைக் கோட்டை", 7.8162582, 80.3109526, "yapahuwa_fortress", 90.0, True),
    _lm("munneswaram_kovil", "wayamba", "Munneswaram Kovil", "මුන්නේශ්වරම් කෝවිල", "முன்னேஸ்வரம் கோயில்", 7.5809187, 79.8167601, "munneswaram_kovil", 80.0, True),

    # North Central Province (Uthuru Mada)
    _lm("ruwanwelisaya", "uthuru_mada", "Anuradhapura Great Stupa", "රුවන්වැලිසෑය චතුරශ්‍රය", "ருவான்வெலிசாயா", 8.350, 80.396, "ruwanwelisaya_great_stupa", 100.0, True),
    _lm("tissa_wewa", "uthuru_mada", "Tissa Wewa Bund", "තිසා වැව් බැම්ම", "திச வாவி", 8.338, 80.352, "tissa_wewa_complex", 80.0, True),
    _lm("polonnaruwa_ruins", "uthuru_mada", "Polonnaruwa Citadel", "පොළොන්නරුව බලකොටුව", "பொலன்னறுவை கோட்டை", 7.940, 81.000, "polonnaruwa_royal_citadel", 90.0, True),
    _lm("jetavanaramaya", "uthuru_mada", "Jetavanaramaya Stupa", "ජේතවනාරාම ස්තූපය", "ஜேதவனாராம தூபி", 8.351575, 80.403589, "jetavanaramaya", 90.0, True),
    _lm("mihintale_sacred_city", "uthuru_mada", "Mihintale Sacred City", "මිහින්තලේ පූජා නගරය", "மிஹிந்தலை புனித நகரம்", 8.3544581, 80.5160353, "mihintale_sacred_city", 95.0, True),

    # Eastern Province (Nagenahira)
    _lm("fort_frederick", "nagenahira", "Trinco Fort Frederick", "ත්‍රිකුණාමලය කොටුව", "திருகோணமலை கோட்டை", 8.57894, 81.24276, "fort_frederick", 85.0, True),
    _lm("trinco_tanks", "nagenahira", "Trinco Oil Tank Farm", "තෙල් ටැංකි සංකීර්ණය", "எண்ணெய் தளம்", 8.55245, 81.18606, "oil_tank_farm", 90.0, True),
    _lm("batticaloa_bridge", "nagenahira", "Batticaloa Lagoon Bridge", "මඩකලපුව පාලම", "மட்டக்களப்பு பாலம்", 7.719444, 81.706944, "kallady_lady_manning_bridge", 85.0, True),
    _lm("arugam_bay", "nagenahira", "Arugam Bay Outpost", "ආරුගම්බේ කඳවුර", "அறுகம் பே தளம்", 6.8404, 81.8368, "arugam_bay_scene", 75.0, True),
    _lm("koneswaram_temple", "nagenahira", "Koneswaram Temple", "කෝනේශ්වරම් කෝවිල", "கோணேஸ்வரம் கோயில்", 8.58250, 81.24556, "koneswaram_temple", 75.0, False),
    _lm("seruwawila_viharaya", "nagenahira", "Seruwawila Mangala Rajamaha Viharaya", "සේරුවාවිල මංගල රජමහා විහාරය", "சேருவாவில மங்கள ராஜமகா விகாரை", 8.370656, 81.3191751, "seruwawila_viharaya", 90.0, True),

    # Uva Province
    _lm("nine_arch", "uva", "Ella Nine Arch Viaduct", "ආරුක්කු නවය පාලම", "ஒன்பது வளைவு பாலம்", 6.876, 81.060, "nine_arch_bridge", 85.0, True, 48.0),
    _lm("badulla_clock", "uva", "Badulla Town Clock", "බදුල්ල නගරය", "பதுளை நகரம்", 6.989, 81.055, "clock_tower_plaza", 80.0, True),
    _lm("dunhinda_falls", "uva", "Dunhinda Waterfall Gorge", "දුන්හිඳ දියඇල්ල", "துன்ஹிந்த நீர்வீழ்ச்சி", 7.018, 81.062, "waterfall_outpost", 75.0, True),
    _lm("kataragama_shrine", "uva", "Kataragama Sacred City", "කතරගම පූජා නගරය", "கதிர்காமம்", 6.422, 81.335, "kataragama_sacred_city", 80.0, True),
    _lm("muthiyangana_vihara", "uva", "Muthiyangana Raja Maha Viharaya", "මුතියංගණ රජමහා විහාරය", "முத்தியங்கனை ராஜமகா விகாரை", 6.9840698, 81.0611542, "muthiyangana_vihara", 75.0, True),
    _lm("buduruwagala_rock_carvings", "uva", "Buduruwagala Rock Carvings", "බුදුරුවගල ගල් කැටයම්", "புதுருவகல பாறைச் சிற்பங்கள்", 6.687014, 81.0783616, "buduruwagala_rock_carvings", 90.0, True),

    # Sabaragamuwa Province
    _lm("ratnapura_clock", "sabaragamuwa", "Ratnapura Clock Tower", "රත්නපුර ඔරලෝසු කණුව", "இரத்தினபுரி கடிகார கோபுரம்", 6.682, 80.399, "ratnapura_memorial_clock", 90.0, True),
    _lm("gem_pits", "sabaragamuwa", "Ratnapura Gem Pits", "රත්නපුර මැණික් පතල්", "இரத்தினபுரி இரத்தின குழிகள்", 6.665, 80.435, "ratnapura_gem_mine", 85.0, True),
    _lm("sinharaja_gate", "sabaragamuwa", "Sinharaja Canopy Base", "සිංහරාජ කඳවුර", "சிங்கராஜா முகாம்", 6.415, 80.420, "sinharaja_kudawa_gate", 85.0, True),
    _lm("saman_dewalaya", "sabaragamuwa", "Sabaragamuwa Maha Saman Dewalaya", "සබරගමුව මහ සමන් දේවාලය", "சபரகமுவ மகா சமன் தேவாலயம்", 6.6904943, 80.379852, "saman_dewalaya", 80.0, True),
    _lm("sri_pada_sacred_peak", "sabaragamuwa", "Sri Pada Sacred Peak", "ශ්‍රී පාද පූජනීය කන්ද", "ஸ்ரீ பாத புனித மலை", 6.8095306, 80.4994213, "sri_pada_sacred_peak", 100.0, True),
]

# On-land Sri Lankan Highway Network (routed cleanly via Elephant Pass, Dambulla, Kandy, Ratnapura, Ella, etc.)
HIGHWAYS = [
    # A2 Coastal Highway: Negombo -> Colombo -> Kalutara -> Galle -> Matara -> Hambantota -> Yala
    [pt(7.180, 79.885), pt(6.956, 79.865), pt(6.935, 79.855), pt(6.912, 79.865), pt(6.588, 79.978), pt(6.145, 80.125), pt(6.038, 80.220), pt(5.952, 80.548), pt(6.135, 81.120), pt(6.365, 81.460), pt(6.845, 81.790)],
    # A1 Colombo - Kandy Highway
    [pt(6.935, 79.855), pt(6.952, 79.935), pt(7.160, 80.190), pt(7.290, 80.600), pt(7.293, 80.642)],
    # A9 Kandy - Dambulla - Anuradhapura - Vavuniya - Elephant Pass - Jaffna
    [pt(7.293, 80.642), pt(7.650, 80.640), pt(7.95694, 80.75972), pt(8.180, 80.540), pt(8.350, 80.396), pt(8.765, 80.495), pt(9.250, 80.440), pt(9.505, 80.415), pt(9.665, 80.015), pt(9.674, 80.058)],
    # A4 High-Level Road: Colombo -> Independence Sq -> Ratnapura -> Ella -> Badulla -> Batticaloa
    [pt(6.935, 79.855), pt(6.915, 79.895), pt(6.903, 79.920), pt(6.780, 80.160), pt(6.682, 80.399), pt(6.665, 80.680), pt(6.876, 81.060), pt(6.989, 81.055), pt(7.350, 81.350), pt(7.715, 81.685)],
    # West-North Highway: Negombo -> Chilaw -> Puttalam -> Anuradhapura & Kurunegala Link
    [pt(7.180, 79.885), pt(7.575, 79.815), pt(8.035, 79.845), pt(8.220, 80.150), pt(8.350, 80.396)],
    [pt(7.160, 80.190), pt(7.485, 80.340), pt(7.920, 80.380), pt(8.350, 80.396)],
    # Polonnaruwa - Trincomalee & Batticaloa Links
    [pt(7.650, 80.640), pt(7.860, 80.650), pt(7.940, 81.000), pt(8.320, 81.100), pt(8.568, 81.155), pt(8.582, 81.205)],
    [pt(7.940, 81.000), pt(7.820, 81.360), pt(7.715, 81.685)],
    # Highland Link: Kandy -> Nuwara Eliya -> Ella & Southern Link: Hambantota -> Kataragama
    [pt(7.293, 80.642), pt(6.96996, 80.79562), pt(6.876, 81.060)],
    [pt(6.135, 81.120), pt(6.422, 81.335)],
    # Mannar Causeway Road
    [pt(8.765, 80.495), pt(8.880, 80.180), pt(8.980, 79.920)],
]

# Authentic Sri Lankan River Basins (Mahaweli 335km, Kelani, Kalu, Walawe, Malwathu Oya)
RIVERS = [
    # Mahaweli Ganga: Central Highlands -> Kandy -> Polonnaruwa -> Trincomalee Koddiyar Bay
    [pt(6.970, 80.620), pt(7.285, 80.620), pt(7.450, 80.980), pt(7.940, 81.020), pt(8.460, 81.220)],
    # Kelani Ganga: Sabaragamuwa -> Kelaniya -> Colombo Port mouth
    [pt(6.920, 80.420), pt(6.960, 80.150), pt(6.952, 79.935), pt(6.968, 79.865)],
    # Kalu Ganga: Sri Pada foothills -> Ratnapura -> Kalutara sea mouth
    [pt(6.790, 80.490), pt(6.682, 80.399), pt(6.588, 79.965)],
    # Walawe Ganga & Malwathu Oya
    [pt(6.640, 80.780), pt(6.420, 80.920), pt(6.120, 81.010)],
    [pt(8.220, 80.520), pt(8.350, 80.405), pt(8.620, 80.180), pt(8.860, 79.950)],
]

# Major reservoirs and lakes represented in the shared world coordinate system.
LAKES = [
    {"id": "kandy_lake", "name": "Kandy Lake", "center": pt(7.292, 80.637), "radius": (10.0, 7.0)},
    {"id": "tissa_wewa_lake", "name": "Tissa Wewa", "center": pt(8.332, 80.365), "radius": (38.0, 23.0)},
    {"id": "parakrama_samudra", "name": "Parakrama Samudra", "center": pt(7.940, 81.015), "radius": (65.0, 30.0)},
    {"id": "beira_lake", "name": "Beira Lake", "center": pt(6.923, 79.858), "radius": (23.0, 15.0)},
    {"id": "batticaloa_lagoon", "name": "Batticaloa Lagoon", "center": pt(7.700, 81.680), "radius": (78.0, 13.0)},
]


def signed_distance_polygon_grid(xs, zs, poly_xz):
    gx, gz = np.meshgrid(xs, zs)
    pts_x = gx.ravel()
    pts_z = gz.ravel()
    n = len(poly_xz)
    inside = np.zeros(len(pts_x), dtype=bool)
    j = n - 1
    for i in range(n):
        xi, zi = poly_xz[i]
        xj, zj = poly_xz[j]
        cond = (zi > pts_z) != (zj > pts_z)
        x_int = (xj - xi) * (pts_z - zi) / (zj - zi + 1e-12) + xi
        inside ^= cond & (pts_x < x_int)
        j = i

    min_d2 = np.full(len(pts_x), 1e12, dtype=np.float32)
    for i in range(n):
        ax, az = poly_xz[i]
        bx, bz = poly_xz[(i + 1) % n]
        vx, vz = bx - ax, bz - az
        len2 = vx * vx + vz * vz + 1e-12
        t = np.clip(((pts_x - ax) * vx + (pts_z - az) * vz) / len2, 0.0, 1.0)
        dx = pts_x - (ax + t * vx)
        dz = pts_z - (az + t * vz)
        d2 = dx * dx + dz * dz
        min_d2 = np.minimum(min_d2, d2)

    sd = np.sqrt(min_d2) * np.where(inside, 1.0, -1.0)
    return sd.reshape(len(zs), len(xs)), gx, gz


def dist_to_segments_grid(gx, gz, polylines):
    d2_min = np.full_like(gx, 1e12, dtype=np.float32)
    for poly in polylines:
        for i in range(len(poly) - 1):
            ax, az = poly[i]
            bx, bz = poly[i + 1]
            vx, vz = bx - ax, bz - az
            len2 = vx * vx + vz * vz + 1e-12
            t = np.clip(((gx - ax) * vx + (gz - az) * vz) / len2, 0.0, 1.0)
            dx = gx - (ax + t * vx)
            dz = gz - (az + t * vz)
            d2_min = np.minimum(d2_min, dx * dx + dz * dz)
    return np.sqrt(d2_min)


def fbm_noise(gx, gz, seed=101):
    rng = np.random.default_rng(seed)
    out = np.zeros_like(gx, dtype=np.float32)
    amp = 0.5
    freq = 0.0045
    for _ in range(4):
        px = float(rng.uniform(0, 100))
        pz = float(rng.uniform(0, 100))
        out += amp * np.sin(gx * freq + px) * np.cos(gz * freq * 1.13 + pz)
        amp *= 0.5
        freq *= 2.05
    return out


def generate_all(out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    coast_raw = [latlon_to_xz(lat, lon) for lat, lon in MAIN_COAST_LATLON]
    coast_xz = chaikin_subdivide(coast_raw, iterations=1)

    # 5 m horizontal sampling avoids flattening Colombo and other dense areas
    # where GPS landmarks are only tens of metres apart.
    NX, NZ = 481, 801
    xs = np.linspace(-WORLD_W * 0.5, WORLD_W * 0.5, NX, dtype=np.float32)
    zs = np.linspace(-WORLD_H * 0.5, WORLD_H * 0.5, NZ, dtype=np.float32)
    gx, gz = np.meshgrid(xs, zs)
    coastline_file = os.path.join(out_dir, "srilanka_coastline.png")
    has_external_coastline = os.path.exists(coastline_file)
    if has_external_coastline:
        coast_high = np.asarray(Image.open(coastline_file).convert("L"), dtype=np.uint8) > 0
        dx = WORLD_W / max(1, coast_high.shape[1] - 1)
        dz = WORLD_H / max(1, coast_high.shape[0] - 1)
        sd_high = (distance_transform_edt(coast_high) - distance_transform_edt(~coast_high)) * (dx + dz) * 0.5
        cy = np.linspace(0, coast_high.shape[0] - 1, NZ, dtype=np.float32)
        cx = np.linspace(0, coast_high.shape[1] - 1, NX, dtype=np.float32)
        cgy, cgx = np.meshgrid(cy, cx, indexing="ij")
        sd = map_coordinates(sd_high.astype(np.float32), [cgy, cgx], order=1, mode="nearest")
    else:
        sd, _, _ = signed_distance_polygon_grid(xs, zs, coast_xz)
    noise = fbm_noise(gx, gz, seed=2026)
    sd_org = sd if has_external_coastline else sd + noise * 11.0

    land_mask = np.clip((sd_org + 6.0) / 32.0, 0.0, 1.0)
    sea_depth = np.where(sd_org < 0.0, np.maximum(-18.0, sd_org * 0.25), 0.0)
    base_h = sea_depth + land_mask * (5.2 + 7.2 * np.clip(sd_org / 120.0, 0.0, 1.0) + np.maximum(0.0, noise) * 5.5)

    # Central Highlands (Pidurutalagala, Knuckles, Ella Rock, Horton Plains, Sinharaja, Sigiriya, Athugala)
    peaks = [
        (latlon_to_xz(7.00, 80.77)[0], latlon_to_xz(7.00, 80.77)[1], 255.0, 48.0),  # Pidurutalagala
        (latlon_to_xz(6.80, 80.50)[0], latlon_to_xz(6.80, 80.50)[1], 175.0, 38.0),   # Sri Pada
        (latlon_to_xz(7.45, 80.78)[0], latlon_to_xz(7.45, 80.78)[1], 185.0, 34.0),   # Knuckles
        (latlon_to_xz(6.87, 81.05)[0], latlon_to_xz(6.87, 81.05)[1], 185.0, 32.0),   # Ella Highlands
        (latlon_to_xz(6.42, 80.42)[0], latlon_to_xz(6.42, 80.42)[1], 175.0, 20.0),   # Sinharaja
        (latlon_to_xz(7.48, 80.38)[0], latlon_to_xz(7.48, 80.38)[1], 58.0, 24.0),    # Athugala
        (latlon_to_xz(7.95694, 80.75972)[0], latlon_to_xz(7.95694, 80.75972)[1], 52.0, 26.0),  # Sigiriya
    ]
    for px, pz, rad, ph in peaks:
        d2 = (gx - px) ** 2 + (gz - pz) ** 2
        base_h += ph * np.exp(-d2 / (2.0 * rad * rad)) * land_mask

    # SRTM 1 arc-second elevations replace synthetic relief when the public
    # elevation sample is present. A 0.1 vertical scale retains playable relief
    # in the compressed island world while preserving the real terrain profile.
    srtm_file = os.path.join(out_dir, "srilanka_srtm_heightmap.bin")
    if os.path.exists(srtm_file):
        dem = np.fromfile(srtm_file, dtype="<f4")
        if dem.size == NX * NZ:
            dem = gaussian_filter(np.nan_to_num(dem.reshape(NZ, NX), nan=0.0).clip(0, 2600), sigma=5.0)
            dem_land = np.clip(sd / 18.0, 0.0, 1.0)
            base_h = np.where(dem_land > 0.45, 5.0 + dem * 0.1, base_h)

    interior = np.clip(sd_org / 95.0, 0.0, 1.0)
    base_h += interior * (noise * 1.2)
    # Compress relief into gently rolling, driveable game terrain.
    base_h = np.where(base_h > 0.0, 5.0 + np.maximum(0.0, base_h - 5.0) * 0.52, base_h)

    base_h = gaussian_filter(base_h, sigma=2.0)

    # Landmark pad flattening + guaranteed dry land check
    for lm in LANDMARKS:
        lx, lz = lm["x"], lm["z"]
        pr = lm["pad_r"]
        ix = int(np.clip((lx + WORLD_W * 0.5) / WORLD_W * (NX - 1), 0, NX - 1))
        iz = int(np.clip((lz + WORLD_H * 0.5) / WORLD_H * (NZ - 1), 0, NZ - 1))
        target_h = max(7.0, float(base_h[iz, ix]))
        lm["y"] = round(target_h, 2)
        d = np.sqrt((gx - lx) ** 2 + (gz - lz) ** 2)
        w = np.clip(1.0 - (d - pr * 0.55) / (pr * 1.15), 0.0, 1.0)
        w = w * w * (3.0 - 2.0 * w)
        base_h = base_h * (1.0 - w) + target_h * w

    # Landmark pads must not raise the ocean. Blend beaches into a continuous
    # submerged seabed so rendering and physics share the same shoreline.
    beach_blend = np.clip(sd / 18.0, 0.0, 1.0)
    beach_blend = beach_blend * beach_blend * (3.0 - 2.0 * beach_blend)
    base_h = np.where(sd > 0, 0.25 + (np.maximum(base_h, 0.25) - 0.25) * beach_blend,
                      0.25 + np.maximum(-18.25, sd * 0.3))
    height_f32 = base_h.astype(np.float32)
    with open(os.path.join(out_dir, "srilanka_heightmap.bin"), "wb") as f:
        f.write(struct.pack("<IIff", NX, NZ, WORLD_W, WORLD_H))
        f.write(height_f32.tobytes())

    MX, MZ = 1024, 1536
    mxs = np.linspace(-WORLD_W * 0.5, WORLD_W * 0.5, MX, dtype=np.float32)
    mzs = np.linspace(-WORLD_H * 0.5, WORLD_H * 0.5, MZ, dtype=np.float32)
    msd, mgx, mgz = signed_distance_polygon_grid(mxs, mzs, coast_xz)
    if has_external_coastline:
        msd = sd_high.astype(np.float32)
    mnoise = fbm_noise(mgx, mgz, seed=2026)
    msd_org = msd if has_external_coastline else msd + mnoise * 11.0

    iy = (mzs[:, None] + WORLD_H * 0.5) / WORLD_H * (NZ - 1)
    ix = (mxs[None, :] + WORLD_W * 0.5) / WORLD_W * (NX - 1)
    coords = np.array([np.broadcast_to(iy, (MZ, MX)), np.broadcast_to(ix, (MZ, MX))])
    mh = map_coordinates(height_f32, coords, order=1, mode="nearest")
    mh_smooth = gaussian_filter(mh, sigma=3.5)

    road_mask_file = os.path.join(out_dir, "srilanka_osm_roads_mask.png")
    if os.path.exists(road_mask_file):
        road_mask = np.asarray(Image.open(road_mask_file).convert("L"), dtype=np.uint8) > 0
        mroad_dist = distance_transform_edt(~road_mask, sampling=(WORLD_H / (MZ - 1), WORLD_W / (MX - 1))).astype(np.float32)
    else:
        mroad_dist = dist_to_segments_grid(mgx, mgz, HIGHWAYS)
    mriver_dist = dist_to_segments_grid(mgx, mgz, RIVERS)

    splat = np.zeros((MZ, MX, 4), dtype=np.uint8)
    sand_w = np.clip(1.0 - msd_org / 30.0, 0.0, 1.0) * (msd_org > -10.0)
    dry_zone = np.clip((-mgz - 150.0) / 800.0, 0.0, 0.5) + np.clip((mgx - 200.0) / 900.0, 0.0, 0.35)
    sand_w = np.clip(sand_w + dry_zone * 0.32 * (msd_org > 12.0), 0.0, 1.0)

    gy, gx_grad = np.gradient(mh_smooth, WORLD_H / MZ, WORLD_W / MX)
    slope = np.sqrt(gy * gy + gx_grad * gx_grad)
    rock_w = np.clip((slope - 0.22) * 2.4 + (mh_smooth - 62.0) / 52.0, 0.0, 1.0)

    urban_w = np.zeros((MZ, MX), dtype=np.float32)
    for lm in LANDMARKS:
        ld = np.sqrt((mgx - lm["x"]) ** 2 + (mgz - lm["z"]) ** 2)
        urban_w = np.maximum(urban_w, np.clip(1.0 - (ld - lm["pad_r"] * 0.35) / 22.0, 0.0, 1.0))

    # Visually blend a drivable national corridor into terrain and keep settlements clear.
    road_w = np.clip(1.0 - mroad_dist / 3.5, 0.0, 1.0) * (msd_org > 3.0)
    asphalt_w = np.maximum(road_w, urban_w * 0.65)
    forest_w = np.clip(0.55 + mnoise * 0.6 + (mh_smooth - 14.0) / 35.0, 0.0, 1.0) * (msd_org > 16.0) * (1.0 - sand_w * 0.55)

    splat[..., 0] = np.clip(forest_w * 255.0, 0, 255).astype(np.uint8)
    splat[..., 1] = np.clip(sand_w * 255.0, 0, 255).astype(np.uint8)
    splat[..., 2] = np.clip(np.maximum(rock_w, urban_w * 0.5) * 255.0, 0, 255).astype(np.uint8)
    splat[..., 3] = np.clip(asphalt_w * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(splat, mode="RGBA").save(os.path.join(out_dir, "srilanka_splatmap.png"))

    minimap_rgb = np.zeros((MZ, MX, 3), dtype=np.uint8)
    ocean_depth_norm = np.clip(-msd_org / 260.0, 0.0, 1.0)
    minimap_rgb[..., 0] = (12 + (1.0 - ocean_depth_norm) * 18).astype(np.uint8)
    minimap_rgb[..., 1] = (58 + (1.0 - ocean_depth_norm) * 62).astype(np.uint8)
    minimap_rgb[..., 2] = (105 + (1.0 - ocean_depth_norm) * 55).astype(np.uint8)

    reef = np.clip(1.0 - np.abs(msd_org + 5.0) / 18.0, 0.0, 1.0)
    minimap_rgb[..., 0] = np.clip(minimap_rgb[..., 0] + reef * 50, 0, 255).astype(np.uint8)
    minimap_rgb[..., 1] = np.clip(minimap_rgb[..., 1] + reef * 110, 0, 255).astype(np.uint8)
    minimap_rgb[..., 2] = np.clip(minimap_rgb[..., 2] + reef * 75, 0, 255).astype(np.uint8)

    land = msd_org > 0.0
    fine_tex = fbm_noise(mgx * 4.5, mgz * 4.5, seed=99) * 14.0
    hillshade = np.clip(0.88 + (gx_grad - gy) * 0.45, 0.62, 1.18)
    land_r = np.clip((46 + sand_w * 142 + rock_w * 65 + (mh_smooth / 120.0) * 38 + fine_tex) * hillshade, 0, 255)
    land_g = np.clip((106 + sand_w * 88 - forest_w * 16 + (mh_smooth / 120.0) * 32 + fine_tex) * hillshade, 0, 255)
    land_b = np.clip((50 + sand_w * 62 + rock_w * 55 + fine_tex * 0.6) * hillshade, 0, 255)

    minimap_rgb[land, 0] = land_r[land].astype(np.uint8)
    minimap_rgb[land, 1] = land_g[land].astype(np.uint8)
    minimap_rgb[land, 2] = land_b[land].astype(np.uint8)

    # Rivers + Lagoons & Ancient Tanks (Puttalam Lagoon, Batticaloa Lagoon, Negombo Lagoon, Tissa Wewa, Kandy Lake, Parakrama Samudra)
    river_px = (mriver_dist < 4.5) & land
    minimap_rgb[river_px] = [42, 130, 185]
    water_bodies = [
        (*latlon_to_xz(8.34, 80.36), 20.0),   # Tissa Wewa / Anuradhapura tanks
        (*latlon_to_xz(7.92, 80.98), 24.0),   # Parakrama Samudra
        (*latlon_to_xz(7.29, 80.64), 12.0),   # Kandy Lake
        (*latlon_to_xz(8.08, 79.80), 26.0),   # Puttalam Lagoon
        (*latlon_to_xz(7.16, 79.85), 16.0),   # Negombo Lagoon
        (*latlon_to_xz(7.68, 81.66), 20.0),   # Batticaloa Lagoon
    ]
    for wx, wz, wr in water_bodies:
        wd = np.sqrt((mgx - wx) ** 2 + (mgz - wz) ** 2)
        minimap_rgb[(wd < wr) & land] = [40, 128, 182]

    road_px = road_w > 0.35
    minimap_rgb[road_px] = [225, 206, 136]
    urban_px = (urban_w > 0.48) & land
    minimap_rgb[urban_px] = [156, 162, 170]

    # Prefer the externally sourced, actual ADM1 boundary raster over the old
    # hand-drawn polygons. The raster stores province indices 1..9 and sea as 0.
    boundary_path = os.path.join(out_dir, "srilanka_province_boundary.png")
    if os.path.exists(boundary_path):
        boundary = np.asarray(Image.open(boundary_path).convert("L"), dtype=np.float32)
        by = np.linspace(0, boundary.shape[0] - 1, MZ, dtype=np.float32)
        bx = np.linspace(0, boundary.shape[1] - 1, MX, dtype=np.float32)
        bgy, bgx = np.meshgrid(by, bx, indexing="ij")
        prov_id_map = map_coordinates(boundary, [bgy, bgx], order=0, mode="nearest").astype(np.int16) - 1
        prov_id_map[prov_id_map < 0] = -1
        # ADM1 geometry already follows the local coastline. Do not clip it
        # against a coarser Natural Earth outline that can erase peninsulas.
    else:
        # Fallback keeps offline regeneration possible when boundary source is absent.
        prov_id_map = np.full((MZ, MX), -1, dtype=np.int16)
        flat_x = (mgx + mnoise * 14.0).ravel()
        flat_z = (mgz + fbm_noise(mgx + 111.0, mgz - 77.0, seed=313) * 14.0).ravel()
        for p_idx, p in enumerate(PROVINCES):
            poly = [latlon_to_xz(lat, lon) for lat, lon in p["poly_latlon"]]
            inside = np.zeros(len(flat_x), dtype=bool)
            j = len(poly) - 1
            for i in range(len(poly)):
                xi, zi = poly[i]; xj, zj = poly[j]
                cond = (zi > flat_z) != (zj > flat_z)
                x_int = (xj - xi) * (flat_z - zi) / (zj - zi + 1e-12) + xi
                inside ^= cond & (flat_x < x_int); j = i
            prov_id_map[inside.reshape(MZ, MX) & land] = p_idx

    border = np.zeros((MZ, MX), dtype=bool)
    border[:-1, :] |= (prov_id_map[:-1, :] != prov_id_map[1:, :]) & land[:-1, :] & land[1:, :]
    border[:, :-1] |= (prov_id_map[:, :-1] != prov_id_map[:, 1:]) & land[:, :-1] & land[:, 1:]
    border[1:, :] |= border[:-1, :]

    wm_arr = minimap_rgb.copy()
    mm_arr = minimap_rgb
    for p_idx, p in enumerate(PROVINCES):
        hc = p["color"].lstrip("#")
        rgb = np.array([int(hc[0:2], 16), int(hc[2:4], 16), int(hc[4:6], 16)], dtype=np.float32)
        m = prov_id_map == p_idx
        wm_arr[m] = np.clip(wm_arr[m].astype(np.float32) * 0.42 + rgb * 0.58, 0, 255).astype(np.uint8)

    wm_arr[border] = [255, 240, 175]
    mm_arr[border] = [255, 224, 130]

    Image.fromarray(mm_arr, mode="RGB").save(os.path.join(out_dir, "srilanka_minimap.png"))
    Image.fromarray(wm_arr, mode="RGB").save(os.path.join(out_dir, "srilanka_warmap.png"))

    boundary_path = os.path.join(out_dir, "srilanka_province_boundary.png")
    if os.path.exists(boundary_path):
        boundary_native = np.asarray(Image.open(boundary_path).convert("L"), dtype=np.uint8)
        lookup_w, lookup_h = boundary_native.shape[1], boundary_native.shape[0]
        prov_lookup = boundary_native.astype(np.int16) - 1
        prov_lookup[boundary_native == 0] = -1
    else:
        lookup_w, lookup_h = 120, 200
        px_xs = np.linspace(-WORLD_W * 0.5, WORLD_W * 0.5, lookup_w, dtype=np.float32)
        px_zs = np.linspace(-WORLD_H * 0.5, WORLD_H * 0.5, lookup_h, dtype=np.float32)
        pgx, pgz = np.meshgrid(px_xs, px_zs)
        sy = np.clip(((pgz + WORLD_H * 0.5) / WORLD_H * (MZ - 1)).astype(int), 0, MZ - 1)
        sx = np.clip(((pgx + WORLD_W * 0.5) / WORLD_W * (MX - 1)).astype(int), 0, MX - 1)
        prov_lookup = prov_id_map[sy, sx]
    # Store indices as compact bytes (0 = sea, 1..9 = province); a JSON list
    # would inflate this lookup by an order of magnitude.
    (prov_lookup + 1).astype(np.uint8).tofile(os.path.join(out_dir, "srilanka_province_lookup.bin"))

    rng = np.random.default_rng(777)
    trees = []
    landcover_path = os.path.join(out_dir, "srilanka_landcover.png")
    if os.path.exists(landcover_path):
        landcover_native = np.asarray(Image.open(landcover_path).convert("L"), dtype=np.uint8)
        lc_y = np.linspace(0, landcover_native.shape[0] - 1, MZ, dtype=np.float32)
        lc_x = np.linspace(0, landcover_native.shape[1] - 1, MX, dtype=np.float32)
        lc_gy, lc_gx = np.meshgrid(lc_y, lc_x, indexing="ij")
        landcover_map = map_coordinates(landcover_native, [lc_gy, lc_gx], order=0, mode="nearest")
    else:
        landcover_map = np.zeros((MZ, MX), dtype=np.uint8)
    tree_target = 7000
    eligible = (msd_org >= 14.0) & (mroad_dist >= 20.0) & (urban_w <= 0.15) & (prov_id_map >= 0)
    province_area = np.bincount(prov_id_map[prov_id_map >= 0], minlength=len(PROVINCES)).astype(np.float64)
    exact_quotas = province_area / max(1.0, province_area.sum()) * tree_target
    tree_quotas = np.floor(exact_quotas).astype(np.int32)
    for pid in np.argsort(-(exact_quotas - tree_quotas))[:tree_target - int(tree_quotas.sum())]:
        tree_quotas[pid] += 1
    for pid, quota in enumerate(tree_quotas):
        candidates = np.argwhere(eligible & (prov_id_map == pid))
        if candidates.size == 0:
            continue
        selected = rng.choice(candidates.shape[0], size=int(quota), replace=int(quota) > candidates.shape[0])
        for selected_index in selected:
            mz_i, mx_i = candidates[int(selected_index)]
            tx = float(mxs[mx_i] + rng.uniform(-WORLD_W / (MX - 1) * 0.45, WORLD_W / (MX - 1) * 0.45))
            tz = float(mzs[mz_i] + rng.uniform(-WORLD_H / (MZ - 1) * 0.45, WORLD_H / (MZ - 1) * 0.45))
            landcover_kind = int(landcover_map[mz_i, mx_i])
            hx = int(np.clip((tx + WORLD_W * 0.5) / WORLD_W * (NX - 1), 0, NX - 1))
            hz = int(np.clip((tz + WORLD_H * 0.5) / WORLD_H * (NZ - 1), 0, NZ - 1))
            ty = float(height_f32[hz, hx])
            pname = PROVINCES[pid]["id"]
            if pname == "uthura":
                if landcover_kind == 1 and rng.random() < 0.30:
                    kind = "tropical_tree"
                else:
                    kind = "palmyra" if rng.random() < 0.82 else "coconut"
            elif pname in {"madhyama", "uva", "sabaragamuwa"} and ty > 32.0 and landcover_kind not in {1, 4}:
                tea_probability = 0.58 if pname == "madhyama" else (0.46 if pname == "uva" else 0.34)
                kind = "tea_bush" if landcover_kind == 2 or rng.random() < tea_probability else "tropical_tree"
            elif landcover_kind == 1:
                kind = "tropical_tree" if rng.random() < 0.82 else "coconut"
            elif landcover_kind == 2:
                kind = "tea_bush" if ty > 38.0 else ("coconut" if rng.random() < 0.65 else "tropical_tree")
            elif landcover_kind == 4:
                kind = "coconut" if rng.random() < 0.55 else "tropical_tree"
            elif msd_org[mz_i, mx_i] < 85.0:
                kind = "coconut" if rng.random() < 0.72 else "tropical_tree"
            elif ty > 45.0:
                kind = "tea_bush" if rng.random() < 0.55 else "tropical_tree"
            else:
                kind = "tropical_tree" if rng.random() < 0.75 else "coconut"
            trees.append({
                "x": round(tx, 1),
                "y": round(ty, 2),
                "z": round(tz, 1),
                "k": kind,
                "s": round(float(rng.uniform(0.85, 1.35)), 2),
                "r": round(float(rng.uniform(0, 6.28)), 2),
            })

    vehicles = []
    v_types = ["tuktuk", "tuktuk", "trail_bike", "express_bus"]
    for i, lm in enumerate(LANDMARKS):
        vtype = v_types[i % len(v_types)]
        vx = lm["x"] + (18.0 if i % 2 == 0 else -18.0)
        vz = lm["z"] + 22.0
        hx = int(np.clip((vx + WORLD_W * 0.5) / WORLD_W * (NX - 1), 0, NX - 1))
        hz = int(np.clip((vz + WORLD_H * 0.5) / WORLD_H * (NZ - 1), 0, NZ - 1))
        vehicles.append({
            "id": f"veh_{i}_{vtype}",
            "type": vtype,
            "x": round(vx, 1),
            "y": round(max(1.2, float(height_f32[hz, hx])) + 0.4, 2),
            "z": round(vz, 1),
            "yaw": round(float((i * 1.1) % 6.28), 2),
        })

    meta = {
        "world_w": WORLD_W,
        "world_h": WORLD_H,
        "grid_nx": NX,
        "grid_nz": NZ,
        "provinces": [
            {
                "id": p["id"],
                "name_en": p["name_en"],
                "name_si": p["name_si"],
                "name_ta": p["name_ta"],
                "faction": p["faction"],
                "color": p["color"],
                "capital": p["capital"],
                "seed_x": round(p["seed_xz"][0], 1),
                "seed_z": round(p["seed_xz"][1], 1),
                "underdog_mult": p["underdog_mult"],
            }
            for p in PROVINCES
        ],
        "landmarks": LANDMARKS,
        "trees": trees,
        "vehicles": vehicles,
        # Keep the named national corridors first, then include every imported
        # OSM centerline in the same schema so routes/minimap/runtime share data.
        "roads": (
            [[{"x": round(float(x), 1), "z": round(float(z), 1)} for x, z in route] for route in HIGHWAYS]
            + [[{"x": float(point["x"]), "z": float(point["z"])} for point in route.get("points", [])]
               for route in OSM_ROADS if len(route.get("points", [])) >= 2]
        ),
        "osm_roads_file": "srilanka_osm_roads.json",
        "rivers": [[{"x": round(float(x), 1), "z": round(float(z), 1)} for x, z in route] for route in RIVERS],
        "lakes": [
            {"id": lake["id"], "name": lake["name"],
             "x": round(float(lake["center"][0]), 1), "z": round(float(lake["center"][1]), 1),
             "rx": lake["radius"][0], "rz": lake["radius"][1]}
            for lake in LAKES
        ],
        "prov_lookup_w": lookup_w,
        "prov_lookup_h": lookup_h,
        "prov_lookup_file": "srilanka_province_lookup.bin",
    }
    with open(os.path.join(out_dir, "srilanka_world.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)
    print(f"Updated Sri Lanka map data cleanly in {out_dir} ({len(LANDMARKS)} landmarks, 9 airtight provinces, {len(OSM_ROADS)} OSM roads).")


if __name__ == "__main__":
    generate_all("/www/wwwroot/mulleriya/godot_client/assets/data")
