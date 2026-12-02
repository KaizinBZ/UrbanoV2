#!/usr/bin/env python3
"""Apply approved SunRise 2.0.18 HUD corrections from the user's reference."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project")
app = root / "app"
ANDROID = "http://schemas.android.com/apk/res/android"
APP = "http://schemas.android.com/apk/res-auto"
ET.register_namespace("android", ANDROID)
ET.register_namespace("app", APP)

def a(ns, name):
    return f"{{{ns}}}{name}"

def read(path):
    if not path.is_file():
        raise SystemExit(f"Required file missing: {path}")
    return path.read_text(encoding="utf-8-sig")

def remove_node(layout, node):
    if node is None:
        return
    parent = next((p for p in layout.iter() if node in list(p)), None)
    if parent is not None:
        parent.remove(node)

def set_anchor(node, name, value):
    node.set(a(APP, name), value)

# The reference has the three circular indicators stacked immediately beside
# the left edge of the radar, wanted stars beneath the radar, and a square tile
# in the top-right corner. Apply identically to both layout orientations.
for rel in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    path = app / rel
    tree = ET.parse(path)
    layout = tree.getroot()
    ids = {n.get(a(ANDROID, "id")): n for n in layout.iter()
           if n.get(a(ANDROID, "id"))}
    radar = ids.get("@+id/radar_layout")
    zone = ids.get("@+id/radar_zone")
    status = ids.get("@+id/sunrise_hud_status")
    stars = ids.get("@+id/sunrise_wanted_stars")
    panel = ids.get("@+id/brp_hud_main")
    money = ids.get("@+id/constraintLayout6")
    fist = ids.get("@+id/hud_fist_icon")
    ammo = ids.get("@+id/hud_ammo_layout")
    button = ids.get("@+id/sunrise_hud_square")
    if any(x is None for x in (radar, zone, status, stars, panel, money, fist, ammo)):
        raise SystemExit(f"Required HUD anchors missing in {rel}")

    # Keep the map at the agreed location. Three status rings stack on its left,
    # matching the reference instead of floating over the map or chat.
    radar.set(a(ANDROID, "layout_marginStart"), "42dp")
    zone.set(a(ANDROID, "layout_marginStart"), "42dp")
    status.set(a(ANDROID, "layout_width"), "38dp")
    status.set(a(ANDROID, "layout_height"), "90dp")
    status.attrib.pop(a(ANDROID, "translationX"), None)
    status.attrib.pop(a(ANDROID, "translationY"), None)
    status.set(a(ANDROID, "contentDescription"),
               "Comida, vida e colete ao lado do minimapa; comida sem valor numérico fornecido pelo cliente")
    set_anchor(status, "layout_constraintStart_toStartOf", "parent")
    set_anchor(status, "layout_constraintTop_toTopOf", "@id/radar_layout")
    status.set(a(ANDROID, "layout_marginStart"), "0dp")
    status.set(a(ANDROID, "layout_marginTop"), "0dp")

    # Wanted level stars occupy the spot where MENU used to sit, directly under
    # the map. They remain the existing live stars, not decorative duplicates.
    stars.set(a(ANDROID, "layout_width"), "wrap_content")
    stars.set(a(ANDROID, "layout_height"), "18dp")
    stars.attrib.pop(a(APP, "layout_constraintStart_toEndOf"), None)
    stars.attrib.pop(a(APP, "layout_constraintTop_toTopOf"), None)
    set_anchor(stars, "layout_constraintStart_toStartOf", "@id/radar_layout")
    set_anchor(stars, "layout_constraintTop_toBottomOf", "@id/radar_layout")
    stars.set(a(ANDROID, "layout_marginStart"), "4dp")
    stars.set(a(ANDROID, "layout_marginTop"), "4dp")
    stars.attrib.pop(a(APP, "layout_constraintEnd_toEndOf"), None)
    stars.attrib.pop(a(APP, "layout_constraintBottom_toBottomOf"), None)
    for star_id in ("@+id/hud_star_1", "@+id/hud_star_2", "@+id/hud_star_3", "@+id/hud_star_4", "@+id/hud_star_5"):
        star = ids.get(star_id)
        if star is not None:
            star.set(a(ANDROID, "layout_width"), "11dp")
            star.set(a(ANDROID, "layout_height"), "11dp")
            star.set(a(ANDROID, "layout_marginEnd"), "2dp")

    # MENU and its empty strip are removed entirely. The four-square tile at the
    # top-right is a visual affordance only; no new/unrequested action is bound.
    remove_node(layout, ids.get("@+id/btn_menu"))
    remove_node(layout, ids.get("@+id/action_buttons_container"))
    if button is None:
        button = ET.Element("ImageButton")
        button.set(a(ANDROID, "id"), "@+id/sunrise_hud_square")
        layout.append(button)
    button.set(a(ANDROID, "layout_width"), "32dp")
    button.set(a(ANDROID, "layout_height"), "32dp")
    button.set(a(ANDROID, "background"), "@drawable/sunrise_hud_square_bg")
    button.set(a(ANDROID, "src"), "@drawable/sunrise_hud_grid")
    button.set(a(ANDROID, "scaleType"), "centerInside")
    button.set(a(ANDROID, "padding"), "8dp")
    button.set(a(ANDROID, "clickable"), "false")
    button.set(a(ANDROID, "focusable"), "false")
    button.set(a(ANDROID, "contentDescription"), "Atalho quadrado do HUD — sem função configurada")
    button.set(a(ANDROID, "importantForAccessibility"), "yes")
    set_anchor(button, "layout_constraintEnd_toEndOf", "parent")
    set_anchor(button, "layout_constraintTop_toTopOf", "parent")
    button.set(a(ANDROID, "layout_marginEnd"), "12dp")
    button.set(a(ANDROID, "layout_marginTop"), "10dp")

    # The old panel becomes fully transparent: retain just the fist and real
    # money. Put a polished compact money badge above the slightly larger fist.
    panel.set(a(ANDROID, "background"), "@android:color/transparent")
    panel.set(a(ANDROID, "layout_width"), "90dp")
    panel.set(a(ANDROID, "layout_height"), "48dp")
    money.set(a(ANDROID, "layout_width"), "88dp")
    money.set(a(ANDROID, "layout_height"), "18dp")
    money.set(a(ANDROID, "background"), "@drawable/sunrise_money_bg")
    money.set(a(ANDROID, "paddingStart"), "6dp")
    money.set(a(ANDROID, "paddingEnd"), "6dp")
    money.set(a(ANDROID, "layout_marginTop"), "0dp")
    money.set(a(ANDROID, "layout_marginEnd"), "0dp")
    money.attrib.pop(a(APP, "layout_constraintTop_toBottomOf"), None)
    set_anchor(money, "layout_constraintTop_toTopOf", "parent")
    set_anchor(money, "layout_constraintStart_toStartOf", "parent")
    set_anchor(money, "layout_constraintEnd_toEndOf", "parent")
    # Wallet glyph + currency + balance remain updated by Hud.setMoneyImmediate.
    wallet = next((n for n in money.iter() if n.get(a(ANDROID, "src")) == "@drawable/ic_wallet"), None)
    amount = ids.get("@+id/hud_balance_text")
    if wallet is None or amount is None:
        raise SystemExit(f"Live money row children missing in {rel}")
    wallet.set(a(ANDROID, "layout_width"), "9dp")
    wallet.set(a(ANDROID, "layout_height"), "9dp")
    amount.set(a(ANDROID, "textColor"), "#FFFFFFFF")
    amount.set(a(ANDROID, "textSize"), "7sp")
    fist.set(a(ANDROID, "layout_width"), "28dp")
    fist.set(a(ANDROID, "layout_height"), "28dp")
    fist.set(a(ANDROID, "layout_marginEnd"), "20dp")
    fist.set(a(ANDROID, "layout_marginBottom"), "0dp")
    set_anchor(fist, "layout_constraintEnd_toEndOf", "parent")
    set_anchor(fist, "layout_constraintBottom_toBottomOf", "parent")
    fist.attrib.pop(a(APP, "layout_constraintTop_toTopOf"), None)
    ammo.set(a(ANDROID, "visibility"), "gone")

    tree.write(path, encoding="utf-8", xml_declaration=True)

# Stack indicators down the left edge, just outside the map. Health and armor
# use the native values already wired into this view; food remains honest '?' .
status_java = app / "src/main/java/com/brilliant/game/ui/hud/SunriseHudStatusView.java"
java = read(status_java)
start = java.index("    @Override protected void onDraw(Canvas canvas) {")
end = java.index("    private void drawBadge", start)
java = java[:start] + '''    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float cx = getWidth() * 0.5f;
        float first = 15.0f * density;
        float step = 30.0f * density;
        // Food, life, armor: one compact column immediately left of the radar.
        for (int i = 0; i < 3; i++) drawBadge(canvas, i, cx, first + step * i);
    }
''' + java[end:]
status_java.write_text(java, encoding="utf-8")

# Move the chat farther toward the middle; preserve native chat and make its
# small arrow sit over a corner of that chat rather than touch the minimap.
settings = app / "src/main/cpp/multiplayer/gui/uisettings.cpp"
s = read(settings)
s, n1 = re.subn(r'ImVec2 UISettings::m_chatPos = ImVec2\((?:140|175)\.0f,\s*14\.0f\);',
                'ImVec2 UISettings::m_chatPos = ImVec2(175.0f, 14.0f);', s, count=1)
s, n2 = re.subn(r'ImVec2 UISettings::m_chatTabletPos = ImVec2\((?:160|195)\.0f,\s*18\.0f\);',
                'ImVec2 UISettings::m_chatTabletPos = ImVec2(195.0f, 18.0f);', s, count=1)
if n1 != 1 or n2 != 1:
    raise SystemExit("Could not safely move native chat farther toward the middle")
settings.write_text(s, encoding="utf-8")

# Re-anchor the tiny arrow at the reference's chat-side corner.
for rel in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    path = app / rel
    tree = ET.parse(path)
    ids = {n.get(a(ANDROID, "id")): n for n in tree.getroot().iter() if n.get(a(ANDROID, "id"))}
    toggle = ids.get("@+id/sunrise_chat_toggle")
    if toggle is None:
        raise SystemExit(f"Chat toggle missing in {rel}")
    toggle.set(a(ANDROID, "layout_width"), "28dp")
    toggle.set(a(ANDROID, "layout_height"), "28dp")
    guide = ids.get("@+id/sunrise_chat_toggle_guide")
    if guide is None:
        raise SystemExit(f"Chat alignment guide missing in {rel}")
    guide.set(a(APP, "layout_constraintGuide_percent"), "0.36")
    toggle.set(a(ANDROID, "layout_marginTop"), "4dp")
    tree.write(path, encoding="utf-8", xml_declaration=True)

# A restrained square grid icon, and a high-contrast rounded money plate.
drawable = app / "src/main/res/drawable"
drawable.mkdir(parents=True, exist_ok=True)
(drawable / "sunrise_hud_grid.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24">
    <path android:fillColor="#FFFFFFFF" android:pathData="M4,4h6v6H4zM14,4h6v6h-6zM4,14h6v6H4zM14,14h6v6h-6z" />
</vector>
''', encoding="utf-8")
(drawable / "sunrise_hud_square_bg.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <corners android:radius="6dp" />
    <solid android:color="#B8181B21" />
    <stroke android:width="1dp" android:color="#99FFFFFF" />
</shape>
''', encoding="utf-8")
(drawable / "sunrise_money_bg.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <corners android:radius="8dp" />
    <solid android:color="#D91A1D23" />
    <stroke android:width="1dp" android:color="#55FFFFFF" />
</shape>
''', encoding="utf-8")

# Increment only version metadata; retain applicationId, key and external cache.
gradle = app / "build.gradle"
g = read(gradle)
g, c = re.subn(r'(?m)^(\s*versionCode\s+)\d+\s*$', r'\g<1>2018', g, count=1)
g, v = re.subn(r'(?m)^(\s*versionName\s+)"[^"]+"\s*$', r'\g<1>"2.0.18"', g, count=1)
if c != 1 or v != 1:
    raise SystemExit("Could not safely set SunRise 2.0.18 version")
gradle.write_text(g, encoding="utf-8")

# Validation: no MENU/virtual-key views, stars beneath map, square tile present,
# transparent legacy panel, real money row, and chat remains separate from radar.
for rel in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    tree = ET.parse(app / rel)
    ids = {n.get(a(ANDROID, "id")): n for n in tree.getroot().iter() if n.get(a(ANDROID, "id"))}
    for wanted in ("@+id/radar_layout", "@+id/sunrise_hud_status", "@+id/sunrise_wanted_stars",
                   "@+id/sunrise_chat_toggle", "@+id/sunrise_hud_square", "@+id/hud_balance_text", "@+id/hud_fist_icon"):
        if wanted not in ids: raise SystemExit(f"Validation failed: {wanted} missing in {rel}")
    for removed in ("@+id/btn_menu", "@+id/action_buttons_container", "@+id/btn_toggle", "@+id/btn_alt", "@+id/btn_tab", "@+id/btn_f", "@+id/btn_h"):
        if removed in ids: raise SystemExit(f"Old menu/virtual control remains: {removed}")
    if ids["@+id/sunrise_wanted_stars"].get(a(APP, "layout_constraintTop_toBottomOf")) != "@id/radar_layout":
        raise SystemExit("Stars are not at the former MENU position below the map")
    if ids["@+id/sunrise_hud_square"].get(a(ANDROID, "clickable")) != "false":
        raise SystemExit("Square tile must not have an invented action")
    if ids["@+id/brp_hud_main"].get(a(ANDROID, "background")) != "@android:color/transparent":
        raise SystemExit("Legacy HUD background was not removed")
    if ids["@+id/hud_fist_icon"].get(a(ANDROID, "layout_width")) != "28dp":
        raise SystemExit("Fist control was not enlarged")
    if ids["@+id/constraintLayout6"].get(a(ANDROID, "background")) != "@drawable/sunrise_money_bg":
        raise SystemExit("Money design background missing")
    if ids["@+id/sunrise_chat_toggle"].get(a(APP, "layout_constraintStart_toStartOf")) != "@id/sunrise_chat_toggle_guide":
        raise SystemExit("Chat arrow alignment failed")
if "ImVec2(175.0f, 14.0f)" not in s or "ImVec2(195.0f, 18.0f)" not in s:
    raise SystemExit("Native chat move validation failed")
if "hudBalanceText.setText(formatter.format(money))" not in read(app / "src/main/java/com/brilliant/game/ui/hud/Hud.java"):
    raise SystemExit("Money display is no longer connected to real game money")
print("SunRise 2.0.18 HUD applied: food/health/armor stack beside radar; stars at former MENU position; MENU and old key controls removed; reference-style square corner tile; chat moved inward with small arrow; old panel cleared; money redesigned above enlarged fist; package/signing/cache preserved.")
