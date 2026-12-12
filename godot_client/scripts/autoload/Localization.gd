extends Node
## Trilingual localization (English / Sinhala / Tamil) + Noto trilingual fallback theme builder.

signal language_changed(lang: String)

var ui_theme: Theme

const STRINGS := {
	"style_whole": {"en":"Full view", "si":"සම්පූර්ණ රුව", "ta":"முழுத் தோற்றம்"},
	"style_face": {"en":"Face view", "si":"මුහුණ", "ta":"முகம்"},
	"style_hair": {"en": "Hair", "si": "කොණ්ඩය", "ta": "முடி"},
	"style_beard": {"en": "Beard", "si": "රැවුල", "ta": "தாடி"},
	"style_brows": {"en": "Soft brows", "si": "සිහින් ඇහිබැම", "ta": "மெல்லிய புருவம்"},
	"style_nohair": {"en": "Shaved", "si": "තට්ටය", "ta": "மொட்டை"},
	"style_crop": {"en": "Buzz cut", "si": "කොට", "ta": "குறுகிய"},
	"style_fade": {"en": "Short crop", "si": "කෙටි කැපුම", "ta": "குறு முடி"},
	"style_part": {"en": "Side part", "si": "පැත්තට", "ta": "பக்க வகிடு"},
	"style_buns": {"en": "Double buns", "si": "කොණ්ඩ ගෙඩි", "ta": "இரட்டை கொண்டை"},
	"style_long": {"en": "Long hair", "si": "දිගු", "ta": "நீளமான"},
	"style_kit_title": {"en": "Character studio", "si": "චරිත තේරීම", "ta": "தோற்றம்"},
	"style_outfit": {"en": "Starter outfit", "si": "මූලික ඇඳුම", "ta": "அடிப்படை உடை"},

	"starter_male": {"en": "Male · Starter", "si": "පිරිමි · මූලික", "ta": "ஆண் · அடிப்படை"},
	"starter_female": {"en": "Female · Starter", "si": "කාන්තා · මූලික", "ta": "பெண் · அடிப்படை"},
	"classic_presets": {"en": "Classic presets", "si": "පෙර චරිත", "ta": "முந்தைய தோற்றங்கள்"},
	"kit_mask": {"en": "Mask", "si": "වෙස් මුහුණ", "ta": "முகமூடி"},
	"kit_hoodie": {"en": "Hoodie", "si": "හුඩිය", "ta": "ஹூடி"},
	"kit_gloves": {"en": "Gloves", "si": "අත්වැසුම්", "ta": "கையுறைகள்"},
	"kit_cargo": {"en": "Cargo pants", "si": "කාගෝ කලිසම", "ta": "கார்கோ கால்சட்டை"},
	"kit_sneakers": {"en": "Sneakers", "si": "සපත්තු", "ta": "காலணிகள்"},
	"kit_all": {"en": "Wear full kit", "si": "සම්පූර්ණ කට්ටලය අඳින්න", "ta": "முழு உடையையும் அணியவும்"},
	"kit_reset": {"en": "Starter outfit", "si": "මූලික ඇඳුම", "ta": "அடிப்படை உடை"},
	"kit_save": {"en": "Equip & save", "si": "ඇඳුම සුරකින්න", "ta": "அணிந்து சேமி"},
	"kit_hint": {"en": "Rotate the model to inspect your look", "si": "චරිතය කරකවා ඇඳුම බලන්න", "ta": "தோற்றத்தைக் காண மாதிரியைச் சுழற்றவும்"},

	"game_title": {
		"en": "MULLERIYA | LANKA 9",
		"si": "මුල්ලේරියා | ලංකා 9",
		"ta": "முல்லேரியா | இலங்கை 9",
	},
	"subtitle": {
		"en": "9-Province Sri Lanka Tactical Battleground",
		"si": "ලංකාවේ පළාත් 9 විශේෂ 3D සටන් බිම",
		"ta": "இலங்கையின் 9 மாகாண தந்திரோபாய போர்க்களம்",
	},
	"callsign": {
		"en": "Soldier Callsign",
		"si": "සෙබළ නාමය",
		"ta": "வீரர் பெயர்",
	},
	"home_province": {
		"en": "Home Province",
		"si": "මගේ පළාත",
		"ta": "என் மாகாணம்",
	},
	"target_province": {
		"en": "Target Raid Province",
		"si": "පහර දෙන පළාත",
		"ta": "தாக்கும் மாகாணம்",
	},
	"my_location": {
		"en": "My Location Base",
		"si": "මගේ ස්ථානය (My Location)",
		"ta": "என் இடம் (My Location)",
	},
	"set_my_location": {
		"en": "Pin My Location",
		"si": "මගේ ස්ථානය සකසන්න",
		"ta": "என் இடத்தை அமை",
	},
	"role_raid": {
		"en": "AIR RAID (PLANE DROP)",
		"si": "ගුවන් ප්‍රහාරය (Plane Drop)",
		"ta": "வான்வழி தாக்குதல் (Plane)",
	},
	"role_defend": {
		"en": "DEFEND MY LOCATION",
		"si": "මගේ පළාත රකින්න (Spawn Home)",
		"ta": "என் இடத்தை காப்பாற்று",
	},
	"mode_solo": {
		"en": "SOLO (LONE WOLF)",
		"si": "තනිව සටන් (SOLO)",
		"ta": "தனி வீரர் (SOLO)",
	},
	"mode_squad": {
		"en": "SQUAD RAID (TEAM)",
		"si": "කණ්ඩායම් සටන් (SQUAD)",
		"ta": "குழு போர் (SQUAD)",
	},
	"deploy_offline": {
		"en": "DEPLOY SOLO / AI WAR",
		"si": "සටන අරඹන්න (OFFLINE AI)",
		"ta": "போரை தொடங்கு (OFFLINE)",
	},
	"deploy_vps": {
		"en": "JOIN ONLINE VPS WAR",
		"si": "VPS ඔන්ලයින් සටන",
		"ta": "VPS ஆன்லைன் போர்",
	},
	"lan_play": {
		"en": "WI-FI LAN / HOTSPOT (0 MB)",
		"si": "Wi-Fi LAN (ඩේටා නැතිව)",
		"ta": "Wi-Fi LAN (டேட்டா இல்லை)",
	},
	"settings": {
		"en": "SETTINGS",
		"si": "සැකසුම්",
		"ta": "அமைப்புகள்",
	},
	"war_standings": {
		"en": "9-PROVINCE WAR MAP",
		"si": "පළාත් 9 යුධ සිතියම",
		"ta": "9 மாகாண போர் வரைபடம்",
	},
	"jump_plane": {
		"en": "JUMP FROM PLANE!",
		"si": "ප්ලේන් එකෙන් පනින්න!",
		"ta": "விமானத்திலிருந்து குதி!",
	},
	"open_parachute": {
		"en": "DEPLOY PARACHUTE",
		"si": "පැරෂුටය අරින්න",
		"ta": "பாராசூட் திற",
	},
	"capturing": {
		"en": "CAPTURING OUTPOST",
		"si": "මුරපොළ අල්ලමින් පවතී",
		"ta": "சாவடியை பிடிக்கிறது",
	},
	"enter_vehicle": {
		"en": "DRIVE VEHICLE",
		"si": "වාහනයට නගින්න",
		"ta": "வாகனத்தில் ஏறு",
	},
	"exit_vehicle": {
		"en": "EXIT VEHICLE",
		"si": "වාහනයෙන් බහින්න",
		"ta": "வாகனத்தை விட்டு இறங்கு",
	},
	"horn": {
		"en": "HORN!",
		"si": "හෝන්!",
		"ta": "ஹார்ன்!",
	},
	"back_lobby": {
		"en": "RETURN TO LOBBY",
		"si": "ලොබියට යන්න",
		"ta": "லாபிக்கு திரும்பு",
	},
	"terms_title": {
		"en": "MULLERIYA FAIR PLAY & SAFETY",
		"si": "මුල්ලේරියා ක්‍රීඩා නීති",
		"ta": "முல்லேரியா பாதுகாப்பு விதிகள்",
	},
	"terms_body": {
		"en": "Mulleriya is an inclusive All-Island 9-Province tactical esports championship. Harassment, hate speech, or cheating will result in mutes or bans. Player callsigns are stored pseudonymously.",
		"si": "මුල්ලේරියා යනු ශ්‍රී ලංකාවේ පළාත් 9ම එක්වන සුහද ක්‍රීඩා තරඟයකි. වෛරී ප්‍රකාශ හෝ වංචා තහනම් වේ.",
		"ta": "முல்லேரியா இலங்கையின் 9 மாகாண வீரர்களுக்கான நட்பு ரீதியான விளையாட்டாகும். வெறுப்பு பேச்சு மற்றும் ஏமாற்றுதல் தடைசெய்யப்பட்டுள்ளது.",
	},
	"accept": {
		"en": "I AGREE & ENTER",
		"si": "එකඟයි — පිවිසෙන්න",
		"ta": "ஏற்கிறேன் — உள்ளே வா",
	},
}

