#!/usr/bin/env python3
"""Apply the approved SunRise 2.0.17 HUD and launcher cleanup."""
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

def required(path):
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

# Re-layout both portrait fallback and landscape HUDs. The three live/unknown
# status badges form a compact arc around the minimap rather than a side column.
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
    toggle = ids.get("@+id/sunrise_chat_toggle")
    panel = ids.get("@+id/brp_hud_main")
    money = ids.get("@+id/constraintLayout6")
    fist = ids.get("@+id/hud_fist_icon")
    ammo = ids.get("@+id/hud_ammo_layout")
    actions = ids.get("@+id/action_buttons_container")
    menu = ids.get("@+id/btn_menu")
    if any(x is None for x in (radar, zone, status, stars, toggle, panel, money, fist, ammo, actions, menu)):
        raise SystemExit(f"Required HUD anchors missing in {rel}")

    # Keep a slim left gutter as in the approved map layout.
    radar.set(a(ANDROID, "layout_marginStart"), "42dp")
    zone.set(a(ANDROID, "layout_marginStart"), "42dp")

    # Position the status badges on a triangular arc around the radar centre.
    status.set(a(ANDROID, "layout_width"), "128dp")
    status.set(a(ANDROID, "layout_height"), "128dp")
    status.set(a(ANDROID, "translationX"), "-19dp")
    status.set(a(ANDROID, "translationY"), "-19dp")
    status.set(a(ANDROID, "contentDescription"),
               "Comida, vida e colete ao redor do minimapa; valor de comida conforme dados disponíveis")
    set_anchor(status, "layout_constraintStart_toStartOf", "@id/radar_layout")
    set_anchor(status, "layout_constraintTop_toTopOf", "@id/radar_layout")
    status.set(a(ANDROID, "layout_marginStart"), "0dp")
    status.set(a(ANDROID, "layout_marginTop"), "0dp")

    # Stars remain a wanted-level view driven by the native callback, now clearly
    # outside the map at its upper-right edge.
    stars.set(a(ANDROID, "layout_width"), "wrap_content")
    stars.set(a(ANDROID, "layout_height"), "14dp")
    set_anchor(stars, "layout_constraintStart_toEndOf", "@id/radar_layout")
    set_anchor(stars, "layout_constraintTop_toTopOf", "@id/radar_layout")
    stars.set(a(ANDROID, "layout_marginStart"), "3dp")
    stars.set(a(ANDROID, "layout_marginTop"), "3dp")
    stars.attrib.pop(a(APP, "layout_constraintEnd_toEndOf"), None)
    stars.attrib.pop(a(APP, "layout_constraintBottom_toBottomOf"), None)

    # Make the old toggle icon and virtual key row disappear; leave MENU visibly
    # present but deliberately non-interactive until the future proximity design.
    for view_id in ("@+id/btn_toggle", "@+id/btn_alt", "@+id/btn_tab", "@+id/btn_f", "@+id/btn_h"):
        remove_node(layout, ids.get(view_id))
    menu.set(a(ANDROID, "clickable"), "false")
    menu.set(a(ANDROID, "focusable"), "false")
    menu.set(a(ANDROID, "contentDescription"), "MENU — sem função por enquanto")
    actions.set(a(ANDROID, "layout_width"), "wrap_content")
    actions.set(a(ANDROID, "layout_height"), "wrap_content")
    actions.attrib.pop(a(ANDROID, "layout_marginStart"), None)
    actions.set(a(ANDROID, "layout_marginTop"), "4dp")

    # Remove the oversized old HUD backing and ammunition decoration. Preserve
    # the weapon/fist icon and its existing click behavior; expose the real live
    # money value immediately above it.
    panel.set(a(ANDROID, "background"), "@android:color/transparent")
    panel.set(a(ANDROID, "layout_width"), "@dimen/_82sdp")
    panel.set(a(ANDROID, "layout_height"), "@dimen/_42sdp")
    ammo.set(a(ANDROID, "visibility"), "gone")
    money.set(a(ANDROID, "layout_width"), "@dimen/_76sdp")
    money.set(a(ANDROID, "layout_height"), "@dimen/_10sdp")
    money.set(a(ANDROID, "layout_marginTop"), "0dp")
    money.set(a(ANDROID, "layout_marginEnd"), "0dp")
    money.attrib.pop(a(APP, "layout_constraintTop_toBottomOf"), None)
    set_anchor(money, "layout_constraintTop_toTopOf", "parent")
    set_anchor(money, "layout_constraintEnd_toEndOf", "parent")
    set_anchor(money, "layout_constraintStart_toStartOf", "parent")
    set_anchor(fist, "layout_constraintEnd_toEndOf", "parent")
    set_anchor(fist, "layout_constraintBottom_toBottomOf", "parent")
    fist.attrib.pop(a(APP, "layout_constraintTop_toTopOf"), None)
    fist.set(a(ANDROID, "layout_marginEnd"), "@dimen/_8sdp")
    fist.set(a(ANDROID, "layout_marginBottom"), "0dp")
    fist.set(a(ANDROID, "layout_width"), "@dimen/_24sdp")
    fist.set(a(ANDROID, "layout_height"), "@dimen/_24sdp")
    # Use the same real balance TextView updated by Hud.setMoneyImmediate().
    amount = ids.get("@+id/hud_balance_text")
    if amount is None:
        raise SystemExit(f"Live balance TextView missing in {rel}")
    amount.set(a(ANDROID, "textColor"), "#FF70E28A")

    # Put the small arrow toggle at the chat's newly shifted horizontal origin,
    # above it, instead of beside the minimap/stars.
    guideline = ids.get("@+id/sunrise_chat_toggle_guide")
    if guideline is None:
        guideline = ET.Element("androidx.constraintlayout.widget.Guideline")
        guideline.set(a(ANDROID, "id"), "@+id/sunrise_chat_toggle_guide")
        guideline.set(a(ANDROID, "layout_width"), "wrap_content")
        guideline.set(a(ANDROID, "layout_height"), "wrap_content")
        guideline.set(a(ANDROID, "orientation"), "vertical")
        guideline.set(a(APP, "layout_constraintGuide_percent"), "0.22")
        layout.append(guideline)
    toggle.set(a(ANDROID, "layout_width"), "30dp")
    toggle.set(a(ANDROID, "layout_height"), "30dp")
    toggle.set(a(ANDROID, "contentDescription"), "Mostrar ou recolher o chat")
    set_anchor(toggle, "layout_constraintStart_toStartOf", "@id/sunrise_chat_toggle_guide")
    set_anchor(toggle, "layout_constraintTop_toTopOf", "parent")
    toggle.set(a(ANDROID, "layout_marginStart"), "0dp")
    toggle.set(a(ANDROID, "layout_marginTop"), "4dp")
    toggle.attrib.pop(a(APP, "layout_constraintTop_toBottomOf"), None)
    tree.write(path, encoding="utf-8", xml_declaration=True)

