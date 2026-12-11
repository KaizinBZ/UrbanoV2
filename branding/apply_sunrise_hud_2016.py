#!/usr/bin/env python3
"""Install the approved SunRise 2.0.16 map-side HUD and safe render polling optimizations."""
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


def write(path, text):
    path.write_text(text, encoding="utf-8")


# Prepare a compact status column to the left of the minimap, move wanted stars
# to the right of the map, and put the circular native-chat switch immediately
# beneath them. Remove the duplicate old hunger row and the four 2.0.15 shortcuts.
for relative in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    path = app / relative
    tree = ET.parse(path)
    layout = tree.getroot()
    ids = {node.get(a(ANDROID, "id")): node for node in layout.iter()
           if node.get(a(ANDROID, "id"))}

    radar = ids.get("@+id/radar_layout")
    radar_zone = ids.get("@+id/radar_zone")
    main_panel = ids.get("@+id/brp_hud_main")
    stars = ids.get("@+id/brp_hud_logo3")
    action_row = ids.get("@+id/action_buttons_container")
    if any(node is None for node in (radar, radar_zone, main_panel, stars, action_row)):
        raise SystemExit(f"Expected minimap/HUD anchors missing in {relative}")

    # Reserve a slim gutter for the three indicators; keep the minimap itself
    # and its native radar positioning linked to the same layout coordinates.
    radar.set(a(ANDROID, "layout_marginStart"), "42dp")
    radar_zone.set(a(ANDROID, "layout_marginStart"), "42dp")
    action_row.set(a(APP, "layout_constraintStart_toStartOf"), "@id/radar_layout")
    action_row.set(a(ANDROID, "layout_marginStart"), "0dp")

    # Remove old health/armor/hunger horizontal rows from the right-side panel;
    # the new left-side widget receives health and armor from the existing JNI.
    for old_id in ("@+id/constraintLayout3", "@+id/constraintLayout4", "@+id/constraintLayout5"):
        node = ids.get(old_id)
        if node is not None:
            parent = next((p for p in layout.iter() if node in list(p)), None)
            if parent is not None:
                parent.remove(node)

    # Keep the balance row and weapon display in the existing panel after those
    # three status rows are removed.
    balance = ids.get("@+id/constraintLayout6")
    if balance is not None:
        balance.set(a(APP, "layout_constraintTop_toTopOf"), "parent")
        balance.attrib.pop(a(APP, "layout_constraintTop_toBottomOf"), None)
        balance.set(a(ANDROID, "layout_marginTop"), "3dp")
    fist = ids.get("@+id/hud_fist_icon")
    if fist is not None:
        fist.set(a(APP, "layout_constraintEnd_toEndOf"), "parent")
        fist.attrib.pop(a(APP, "layout_constraintEnd_toStartOf"), None)
        fist.set(a(APP, "layout_constraintHorizontal_bias"), "0.32")

    # The wanted-star row is reused, not redrawn, so the existing wanted-level
    # code continues to control exactly the same five ImageViews.
    star_parent = next((p for p in layout.iter() if stars in list(p)), None)
    if star_parent is not None:
        star_parent.remove(stars)
    stars.set(a(ANDROID, "id"), "@+id/sunrise_wanted_stars")
    stars.set(a(ANDROID, "layout_width"), "wrap_content")
    stars.set(a(ANDROID, "layout_height"), "14dp")
    stars.set(a(APP, "layout_constraintStart_toEndOf"), "@id/radar_layout")
    stars.set(a(APP, "layout_constraintTop_toTopOf"), "@id/radar_layout")
    stars.set(a(ANDROID, "layout_marginStart"), "3dp")
    stars.set(a(ANDROID, "layout_marginTop"), "3dp")
    stars.attrib.pop(a(APP, "layout_constraintEnd_toEndOf"), None)
    stars.attrib.pop(a(APP, "layout_constraintBottom_toBottomOf"), None)
    layout.append(stars)

    # Remove legacy 2.0.15 utility buttons, unbound hunger ring and old chat view.
    for obsolete_id in ("@+id/sunrise_utility_buttons", "@+id/sunrise_hunger_indicator",
                        "@+id/sunrise_chat_toggle"):
        node = ids.get(obsolete_id)
        if node is not None:
            parent = next((p for p in layout.iter() if node in list(p)), None)
            if parent is not None:
                parent.remove(node)

    # One efficient custom-drawn status view shows real health/armor and marks
    # hunger as unknown until the server/client supplies an authoritative value.
    status = ET.Element("com.brilliant.game.ui.hud.SunriseHudStatusView")
    status.set(a(ANDROID, "id"), "@+id/sunrise_hud_status")
    status.set(a(ANDROID, "layout_width"), "38dp")
    status.set(a(ANDROID, "layout_height"), "90dp")
    status.set(a(ANDROID, "contentDescription"),
               "Vida e colete em tempo real; fome sem valor disponível no cliente")
    status.set(a(APP, "layout_constraintStart_toStartOf"), "parent")
    status.set(a(APP, "layout_constraintTop_toTopOf"), "@id/radar_layout")
    status.set(a(ANDROID, "layout_marginStart"), "2dp")
    status.set(a(ANDROID, "layout_marginTop"), "0dp")
    layout.append(status)

    # 36dp touch target with a 32px circular speech-bubble icon, under the stars.
    web = ET.Element("WebView")
    web.set(a(ANDROID, "id"), "@+id/sunrise_chat_toggle")
    web.set(a(ANDROID, "layout_width"), "36dp")
    web.set(a(ANDROID, "layout_height"), "36dp")
    web.set(a(ANDROID, "background"), "@android:color/transparent")
    web.set(a(ANDROID, "contentDescription"), "Abrir ou recolher o chat")
    web.set(a(ANDROID, "overScrollMode"), "never")
    web.set(a(APP, "layout_constraintStart_toStartOf"), "@id/sunrise_wanted_stars")
    web.set(a(APP, "layout_constraintTop_toBottomOf"), "@id/sunrise_wanted_stars")
    web.set(a(ANDROID, "layout_marginTop"), "4dp")
    layout.append(web)

    # Remove the unused legacy trio in the hidden upper-right status panel.
    hidden_info = ids.get("@+id/hud_info_layout")
    if hidden_info is not None:
        for old_id in ("@+id/health_layout", "@+id/armour_layout", "@+id/eat_layout"):
            node = ids.get(old_id)
            if node is not None and node in list(hidden_info):
                hidden_info.remove(node)

    tree.write(path, encoding="utf-8", xml_declaration=True)