const QUICK_CHAT := [
	{"en": "Ado rush karamu!", "si": "අඩෝ රශ් කරමු!", "ta": "அடோ ரஷ் பண்ணுவோம்!"},
	{"en": "Enemy plane overhead!", "si": "ප්ලේන් එක උඩින් එනවා!", "ta": "விமானம் மேலே வருது!"},
	{"en": "Defend My Location!", "si": "අපේ My Location එක රකින්න!", "ta": "நம்ம இடத்தை காப்பாத்துங்க!"},
	{"en": "Machan cover me!", "si": "මචං කවර් එකක් දෙන්න!", "ta": "மச்சான் கவர் கொடுங்க!"},
	{"en": "Capture the outpost!", "si": "මුරපොළ අල්ලමු!", "ta": "சாவடியை பிடிப்போம்!"},
	{"en": "Supiri shot machan!", "si": "සුපිරි ෂොට් මචං!", "ta": "சூப்பர் ஷாட் மச்சான்!"},
	{"en": "Hop in the Tuk-Tuk!", "si": "ත්‍රීවිල් එකට නගින්න!", "ta": "ஆட்டோவில் ஏறுங்க!"},
	{"en": "Waren gahanna!", "si": "වරෙන් ගහන්න!", "ta": "வாடா சண்டைக்கு!"},
]