# Draw life, armor, and the existing honest hunger indicator around the radar.
status_java = app / "src/main/java/com/brilliant/game/ui/hud/SunriseHudStatusView.java"
if not status_java.is_file():
    raise SystemExit("SunriseHudStatusView.java missing")
status_java.write_text('''package com.brilliant.game.ui.hud;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.util.AttributeSet;
import android.view.View;
import com.brilliant.game.R;

/** Live life/armor and the client's existing unknown-hunger marker, arranged around the radar. */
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
        int h = clamp(health), a = clamp(armor);
        if (values[0] == h && values[1] == a) return;
        values[0] = h; values[1] = a;
        updateDescription(); invalidate();
    }
    private int clamp(int v) { return Math.max(0, Math.min(100, v)); }
    private void updateDescription() {
        setContentDescription("Vida " + values[0] + " por cento, colete " + values[1]
                + " por cento, comida sem valor fornecido pelo cliente");
    }
    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth(), h = getHeight();
        // Food at top, life at lower-left, and armor at lower-right: a compact arc
        // framing the minimap without covering its centre.
        drawBadge(canvas, 0, w * .50f, h * .10f);
        drawBadge(canvas, 1, w * .15f, h * .79f);
        drawBadge(canvas, 2, w * .85f, h * .79f);
    }
    private void drawBadge(Canvas canvas, int i, float cx, float cy) {
        float r = 12.2f * density;
        paint.setStyle(Paint.Style.FILL); paint.setColor(0xE0161920);
        canvas.drawCircle(cx, cy, r, paint);
        paint.setStyle(Paint.Style.STROKE); paint.setStrokeWidth(1.4f * density);
        paint.setColor(0xCCFFFFFF); canvas.drawCircle(cx, cy, r - .7f * density, paint);
        paint.setStrokeWidth(2.0f * density); paint.setColor(colors[i]);
        arc.set(cx-r+density,cy-r+density,cx+r-density,cy+r-density);
        if (values[i] >= 0) canvas.drawArc(arc,-90f,3.6f*values[i],false,paint);
        Drawable icon=icons[i];
        if(icon!=null){int size=Math.round(9f*density);int left=Math.round(cx-size*.5f);int top=Math.round(cy-7.3f*density);icon.setBounds(left,top,left+size,top+size);icon.draw(canvas);}
        paint.setStyle(Paint.Style.FILL);paint.setTextAlign(Paint.Align.CENTER);paint.setTextSize(7.2f*density);paint.setColor(0xFFFFFFFF);
        canvas.drawText(values[i]<0?"?":Integer.toString(values[i]),cx,cy+9.2f*density,paint);
    }
}
''', encoding="utf-8")