# Drop the old, software-layer hunger widget so the new combined HUD is the only
# hunger display and remains eligible for Android hardware-accelerated drawing.
old_hunger = app / "src/main/java/com/brilliant/game/ui/hud/HungerIndicatorView.java"
old_hunger.unlink(missing_ok=True)

status_java = app / "src/main/java/com/brilliant/game/ui/hud/SunriseHudStatusView.java"
write(status_java, '''package com.brilliant.game.ui.hud;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.util.AttributeSet;
import android.view.View;

import com.brilliant.game.R;

/** Compact map-side indicators: live health/armor and an honest unknown hunger state. */
public final class SunriseHudStatusView extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF arc = new RectF();
    private final Drawable[] icons = new Drawable[3];
    private final int[] values = {100, 0, -1};
    private final int[] colors = {0xFFFF5E5E, 0xFF66B7FF, 0xFFFFB85C};
    private final float density;

    public SunriseHudStatusView(Context context) { this(context, null); }
    public SunriseHudStatusView(Context context, AttributeSet attrs) { this(context, attrs, 0); }
    public SunriseHudStatusView(Context context, AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        density = getResources().getDisplayMetrics().density;
        icons[0] = context.getDrawable(R.drawable.ic_heart);
        icons[1] = context.getDrawable(R.drawable.ic_armor);
        icons[2] = context.getDrawable(R.drawable.ic_eat);
        paint.setTypeface(Typeface.create("sans-serif-condensed", Typeface.BOLD));
        setFocusable(false);
        updateDescription();
    }

    public void setHealthAndArmor(int health, int armor) {
        int nextHealth = clamp(health);
        int nextArmor = clamp(armor);
        if (values[0] == nextHealth && values[1] == nextArmor) return;
        values[0] = nextHealth;
        values[1] = nextArmor;
        updateDescription();
        invalidate();
    }

    private int clamp(int value) { return Math.max(0, Math.min(100, value)); }

    private void updateDescription() {
        setContentDescription("Vida " + values[0] + " por cento, colete " + values[1]
                + " por cento, fome sem valor disponível no cliente");
    }

    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float cx = getWidth() * 0.5f;
        float radius = 13.2f * density;
        float firstCenter = 15.0f * density;
        float step = 30.0f * density;
        for (int i = 0; i < 3; i++) {
            float cy = firstCenter + step * i;
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(0xD9161920);
            canvas.drawCircle(cx, cy, radius, paint);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(1.5f * density);
            paint.setColor(0xAAFFFFFF);
            canvas.drawCircle(cx, cy, radius - 0.7f * density, paint);
            paint.setStrokeWidth(2.2f * density);
            paint.setColor(colors[i]);
            arc.set(cx - radius + density, cy - radius + density,
                    cx + radius - density, cy + radius - density);
            int percent = values[i];
            if (percent >= 0) canvas.drawArc(arc, -90f, 3.6f * percent, false, paint);

            Drawable icon = icons[i];
            if (icon != null) {
                int size = Math.round(10f * density);
                int left = Math.round(cx - size * 0.5f);
                int top = Math.round(cy - 7.0f * density);
                icon.setBounds(left, top, left + size, top + size);
                icon.draw(canvas);
            }
            paint.setStyle(Paint.Style.FILL);
            paint.setTextAlign(Paint.Align.CENTER);
            paint.setTextSize(8.2f * density);
            paint.setColor(0xFFFFFFFF);
            String value = percent < 0 ? "?" : Integer.toString(percent);
            canvas.drawText(value, cx, cy + 10.8f * density, paint);
        }
    }
}
''')