func _ready() -> void:
	_build_theme()


func tr_key(key: String) -> String:
	var lang := GameConfig.language
	if STRINGS.has(key):
		var d: Dictionary = STRINGS[key]
		if d.has(lang):
			return str(d[lang])
		return str(d.get("en", key))
	return key


func set_language(lang: String) -> void:
	GameConfig.language = lang
	GameConfig.save_config()
	language_changed.emit(lang)


func _build_theme() -> void:
	ui_theme = Theme.new()
	var f_en := load("res://assets/fonts/NotoSans-Bold.ttf") as FontFile
	var f_si := load("res://assets/fonts/NotoSansSinhala-Bold.ttf") as FontFile
	var f_ta := load("res://assets/fonts/NotoSansTamil-Bold.ttf") as FontFile
	if f_en:
		var fv := FontVariation.new()
		fv.base_font = f_en
		var fallbacks: Array[Font] = []
		if f_si:
			fallbacks.append(f_si)
		if f_ta:
			fallbacks.append(f_ta)
		fv.fallbacks = fallbacks
		ui_theme.default_font = fv
	ui_theme.default_font_size = 16

	# Tactical Military Dark Slate + Sri Lankan Gold Button & Panel styles
	var btn_norm := StyleBoxFlat.new()
	btn_norm.bg_color = Color(0.11, 0.16, 0.24, 0.92)
	btn_norm.border_color = Color(0.88, 0.68, 0.18, 0.85)
	btn_norm.set_border_width_all(2)
	btn_norm.set_corner_radius_all(8)
	btn_norm.set_content_margin_all(8)

	var btn_hover := btn_norm.duplicate()
	btn_hover.bg_color = Color(0.18, 0.26, 0.36, 0.96)
	btn_hover.border_color = Color(1.0, 0.82, 0.28, 1.0)

	var btn_press := btn_norm.duplicate()
	btn_press.bg_color = Color(0.85, 0.58, 0.12, 0.95)

	ui_theme.set_stylebox("normal", "Button", btn_norm)
	ui_theme.set_stylebox("hover", "Button", btn_hover)
	ui_theme.set_stylebox("pressed", "Button", btn_press)
	ui_theme.set_color("font_color", "Button", Color(0.96, 0.97, 0.98))
	ui_theme.set_color("font_color", "Label", Color(0.95, 0.96, 0.98))

	var panel_sb := StyleBoxFlat.new()
	panel_sb.bg_color = Color(0.06, 0.09, 0.14, 0.90)
	panel_sb.border_color = Color(0.85, 0.65, 0.18, 0.55)
	panel_sb.set_border_width_all(2)
	panel_sb.set_corner_radius_all(10)
	panel_sb.set_content_margin_all(10)
	ui_theme.set_stylebox("panel", "PanelContainer", panel_sb)