# Keep the actual native chat and its content, only move its origin away from the map.
settings = app / "src/main/cpp/multiplayer/gui/uisettings.cpp"
s = required(settings)
s, n1 = re.subn(r'ImVec2 UISettings::m_chatPos = ImVec2\(90\.0f,\s*14\.0f\);',
                'ImVec2 UISettings::m_chatPos = ImVec2(140.0f, 14.0f);', s, count=1)
s, n2 = re.subn(r'ImVec2 UISettings::m_chatTabletPos = ImVec2\(113\.0f,\s*18\.0f\);',
                'ImVec2 UISettings::m_chatTabletPos = ImVec2(160.0f, 18.0f);', s, count=1)
if n1 != 1 or n2 != 1:
    raise SystemExit("Could not safely move the native chat positions")
settings.write_text(s, encoding="utf-8")

# Replace the bubble with a small arrow that points toward the action: down when
# chat is open, up when collapsed. It stays local-only, with no network access.
chat = app / "src/main/assets/sunrise_chat_toggle.html"
chat.write_text('''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no"><meta name="color-scheme" content="dark"><style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}html,body{margin:0;width:100%;height:100%;overflow:hidden;background:transparent}body{display:grid;place-items:center}button{width:26px;height:26px;border:1px solid rgba(255,113,87,.78);border-radius:50%;background:rgba(17,19,24,.86);box-shadow:0 2px 7px rgba(0,0,0,.38);display:grid;place-items:center;color:#fff;padding:0;outline:none;touch-action:manipulation}button:active{transform:scale(.9)}svg{width:15px;height:15px;transition:transform .12s ease}button[aria-pressed="false"] svg{transform:rotate(180deg)}
</style></head><body><button id="chatToggle" type="button" aria-label="Recolher chat" aria-pressed="true" title="Recolher chat"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button><script>
(function(){var b=document.getElementById('chatToggle');function state(v){b.setAttribute('aria-pressed',v?'true':'false');var t=v?'Recolher chat':'Expandir chat';b.setAttribute('aria-label',t);b.title=t;}b.addEventListener('click',function(){try{if(window.SunRiseChat)state(!!window.SunRiseChat.toggle());}catch(e){}});window.addEventListener('load',function(){try{if(window.SunRiseChat)state(!!window.SunRiseChat.isVisible());}catch(e){}});})();
</script></body></html>''', encoding="utf-8")

# Remove key-toggle listeners/fields/native JNI and the MENU click listener only.
hud = app / "src/main/java/com/brilliant/game/ui/hud/Hud.java"
h = required(hud)
h = h.replace("    private ImageView hudButtonMenu;\n", "")
h = h.replace("    private static final int BUTTON_MENU = 0;\n", "")
for line in ("    private static final int BUTTON_ALT = 5;\n", "    private static final int BUTTON_H = 6;\n",
             "    private static final int BUTTON_N = 7;\n", "    private static final int BUTTON_Y = 8;\n",
             "    private static final int BUTTON_TAB = 9;\n", "    private static final int BUTTON_F = 10;\n",
             "    private ImageButton btnAlt;\n", "    private ImageButton btnH;\n", "    private ImageButton btnToggle;\n",
             "    private ImageButton btnTab;\n", "    private ImageButton btnF;\n", "    private boolean isExtendedOpen = false;\n"):
    h = h.replace(line, "")
h = h.replace("        hudButtonMenu = viewGroup.findViewById(R.id.btn_menu);\n        setupButtonWithAnimation(hudButtonMenu, BUTTON_MENU);\n", "")
h = h.replace("        setupPadButton(btnAlt, BUTTON_ALT);\n        setupPadButton(btnH, BUTTON_H);\n", "")
h = re.sub(r'\n\s*if \(btnToggle != null\) \{\s*btnToggle\.setOnClickListener\(v -> \{.*?\n\s*\}\);\s*\}\s*', '\n', h, count=1, flags=re.S)
for line in ("        btnToggle = viewGroup.findViewById(R.id.btn_toggle);\n", "        btnAlt = viewGroup.findViewById(R.id.btn_alt);\n",
             "        btnH = viewGroup.findViewById(R.id.btn_h);\n", "        btnTab = viewGroup.findViewById(R.id.btn_tab);\n",
             "        btnF = viewGroup.findViewById(R.id.btn_f);\n", "        setupPadButton(btnTab, BUTTON_TAB);\n",
             "        setupPadButton(btnF, BUTTON_F);\n"):
    h = h.replace(line, "")