# Wire just the real health and armor values already received from native code;
# do not display a synthetic hunger value. Remove views/updates for dead legacy rows.
hud_java = app / "src/main/java/com/brilliant/game/ui/hud/Hud.java"
hj = read(hud_java)
for line in (
    "    private ConstraintLayout healthLayout;\n",
    "    private TextView healthText;\n",
    "    private ConstraintLayout armourLayout;\n",
    "    private TextView armourText;\n",
    "    private ConstraintLayout eatLayout;\n",
    "    private TextView eatText;\n",
    "    private ProgressBar hudHealthPb;\n",
    "    private TextView hudHealthText;\n",
    "    private ProgressBar hudArmourPb;\n",
    "    private TextView hudArmourText;\n",
    "    private ProgressBar hudEatPb;\n",
    "    private TextView hudEatText;\n",
    "    private ImageButton sunrisePhone;\n",
    "    private ImageButton sunriseShop;\n",
    "    private ImageButton sunriseBackpack;\n",
    "    private ImageButton sunriseCamera;\n",
    "    private HungerIndicatorView sunriseHungerIndicator;\n",
    "    private native void nativeToggleFirstPersonCamera();\n",
):
    hj = hj.replace(line, "")
if "    private SunriseHudStatusView sunriseHudStatus;" not in hj:
    anchor = "    private ImageView hudSeatButton;\n"
    if anchor not in hj: raise SystemExit("Hud.java status field anchor missing")
    hj = hj.replace(anchor, anchor + "    private SunriseHudStatusView sunriseHudStatus;\n", 1)
for line in (
    "        healthLayout = viewGroup.findViewById(R.id.health_layout);\n",
    "        healthText = viewGroup.findViewById(R.id.health_text);\n",
    "        armourLayout = viewGroup.findViewById(R.id.armour_layout);\n",
    "        armourText = viewGroup.findViewById(R.id.armour_text);\n",
    "        eatLayout = viewGroup.findViewById(R.id.eat_layout);\n",
    "        eatText = viewGroup.findViewById(R.id.eat_text);\n",
    "        hudHealthPb = viewGroup.findViewById(R.id.hud_health_pb);\n",
    "        hudHealthText = viewGroup.findViewById(R.id.hud_health_text);\n",
    "        hudArmourPb = viewGroup.findViewById(R.id.hud_armour_pb);\n",
    "        hudArmourText = viewGroup.findViewById(R.id.hud_armour_text);\n",
    "        hudEatPb = viewGroup.findViewById(R.id.hud_eat_pb);\n",
    "        hudEatText = viewGroup.findViewById(R.id.hud_eat_text);\n",
    "        sunrisePhone = viewGroup.findViewById(R.id.sunrise_btn_phone);\n",
    "        sunriseShop = viewGroup.findViewById(R.id.sunrise_btn_shop);\n",
    "        sunriseBackpack = viewGroup.findViewById(R.id.sunrise_btn_backpack);\n",
    "        sunriseCamera = viewGroup.findViewById(R.id.sunrise_btn_camera);\n",
    "        sunriseHungerIndicator = viewGroup.findViewById(R.id.sunrise_hunger_indicator);\n",
):
    hj = hj.replace(line, "")
anchor = "        hudSeatButton = viewGroup.findViewById(R.id.hud_seat_button);\n"
if "sunriseHudStatus = viewGroup.findViewById(R.id.sunrise_hud_status);" not in hj:
    if anchor not in hj: raise SystemExit("Hud.java status init anchor missing")
    hj = hj.replace(anchor, anchor + "        sunriseHudStatus = viewGroup.findViewById(R.id.sunrise_hud_status);\n", 1)
for line in (
    "        setupButtonWithAnimation(sunrisePhone, BUTTON_MENU);\n",
    "        setupButtonWithAnimation(sunriseShop, BUTTON_SHOP);\n",
    "        setupButtonWithAnimation(sunriseBackpack, BUTTON_INV);\n",
    "        if (sunriseCamera != null) sunriseCamera.setOnClickListener(v -> { animateButtonPress(sunriseCamera); nativeToggleFirstPersonCamera(); });\n",
):
    hj = hj.replace(line, "")
# The prior optional tint lookup was for a native btn_n that does not exist in this layout.
start = hj.find('        int emojiButtonId = activity.getResources().getIdentifier("btn_n", "id", activity.getPackageName());')
if start >= 0:
    end = hj.find("        setupButtonWithAnimation(hudButtonStar, BUTTON_STAR);", start)
    if end < 0: raise SystemExit("Could not find end of optional emoji tint block")
    hj = hj[:start] + hj[end:]
start = hj.find("            if (lastHealth != health) {")
if start >= 0:
    end = hj.find("        });\n    }", start)
    if end < 0: raise SystemExit("Could not find old health/armor UI update block")
    replacement = "            if (sunriseHudStatus != null) sunriseHudStatus.setHealthAndArmor(health, armour);\n"
    hj = hj[:start] + replacement + hj[end:]
if "sunriseHudStatus.setHealthAndArmor(health, armour)" not in hj:
    raise SystemExit("New HUD status view is not wired to live health/armor")
write(hud_java, hj)

# Remove the unused first-person button JNI introduced only for the 2.0.15 shortcut.
hud_cpp = app / "src/main/cpp/multiplayer/java/Hud.cpp"
cpp = read(hud_cpp)
cpp = cpp.replace('#include "game/CFirstPersonCamera.hpp"\n', "")
cpp = re.sub(r'\n\nextern "C"\nJNIEXPORT void JNICALL\nJava_com_brilliant_game_ui_hud_Hud_nativeToggleFirstPersonCamera\(JNIEnv \*env, jobject thiz\) \{\n    CFirstPersonCamera::Toggle\(\);\n\}\n?', "\n", cpp)
write(hud_cpp, cpp)

# Cut redundant polling and Java/UI work: weapon/ammo HUD is refreshed at 10 Hz
# and JNI callback only when the weapon/ammo values actually change.
cpp = read(hud_cpp)
if "static std::mutex ammoCacheMutex;" not in cpp:
    cpp = cpp.replace("#include <chrono>\n", "#include <chrono>\n#include <mutex>\n", 1)
    anchor = "static bool ammoThreadRunning = false;\n"
    if anchor not in cpp: raise SystemExit("Ammo thread cache anchor missing")
    cpp = cpp.replace(anchor, anchor +
        "static std::mutex ammoCacheMutex;\n"
        "static int lastAmmoWeapon = -1;\n"
        "static int lastAmmoTotal = -1;\n"
        "static int lastAmmoClip = -1;\n", 1)
cpp = cpp.replace("std::this_thread::sleep_for(std::chrono::milliseconds(30));",
                  "std::this_thread::sleep_for(std::chrono::milliseconds(100));", 1)
anchor = "if (!ammoThreadRunning) {\nammoThreadRunning = true;"
if anchor not in cpp: raise SystemExit("HudInit ammo thread start anchor missing")
cpp = cpp.replace(anchor,
    "{\nstd::lock_guard<std::mutex> lock(ammoCacheMutex);\nlastAmmoWeapon = -1;\nlastAmmoTotal = -1;\nlastAmmoClip = -1;\n}\n\n" + anchor, 1)