h, count = re.subn(r'\n    private void setupPadButton\(ImageButton button, int buttonId\) \{.*?\n    private void animateButtonPress',
                    '\n    private void animateButtonPress', h, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not safely remove virtual-key handler")
h = h.replace("    private native void nativeSetTouchKey(int buttonId, boolean pressed);\n", "")
h, count = re.subn(r'\n    private void toggleExtendedButtons\(\) \{.*?\n    \}\s*\}\s*$', '\n}\n', h, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not safely remove virtual-key toggle method")
if any(x in h for x in ("btnToggle", "btnAlt", "btnTab", "btnF", "btnH", "nativeSetTouchKey", "toggleExtendedButtons", "hudButtonMenu")):
    raise SystemExit("Old virtual-key or MENU click wiring remains in Hud.java")
hud.write_text(h, encoding="utf-8")

# Remove the orphaned native held-key bridge used only by the deleted overlays.
cpp_path = app / "src/main/cpp/multiplayer/java/Hud.cpp"
cpp = required(cpp_path)
cpp, n = re.subn(r'\nextern "C"\nJNIEXPORT void JNICALL\nJava_com_brilliant_game_ui_hud_Hud_nativeSetTouchKey\(JNIEnv \*env, jobject thiz, jint buttonId, jboolean pressed\) \{.*?\n\}\n', '\n', cpp, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Could not safely remove virtual-key JNI bridge")
cpp_path.write_text(cpp, encoding="utf-8")

# Remove the now-unused auxiliary-control artwork.
res = app / "src/main/res/drawable"
for name in ("sunrise_hud_controls.xml", "sunrise_hud_alt.xml", "sunrise_hud_tab.xml",
             "sunrise_hud_vehicle.xml", "sunrise_hud_h.xml"):
    (res / name).unlink(missing_ok=True)

# Raise version while keeping package id, external cache and permanent key intact.
gradle = app / "build.gradle"
g = required(gradle)
g, c = re.subn(r'(?m)^(\s*versionCode\s+)\d+\s*$', r'\g<1>2017', g, count=1)
g, v = re.subn(r'(?m)^(\s*versionName\s+)"[^"]+"\s*$', r'\g<1>"2.0.17-beta"', g, count=1)
if c != 1 or v != 1:
    raise SystemExit("Could not safely set 2.0.17 version")
gradle.write_text(g, encoding="utf-8")

# Structural checks for both orientations and the native/chat callbacks.
for rel in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    t = ET.parse(app / rel)
    ids = {n.get(a(ANDROID, "id")): n for n in t.getroot().iter() if n.get(a(ANDROID, "id"))}
    for wanted in ("@+id/radar_layout", "@+id/sunrise_hud_status", "@+id/sunrise_wanted_stars",
                   "@+id/sunrise_chat_toggle", "@+id/btn_menu", "@+id/hud_balance_text", "@+id/hud_fist_icon"):
        if wanted not in ids: raise SystemExit(f"Validation failed: {wanted} missing in {rel}")
    for removed in ("@+id/btn_toggle", "@+id/btn_alt", "@+id/btn_tab", "@+id/btn_f", "@+id/btn_h"):
        if removed in ids: raise SystemExit(f"Virtual control still present: {removed}")
    if ids["@+id/btn_menu"].get(a(ANDROID, "clickable")) != "false": raise SystemExit("MENU must stay inert")
    if ids["@+id/brp_hud_main"].get(a(ANDROID, "background")) != "@android:color/transparent": raise SystemExit("Old HUD background was not removed")
    if ids["@+id/hud_ammo_layout"].get(a(ANDROID, "visibility")) != "gone": raise SystemExit("Old ammo decoration remains visible")
    if ids["@+id/sunrise_chat_toggle"].get(a(APP, "layout_constraintStart_toStartOf")) != "@id/sunrise_chat_toggle_guide": raise SystemExit("Chat arrow not aligned to chat guide")

if "ImVec2(140.0f, 14.0f)" not in s or "ImVec2(160.0f, 18.0f)" not in s:
    raise SystemExit("Native chat move validation failed")
if "hudBalanceText.setText(formatter.format(money))" not in required(hud):
    raise SystemExit("Money display is no longer connected to real game money")
print("SunRise 2.0.17 HUD applied: status badges frame radar; wanted stars outside map; native chat moved toward screen centre; small arrow toggle aligned above chat; MENU visible but inert; auxiliary touch-key controls removed; old HUD panel/ammo background cleared; live money remains above fist; package/signing/cache preserved.")