anchor = "    JNIEnv* env = g_pJavaWrapper->GetEnv();\n    if(!env || !jUpdateAmmo) return;\n\n    env->CallVoidMethod(thiz, jUpdateAmmo, (int)pWeapon->dwType, (int)pWeapon->dwAmmo, (int)pWeapon->dwAmmoInClip);"
replacement = """    JNIEnv* env = g_pJavaWrapper->GetEnv();
    if (!env || !jUpdateAmmo) return;

    const int weapon = (int)pWeapon->dwType;
    const int totalAmmo = (int)pWeapon->dwAmmo;
    const int clipAmmo = (int)pWeapon->dwAmmoInClip;
    std::lock_guard<std::mutex> lock(ammoCacheMutex);
    if (weapon == lastAmmoWeapon && totalAmmo == lastAmmoTotal && clipAmmo == lastAmmoClip) return;
    lastAmmoWeapon = weapon;
    lastAmmoTotal = totalAmmo;
    lastAmmoClip = clipAmmo;
    env->CallVoidMethod(thiz, jUpdateAmmo, weapon, totalAmmo, clipAmmo);"""
if anchor not in cpp:
    raise SystemExit("Ammo JNI callback anchor missing; refusing partial optimization")
cpp = cpp.replace(anchor, replacement, 1)
write(hud_cpp, cpp)

# Keep updates installable over the user's current app: only increment the code
# and beta label; package id, permanent signing and external game cache stay intact.
gradle = app / "build.gradle"
g = read(gradle)
g, code_count = re.subn(r"(?m)^(\s*versionCode\s+)\d+\s*$", r"\g<1>2016", g, count=1)
g, name_count = re.subn(r'(?m)^(\s*versionName\s+)"[^"]+"\s*$', r'\g<1>"2.0.16"', g, count=1)
if code_count != 1 or name_count != 1:
    raise SystemExit("Could not safely increment versionCode/versionName")
write(gradle, g)

# Small, round speech-bubble icon, placed in its 36dp touch target under the stars.
chat_path = app / "src/main/assets/sunrise_chat_toggle.html"
chat = read(chat_path)
chat = re.sub(r"button\{width:\d+px;height:\d+px;", "button{width:32px;height:32px;", chat, count=1)
chat = re.sub(r"svg\{width:17px;height:17px;", "svg{width:19px;height:19px;", chat, count=1)
chat = re.sub(r"border-radius:[^;]+;", "border-radius:50%;", chat, count=1)
if "border-radius:50%" not in chat or "width:32px;height:32px" not in chat:
    raise SystemExit("Circular chat control styling check failed")
write(chat_path, chat)

# Strip dead 2.0.15 shortcut artwork from the generated APK.
res = app / "src/main/res/drawable"
for name in ("sunrise_hud_icon_bg.xml", "sunrise_icon_phone.xml", "sunrise_icon_shop.xml",
             "sunrise_icon_backpack.xml", "sunrise_icon_camera.xml"):
    (res / name).unlink(missing_ok=True)

# Assertions run on every CI build before Android compilation.
for relative in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    tree = ET.parse(app / relative)
    all_ids = {node.get(a(ANDROID, "id")): node for node in tree.getroot().iter()
               if node.get(a(ANDROID, "id"))}
    for required_id in ("@+id/radar_layout", "@+id/sunrise_hud_status",
                        "@+id/sunrise_wanted_stars", "@+id/sunrise_chat_toggle"):
        if required_id not in all_ids: raise SystemExit(f"HUD validation failed: {required_id} missing")
    for removed_id in ("@+id/sunrise_btn_phone", "@+id/sunrise_btn_shop",
                       "@+id/sunrise_btn_backpack", "@+id/sunrise_btn_camera",
                       "@+id/sunrise_hunger_indicator", "@+id/constraintLayout5"):
        if removed_id in all_ids: raise SystemExit(f"Old HUD view still present: {removed_id}")
    if all_ids["@+id/sunrise_chat_toggle"].get(a(APP, "layout_constraintTop_toBottomOf")) != "@id/sunrise_wanted_stars":
        raise SystemExit("Chat toggle is not positioned below the wanted-star row")

if "nativeToggleFirstPersonCamera" in hj or "sunrisePhone" in hj:
    raise SystemExit("Removed shortcut code still exists in Hud.java")
if "milliseconds(100)" not in cpp or "lastAmmoWeapon" not in cpp:
    raise SystemExit("Ammo polling optimization did not apply")

print("SunRise 2.0.16 HUD applied: health/armor live, hunger honestly unknown; status badges left of radar; wanted stars to the right; circular chat below stars; obsolete hunger meter/shortcuts removed; native ammo polling/callbacks reduced; update remains package/signature/cache compatible.")
