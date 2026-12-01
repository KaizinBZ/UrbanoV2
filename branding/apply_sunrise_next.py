#!/usr/bin/env python3
"""Apply the approved SunRise 2.0.15 HUD redesign."""
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project")
app = root / "app"
ANDROID = "http://schemas.android.com/apk/res/android"
APP = "http://schemas.android.com/apk/res-auto"
ET.register_namespace("android", ANDROID)
ET.register_namespace("app", APP)
ET.register_namespace("tools", "http://schemas.android.com/tools")

def attr(ns, name):
    return "{" + ns + "}" + name

def required(path):
    if not path.is_file():
        raise SystemExit(f"Required SunRise source file missing: {path}")
    return path

def read(path):
    return required(path).read_text(encoding="utf-8-sig")

def write(path, text):
    path.write_text(text, encoding="utf-8")

# Version metadata for the first beta after 2.0.13. The package/signing setup
# remains untouched; CI independently asserts package, version, and cert.
gradle = app / "build.gradle"
g = read(gradle)
g, n_code = re.subn(r'(?m)^\s*versionCode\s+\d+\s*$', '        versionCode 2015', g, count=1)
g, n_name = re.subn(r'(?m)^\s*versionName\s+"[^"]+"\s*$', '        versionName "2.0.15"', g, count=1)
if n_code != 1 or n_name != 1:
    raise SystemExit("Could not safely update versionCode/versionName in app/build.gradle")
write(gradle, g)

# Remove only the requested launcher status copy. It was absolutely positioned,
# so deleting it does not affect the launcher layout or the Play button size.
launcher = app / "src/main/assets/urbano_launcher.html"
h = read(launcher)
h, status_count = re.subn(r'\s*<div\s+id="sunriseStatus"\s+class="sunrise-status">.*?</div>', '', h, count=1, flags=re.S)
h = re.sub(r'(?m)^\s*\.sunrise-status\s*\{[^}]*\}\s*$', '', h)
h = re.sub(r'(?m)^\s*window\.setServerStatus\s*=\s*function\([^}]*\};\s*$', '', h)
if "STATUS SA-MP: CONSULTANDO" in h or "STATUS SA-MP INDISPONÍVEL" in h:
    raise SystemExit("SA-MP status label remains in the generated launcher")
if status_count not in (0, 1):
    raise SystemExit("Unexpected duplicate status labels in launcher")
write(launcher, h)

# The prior launcher bridge had a now-unused polling label method. Remove it
# and its call sites too, so the obsolete wording is not kept in the APK.
home = app / "src/main/java/com/brilliant/game/launcher/activities/HomeActivity.java"
home_text = read(home)
method_start = home_text.find("    private void updateLauncherServerStatus(")
if method_start >= 0:
    body_start = home_text.find("{", method_start)
    depth = 0
    method_end = -1
    for i in range(body_start, len(home_text)):
        if home_text[i] == "{": depth += 1
        elif home_text[i] == "}":
            depth -= 1
            if depth == 0:
                method_end = i + 1
                break
    if method_end < 0: raise SystemExit("Could not parse obsolete server-status method")
    home_text = home_text[:method_start] + home_text[method_end:]
home_text = re.sub(r'(?m)^\s*updateLauncherServerStatus\([^;]*\);\s*$', '', home_text)
if "STATUS SA-MP: CONSULTANDO" in home_text or "STATUS SA-MP INDISPONÍVEL" in home_text:
    raise SystemExit("Obsolete SA-MP status wording remains in HomeActivity")
write(home, home_text)

# Compact the auxiliary buttons under the map, remove the extra GTA-like run
# shortcut and the duplicate aim art, and add a small HTML control adjacent to
# that strip. Native GTA controls are not moved or deleted by these edits.
for relative in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    path = app / relative
    tree = ET.parse(required(path))
    layout = tree.getroot()
    ids = {node.get(attr(ANDROID, "id")): node for node in layout.iter() if node.get(attr(ANDROID, "id"))}
    container = ids.get("@+id/action_buttons_container")
    radar = ids.get("@+id/radar_layout")
    if container is None or radar is None:
        raise SystemExit(f"Could not locate HUD action strip or map in {relative}")
    for view_id in ("btn_run", "btn_aim"):
        node = ids.get("@+id/" + view_id)
        if node is not None:
            parent = next((p for p in layout.iter() if node in list(p)), None)
            if parent is not None:
                parent.remove(node)
    container.set(attr(APP, "layout_constraintTop_toBottomOf"), "@id/radar_layout")
    container.attrib.pop(attr(APP, "layout_constraintBottom_toBottomOf"), None)
    container.attrib.pop(attr(ANDROID, "layout_marginBottom"), None)
    container.set(attr(ANDROID, "layout_marginTop"), "4dp")
    container.set(attr(ANDROID, "layout_marginStart"), "8dp")
    # The former toggle duplicated the aim icon; use a dedicated, unobtrusive
    # control glyph while keeping the same view dimensions and click behavior.
    toggle = ids.get("@+id/btn_toggle")
    if toggle is None:
        raise SystemExit(f"Could not locate HUD auxiliary toggle in {relative}")
    toggle.set(attr(ANDROID, "src"), "@drawable/sunrise_hud_controls")
    toggle.set(attr(ANDROID, "contentDescription"), "Abrir controles auxiliares")
    old_chat = ids.get("@+id/sunrise_chat_toggle")
    if old_chat is not None:
        parent = next((p for p in layout.iter() if old_chat in list(p)), None)
        if parent is not None:
            parent.remove(old_chat)
    web = ET.Element("WebView")
    web.set(attr(ANDROID, "id"), "@+id/sunrise_chat_toggle")
    web.set(attr(ANDROID, "layout_width"), "38dp")
    web.set(attr(ANDROID, "layout_height"), "38dp")
    web.set(attr(ANDROID, "background"), "@android:color/transparent")
    web.set(attr(ANDROID, "contentDescription"), "Recolher ou expandir o chat")
    web.set(attr(ANDROID, "overScrollMode"), "never")
    web.set(attr(APP, "layout_constraintStart_toEndOf"), "@id/action_buttons_container")
    web.set(attr(APP, "layout_constraintTop_toTopOf"), "@id/action_buttons_container")
    web.set(attr(ANDROID, "layout_marginStart"), "2dp")
    layout.append(web)
    tree.write(path, encoding="utf-8", xml_declaration=True)

# Move just the hunger row slightly up/right within its existing status panel;
# hide only the date/time number tiles under it, keeping health/armor/weapon HUD.
for relative in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    path = app / relative
    tree = ET.parse(required(path))
    layout = tree.getroot()
    nodes = {node.get(attr(ANDROID, "id")): node for node in layout.iter() if node.get(attr(ANDROID, "id"))}
    hunger_row = nodes.get("@+id/constraintLayout5")
    if hunger_row is None:
        raise SystemExit(f"Could not find the hunger row in {relative}")
    hunger_row.set(attr(ANDROID, "layout_marginTop"), "1dp")
    hunger_row.set(attr(ANDROID, "layout_marginEnd"), "2dp")
    for view_id in ("brp_hud_date", "brp_hud_time"):
        tile = nodes.get("@+id/" + view_id)
        if tile is None:
            raise SystemExit(f"Could not find expected date/time tile {view_id} in {relative}")
        tile.set(attr(ANDROID, "visibility"), "gone")
    tree.write(path, encoding="utf-8", xml_declaration=True)

# Drop artwork used only by the removed auxiliary run and duplicate aim buttons.
for obsolete in ("sunrise_hud_run.webp", "sunrise_hud_aim.webp"):
    (app / "src/main/res/drawable-nodpi" / obsolete).unlink(missing_ok=True)

# Add a dedicated vector glyph for the auxiliary-controls toggle.
res_drawable = app / "src/main/res/drawable"
res_drawable.mkdir(parents=True, exist_ok=True)
(res_drawable / "sunrise_hud_controls.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>\n<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24">\n    <path android:fillColor="#FFFFFFFF" android:pathData="M4,6h16v2H4zM4,11h16v2H4zM4,16h11v2H4zM18,15l4,2.5L18,20z" />\n</vector>\n''', encoding="utf-8")

# Install the floating HTML chat control locally; no remote navigation/network.
assets = app / "src/main/assets"
assets.mkdir(parents=True, exist_ok=True)
(assets / "sunrise_chat_toggle.html").write_text('''<!doctype html>\n<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no"><meta name="color-scheme" content="dark"><style>\n*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}html,body{margin:0;width:100%;height:100%;overflow:hidden;background:transparent;font-family:Arial,sans-serif}body{display:grid;place-items:center}button{width:36px;height:36px;border:1px solid rgba(255,113,87,.8);border-radius:11px;background:linear-gradient(145deg,rgba(45,16,19,.96),rgba(14,15,20,.96));box-shadow:0 3px 12px rgba(0,0,0,.45),inset 0 1px rgba(255,255,255,.1);display:grid;place-items:center;color:#fff;padding:0;outline:none;touch-action:manipulation}button:active{transform:scale(.92);background:linear-gradient(145deg,#7f1f25,#251317)}svg{width:21px;height:21px;filter:drop-shadow(0 1px 2px #000)}.hide{display:none}button[aria-pressed="false"]{border-color:rgba(255,191,109,.9)}\n</style></head><body><button id="chatToggle" type="button" aria-label="Recolher chat" aria-pressed="true" title="Recolher chat"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#fff" d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-7l-5 3v-3H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zm1.5 4a1 1 0 1 0 0 2h13a1 1 0 1 0 0-2zm0 4a1 1 0 1 0 0 2h9a1 1 0 1 0 0-2z"/></svg></button><script>\n(function(){var button=document.getElementById('chatToggle');function setState(visible){button.setAttribute('aria-pressed',visible?'true':'false');var label=visible?'Recolher chat':'Expandir chat';button.setAttribute('aria-label',label);button.title=label;}button.addEventListener('click',function(){try{if(window.SunRiseChat){setState(!!window.SunRiseChat.toggle());}}catch(e){}});window.addEventListener('load',function(){try{if(window.SunRiseChat)setState(!!window.SunRiseChat.isVisible());}catch(e){}});})();\n</script></body></html>\n''', encoding="utf-8")

# Connect the HTML button to real C++ Chat visibility. The chat's display flag
# is made atomic because WebView JavaScript and the game render loop differ.
hud_java = app / "src/main/java/com/brilliant/game/ui/hud/Hud.java"
hj = read(hud_java)
for imp in ("import android.webkit.JavascriptInterface;", "import android.webkit.WebResourceRequest;", "import android.webkit.WebSettings;", "import android.webkit.WebView;", "import android.webkit.WebViewClient;"):
    if imp not in hj:
        hj = hj.replace("import android.widget.TextView;", "import android.widget.TextView;\n" + imp, 1)
if "private WebView sunriseChatToggle;" not in hj:
    anchor = "    public ViewGroup viewGroup = null;"
    if anchor not in hj: raise SystemExit("Hud.java field insertion anchor missing")
    hj = hj.replace(anchor, anchor + "\n    private WebView sunriseChatToggle;", 1)
for exact in (
    "    private ImageButton btnRun;\n", "    private ImageButton btnAim;\n",
    "    private static final int BUTTON_RUN = 11;\n", "    private static final int BUTTON_AIM = 12;\n",
    "        btnRun = viewGroup.findViewById(R.id.btn_run);\n", "        btnAim = viewGroup.findViewById(R.id.btn_aim);\n",
    "        setupPadButton(btnRun, BUTTON_RUN);\n", "        setupPadButton(btnAim, BUTTON_AIM);\n",
    "        if (btnRun != null) btnRun.setVisibility(visibility);\n", "        if (btnAim != null) btnAim.setVisibility(visibility);\n",
):
    hj = hj.replace(exact, "")
if any(token in hj for token in ("R.id.btn_run", "R.id.btn_aim", "btnRun", "btnAim", "BUTTON_RUN", "BUTTON_AIM")):
    raise SystemExit("Stale extra-run/duplicate-aim Java references remain")
if "private native boolean nativeToggleChatVisibility();" not in hj:
    anchor = "    native void nativeClick(int buttonId);"
    if anchor not in hj: raise SystemExit("Hud.java native method anchor missing")
    hj = hj.replace(anchor, anchor + "\n    private native boolean nativeToggleChatVisibility();\n    private native boolean nativeIsChatVisible();", 1)
if "setupChatToggle();" not in hj:
    anchor = "        initViews();\n        HudInit();"
    if anchor not in hj: raise SystemExit("Hud.java constructor insertion anchor missing")
    hj = hj.replace(anchor, "        initViews();\n        setupChatToggle();\n        HudInit();", 1)
if "private void setupChatToggle()" not in hj:
    anchor = "    private boolean isTablet() {"
    method = '''    private void setupChatToggle() {\n        if (viewGroup == null) return;\n        sunriseChatToggle = viewGroup.findViewById(R.id.sunrise_chat_toggle);\n        if (sunriseChatToggle == null) return;\n        sunriseChatToggle.setBackgroundColor(android.graphics.Color.TRANSPARENT);\n        sunriseChatToggle.setVerticalScrollBarEnabled(false);\n        sunriseChatToggle.setHorizontalScrollBarEnabled(false);\n        sunriseChatToggle.setOverScrollMode(View.OVER_SCROLL_NEVER);\n        sunriseChatToggle.setClickable(true);\n        WebSettings settings = sunriseChatToggle.getSettings();\n        settings.setJavaScriptEnabled(true);\n        settings.setDomStorageEnabled(false);\n        settings.setAllowFileAccess(true);\n        settings.setAllowContentAccess(false);\n        settings.setAllowFileAccessFromFileURLs(false);\n        settings.setAllowUniversalAccessFromFileURLs(false);\n        settings.setBlockNetworkLoads(true);\n        settings.setSupportZoom(false);\n        sunriseChatToggle.addJavascriptInterface(new ChatToggleBridge(), "SunRiseChat");\n        sunriseChatToggle.setWebViewClient(new WebViewClient() {\n            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) { return true; }\n            @SuppressWarnings("deprecation")\n            @Override public boolean shouldOverrideUrlLoading(WebView view, String url) { return true; }\n        });\n        sunriseChatToggle.loadUrl("file:///android_asset/sunrise_chat_toggle.html");\n    }\n\n    private final class ChatToggleBridge {\n        @JavascriptInterface public boolean isVisible() { return nativeIsChatVisible(); }\n        @JavascriptInterface public boolean toggle() { return nativeToggleChatVisibility(); }\n    }\n\n    public void destroyChatToggle() {\n        if (sunriseChatToggle != null) {\n            sunriseChatToggle.stopLoading();\n            sunriseChatToggle.removeJavascriptInterface("SunRiseChat");\n            sunriseChatToggle.loadUrl("about:blank");\n            sunriseChatToggle.destroy();\n            sunriseChatToggle = null;\n        }\n    }\n\n'''
    if anchor not in hj: raise SystemExit("Hud.java method insertion point missing")
    hj = hj.replace(anchor, method + anchor, 1)
write(hud_java, hj)

# Ensure the Android WebView is released with Samp activity destruction.
samp_java = app / "src/main/java/com/brilliant/game/core/Samp.java"
samp = read(samp_java)
if "mHud.destroyChatToggle();" not in samp:
    anchor = "        super.onDestroy();"
    if anchor not in samp: raise SystemExit("Samp.onDestroy super-call anchor missing")
    samp = samp.replace(anchor, "        if (mHud != null) mHud.destroyChatToggle();\n" + anchor, 1)
write(samp_java, samp)

# Use the attached SUV sunset image for both the post-Jogar download view and
# the in-game startup view. The ImageViews are first children so progress/UI
# overlays stay above them; centerCrop preserves the photo aspect ratio.
image_source = Path("branding/sunrise_loading.jpg")
required(image_source)
drawable_nodpi = app / "src/main/res/drawable-nodpi"
drawable_nodpi.mkdir(parents=True, exist_ok=True)
shutil.copyfile(image_source, drawable_nodpi / "sunrise_loading.jpg")
image_view = f'''    <ImageView\n        android:id="@+id/sunrise_loading_background"\n        android:layout_width="0dp"\n        android:layout_height="0dp"\n        android:contentDescription="@null"\n        android:importantForAccessibility="no"\n        android:scaleType="centerCrop"\n        android:src="@drawable/sunrise_loading"\n        app:layout_constraintBottom_toBottomOf="parent"\n        app:layout_constraintEnd_toEndOf="parent"\n        app:layout_constraintStart_toStartOf="parent"\n        app:layout_constraintTop_toTopOf="parent" />\n\n'''
for relative in ("src/main/res/layout/game_load_screen.xml", "src/main/res/layout/launcher_load_game_activity.xml"):
    path = app / relative
    text = read(path)
    text = re.sub(r'android:background="@drawable/loading_screen"', 'android:background="@drawable/sunrise_loading"', text, count=1)
    if "@+id/sunrise_loading_background" not in text:
        # Insert immediately after the root element's opening tag, before all overlays.
        match = re.search(r'<androidx\.constraintlayout\.widget\.ConstraintLayout\b[^>]*>', text)
        if not match: raise SystemExit(f"Could not find ConstraintLayout root in {relative}")
        text = text[:match.end()] + "\n" + image_view + text[match.end():]
    write(path, text)

load_game_java = app / "src/main/java/com/brilliant/game/launcher/activities/LoadGameActivity.java"
load_java = read(load_game_java)
start = load_java.find("    private void playIntroVideo() {")
end = load_java.find("    private void startCacheInstallation()", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate existing intro-video method boundaries")
load_java = load_java[:start] + '''    private void playIntroVideo() {\n        // The user-selected still image is the actual loading background.\n        if (introVideoView != null) {\n            introVideoView.stopPlayback();\n            introVideoView.setVisibility(View.GONE);\n        }\n    }\n\n''' + load_java[end:]
write(load_game_java, load_java)

# Make native chat visibility thread-safe and actually skip rendering while hidden.
chat_h = app / "src/main/cpp/multiplayer/gui/samp_widgets/chat.h"
ch = read(chat_h)
if "#include <atomic>" not in ch:
    ch = ch.replace("#pragma once", "#pragma once\n\n#include <atomic>", 1)
ch = ch.replace("    void toggleVisibility() { m_showingChat = !m_showingChat; }\n    bool isVisible() const { return m_showingChat; }", "    void toggleVisibility() { bool visible = m_showingChat.load(); while (!m_showingChat.compare_exchange_weak(visible, !visible)) {} }\n    bool isVisible() const { return m_showingChat.load(); }")
ch = ch.replace("    bool m_showingChat = true;", "    std::atomic_bool m_showingChat{true};")
if "std::atomic_bool m_showingChat{true};" not in ch:
    raise SystemExit("Could not make native chat visibility atomic")
if "virtual void touchEvent(const ImVec2& pos, TouchType type) override;" not in ch:
    anchor = "    virtual void draw(ImGuiRenderer* renderer) override;"
    if anchor not in ch: raise SystemExit("Chat.h touch-event insertion anchor missing")
    ch = ch.replace(anchor, anchor + "\n    virtual void touchEvent(const ImVec2& pos, TouchType type) override;", 1)
write(chat_h, ch)
chat_cpp = app / "src/main/cpp/multiplayer/gui/samp_widgets/chat.cpp"
cc = read(chat_cpp)
if "void Chat::touchEvent(const ImVec2& pos, TouchType type)" not in cc:
    anchor = "void Chat::draw(ImGuiRenderer* renderer)"
    method = """void Chat::touchEvent(const ImVec2& pos, TouchType type) {
    if (!m_showingChat.load()) return;
    ListBox::touchEvent(pos, type);
}

"""
    if anchor not in cc: raise SystemExit("Chat.cpp touch-event insertion anchor missing")
    cc = cc.replace(anchor, method + anchor, 1)
old_draw = "void Chat::draw(ImGuiRenderer* renderer)\n{\n    ImVec2 chatPosition = getAdaptiveChatPosition();"
new_draw = "void Chat::draw(ImGuiRenderer* renderer)\n{\n    if (!m_showingChat.load()) return;\n    ImVec2 chatPosition = getAdaptiveChatPosition();"
if old_draw in cc:
    cc = cc.replace(old_draw, new_draw, 1)
elif "if (!m_showingChat.load()) return;" not in cc:
    raise SystemExit("Could not guard native Chat::draw with its visibility flag")
write(chat_cpp, cc)

hud_cpp = app / "src/main/cpp/multiplayer/java/Hud.cpp"
cpp = read(hud_cpp)
if '#include "gui/gui.h"' not in cpp:
    cpp = cpp.replace('#include "main.h"', '#include "main.h"\n#include "gui/gui.h"', 1)
if "extern UI* pUI;" not in cpp:
    cpp = cpp.replace("extern CNetGame* pNetGame;", "extern UI* pUI;\nextern CNetGame* pNetGame;", 1)
# Remove the two obsolete auxiliary-only mappings; GTA's native touch controls
# are separately rendered by GTASA and remain untouched.
cpp = cpp.replace("        case 11: LocalPlayerKeys.bKeys[ePadKeys::KEY_SPRINT] = down; break;             // correr\n", "")
cpp = cpp.replace("        case 12: LocalPlayerKeys.bKeys[ePadKeys::KEY_HANDBRAKE] = down; break;          // mirar/targeting\n", "")
if "Java_com_brilliant_game_ui_hud_Hud_nativeToggleChatVisibility" not in cpp:
    cpp += '''\n\nextern "C"\nJNIEXPORT jboolean JNICALL\nJava_com_brilliant_game_ui_hud_Hud_nativeToggleChatVisibility(JNIEnv *env, jobject thiz) {\n    if (!pUI || !pUI->chat()) return JNI_FALSE;\n    pUI->chat()->toggleVisibility();\n    return pUI->chat()->isVisible() ? JNI_TRUE : JNI_FALSE;\n}\n\nextern "C"\nJNIEXPORT jboolean JNICALL\nJava_com_brilliant_game_ui_hud_Hud_nativeIsChatVisible(JNIEnv *env, jobject thiz) {\n    return (pUI && pUI->chat() && pUI->chat()->isVisible()) ? JNI_TRUE : JNI_FALSE;\n}\n'''
if "Java_com_brilliant_game_ui_hud_Hud_nativeIsChatVisible" not in cpp:
    raise SystemExit("Native chat JNI state accessor missing")
write(hud_cpp, cpp)

print("Applied SunRise 2.0.14 baseline: launcher status removed; redundant auxiliary controls removed; chat WebView/JNI wired; hunger/date-time HUD adjusted; loading photo applied. Native GTASA control appearance intentionally unchanged because the inspected Harsh APK assets do not include compatible native touch textures.")

# SunRise 2.0.15: utility actions beside the radar, compact chat switch, and
# an honest circular hunger indicator. The client source has no hunger stat or
# server callback; do not synthesize a percentage. Keep the indicator unfilled
# until a real server-provided value is available.
for relative in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    path = app / relative
    tree = ET.parse(required(path))
    layout = tree.getroot()
    ids = {node.get(attr(ANDROID, "id")): node for node in layout.iter() if node.get(attr(ANDROID, "id"))}
    radar = ids.get("@+id/radar_layout")
    old_chat = ids.get("@+id/sunrise_chat_toggle")
    if radar is None or old_chat is None:
        raise SystemExit(f"Radar/chat layout nodes missing in {relative}")
    parent = next((p for p in layout.iter() if old_chat in list(p)), None)
    if parent is not None:
        parent.remove(old_chat)

    utility = ET.Element("LinearLayout")
    utility.set(attr(ANDROID, "id"), "@+id/sunrise_utility_buttons")
    utility.set(attr(ANDROID, "layout_width"), "wrap_content")
    utility.set(attr(ANDROID, "layout_height"), "wrap_content")
    utility.set(attr(ANDROID, "orientation"), "horizontal")
    utility.set(attr(ANDROID, "gravity"), "center_vertical")
    utility.set(attr(ANDROID, "contentDescription"), "Atalhos de telefone, loja, mochila e câmera")
    utility.set(attr(APP, "layout_constraintStart_toEndOf"), "@id/radar_layout")
    utility.set(attr(APP, "layout_constraintTop_toTopOf"), "@id/radar_layout")
    utility.set(attr(ANDROID, "layout_marginStart"), "2dp")
    utility.set(attr(ANDROID, "layout_marginTop"), "2dp")
    for view_id, label, drawable in (
        ("sunrise_btn_phone", "Menu do telefone", "sunrise_icon_phone"),
        ("sunrise_btn_shop", "Loja", "sunrise_icon_shop"),
        ("sunrise_btn_backpack", "Mochila", "sunrise_icon_backpack"),
        ("sunrise_btn_camera", "Câmera em primeira pessoa", "sunrise_icon_camera"),
    ):
        button = ET.SubElement(utility, "ImageButton")
        button.set(attr(ANDROID, "id"), "@+id/" + view_id)
        button.set(attr(ANDROID, "layout_width"), "24dp")
        button.set(attr(ANDROID, "layout_height"), "24dp")
        button.set(attr(ANDROID, "layout_marginEnd"), "2dp")
        button.set(attr(ANDROID, "background"), "@drawable/sunrise_hud_icon_bg")
        button.set(attr(ANDROID, "src"), "@drawable/" + drawable)
        button.set(attr(ANDROID, "scaleType"), "centerInside")
        button.set(attr(ANDROID, "padding"), "4dp")
        button.set(attr(ANDROID, "contentDescription"), label)
    layout.append(utility)

    # Display the fork-and-knife ring and chat collapse button in a separate
    # row below the new shortcuts, beside (not over) the map.
    hunger = ET.Element("com.brilliant.game.ui.hud.HungerIndicatorView")
    hunger.set(attr(ANDROID, "id"), "@+id/sunrise_hunger_indicator")
    hunger.set(attr(ANDROID, "layout_width"), "36dp")
    hunger.set(attr(ANDROID, "layout_height"), "36dp")
    hunger.set(attr(ANDROID, "contentDescription"), "Indicador de fome; valor indisponível no cliente atual")
    hunger.set(attr(APP, "layout_constraintStart_toStartOf"), "@id/sunrise_utility_buttons")
    hunger.set(attr(APP, "layout_constraintTop_toBottomOf"), "@id/sunrise_utility_buttons")
    hunger.set(attr(ANDROID, "layout_marginTop"), "2dp")
    layout.append(hunger)
    eat_row = ids.get("@+id/constraintLayout5")
    if eat_row is not None:
        eat_row.set(attr(ANDROID, "visibility"), "gone")

    web = ET.Element("WebView")
    web.set(attr(ANDROID, "id"), "@+id/sunrise_chat_toggle")
    web.set(attr(ANDROID, "layout_width"), "30dp")
    web.set(attr(ANDROID, "layout_height"), "30dp")
    web.set(attr(ANDROID, "background"), "@android:color/transparent")
    web.set(attr(ANDROID, "contentDescription"), "Recolher ou expandir o chat")
    web.set(attr(ANDROID, "overScrollMode"), "never")
    web.set(attr(APP, "layout_constraintStart_toEndOf"), "@id/sunrise_hunger_indicator")
    web.set(attr(APP, "layout_constraintTop_toTopOf"), "@id/sunrise_hunger_indicator")
    web.set(attr(ANDROID, "layout_marginStart"), "4dp")
    layout.append(web)
    tree.write(path, encoding="utf-8", xml_declaration=True)

# Icons share a restrained amber outline and dark translucent round hit target.
res_drawable = app / "src/main/res/drawable"
res_drawable.mkdir(parents=True, exist_ok=True)
(res_drawable / "sunrise_hud_icon_bg.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="oval">
    <solid android:color="#CC15171C" />
    <stroke android:width="1dp" android:color="#FFFFB85C" />
</shape>
''', encoding="utf-8")
icons = {
    "sunrise_icon_phone.xml": "M7,2h10a2,2 0,0 1,2 2v16a2,2 0,0 1,-2 2H7a2,2 0,0 1,-2 -2V4a2,2 0,0 1,2 -2m0,3v13h10V5H7m4,14h2v1h-2z",
    "sunrise_icon_shop.xml": "M4,4h2l2.2,10.2a2,2 0,0 0,2 1.6h7.2a2,2 0,0 0,2 -1.6L21,8H7M10,20a1.5,1.5 0,1 1,-3 0a1.5,1.5 0,0 1,3 0m9,0a1.5,1.5 0,1 1,-3 0a1.5,1.5 0,0 1,3 0",
    "sunrise_icon_backpack.xml": "M8,5a4,4 0,0 1,8 0h2a3,3 0,0 1,3 3v10a2,2 0,0 1,-2 2H5a2,2 0,0 1,-2 -2V8a3,3 0,0 1,3 -3m2,0h4a2,2 0,0 0,-4 0m-2,5v9h8v-9a1,1 0,0 0,-1 -1h-6a1,1 0,0 0,-1 1m2,2h4v2h-4z",
    "sunrise_icon_camera.xml": "M9,4h6l1.5,2H20a2,2 0,0 1,2 2v10a2,2 0,0 1,-2 2H4a2,2 0,0 1,-2 -2V8a2,2 0,0 1,2 -2h2.5zM12,8a5,5 0,1 0,0 10a5,5 0,0 0,0 -10m0,2a3,3 0,1 1,0 6a3,3 0,0 1,0 -6",
}
for filename, path_data in icons.items():
    (res_drawable / filename).write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24">\n'
        f'  <path android:fillColor="#FFFFD18A" android:pathData="{path_data}" />\n</vector>\n', encoding="utf-8")

# Circular meter shows only a neutral track until an authoritative game value
# exists. There is no hunger stat/callback in this client, so no 100%/0% fake.
hunger_java = app / "src/main/java/com/brilliant/game/ui/hud/HungerIndicatorView.java"
hunger_java.write_text('''package com.brilliant.game.ui.hud;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.util.AttributeSet;
import android.view.View;

/** Circular fork-and-knife indicator. It remains explicitly unknown until a
 * real server/client hunger value is wired to setHungerPercent(). */
public final class HungerIndicatorView extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private int hungerPercent = -1;
    private final RectF arc = new RectF();

    public HungerIndicatorView(Context context) { super(context); init(); }
    public HungerIndicatorView(Context context, AttributeSet attrs) { super(context, attrs); init(); }
    public HungerIndicatorView(Context context, AttributeSet attrs, int defStyleAttr) { super(context, attrs, defStyleAttr); init(); }
    private void init() {
        setLayerType(View.LAYER_TYPE_SOFTWARE, null);
        setContentDescription("Indicador de fome; valor indisponível no cliente atual");
    }
    public void setHungerPercent(int percent) {
        hungerPercent = Math.max(0, Math.min(100, percent));
        setContentDescription("Fome " + hungerPercent + "%");
        invalidate();
    }
    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float cx = getWidth() / 2f, cy = getHeight() / 2f;
        float radius = Math.min(getWidth(), getHeight()) * .39f;
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(Math.max(2f, radius * .14f));
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setColor(0x887A7165);
        arc.set(cx-radius, cy-radius, cx+radius, cy+radius);
        canvas.drawArc(arc, -90, 360, false, paint);
        if (hungerPercent >= 0) {
            paint.setColor(0xFFFFB85C);
            canvas.drawArc(arc, -90, 3.6f*hungerPercent, false, paint);
        }
        // Fork-and-knife glyph. Amber matches the HUD; its small question mark
        // signals that no authoritative hunger number is currently available.
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(Math.max(1.4f, radius*.11f));
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setColor(0xFFFFD18A);
        float top=cy-radius*.45f, bottom=cy+radius*.34f;
        float fx=cx-radius*.28f, kx=cx+radius*.27f;
        canvas.drawLine(fx, top+radius*.25f, fx, bottom, paint);
        canvas.drawLine(fx-radius*.13f, top, fx-radius*.13f, top+radius*.25f, paint);
        canvas.drawLine(fx, top, fx, top+radius*.25f, paint);
        canvas.drawLine(fx+radius*.13f, top, fx+radius*.13f, top+radius*.25f, paint);
        canvas.drawLine(kx, top, kx, bottom, paint);
        canvas.drawLine(kx-radius*.15f, top+radius*.12f, kx+radius*.15f, top+radius*.12f, paint);
        if (hungerPercent < 0) {
            paint.setStyle(Paint.Style.FILL);
            paint.setTextAlign(Paint.Align.CENTER);
            paint.setTextSize(Math.max(6f, radius*.45f));
            canvas.drawText("?", cx, getHeight()-1, paint);
        }
    }
}
''', encoding="utf-8")

# Bind the real utility actions: /mm, /donate, /inv are existing native actions;
# camera uses the existing CFirstPersonCamera toggle. Native movement controls
# and radar are not altered.
hud_java = app / "src/main/java/com/brilliant/game/ui/hud/Hud.java"
hj = read(hud_java)
if "private ImageButton sunrisePhone;" not in hj:
    anchor = "    private boolean isExtendedOpen = false;"
    if anchor not in hj: raise SystemExit("Hud.java utility field insertion anchor missing")
    hj = hj.replace(anchor, anchor + "\n    private ImageButton sunrisePhone;\n    private ImageButton sunriseShop;\n    private ImageButton sunriseBackpack;\n    private ImageButton sunriseCamera;\n    private HungerIndicatorView sunriseHungerIndicator;", 1)
if "native void nativeToggleFirstPersonCamera();" not in hj:
    anchor = "    native void nativeClick(int buttonId);"
    if anchor not in hj: raise SystemExit("Hud.java native click declaration missing")
    hj = hj.replace(anchor, anchor + "\n    private native void nativeToggleFirstPersonCamera();", 1)
if "sunrisePhone = viewGroup.findViewById" not in hj:
    anchor = "        hudSeatButton = viewGroup.findViewById(R.id.hud_seat_button);"
    if anchor not in hj: raise SystemExit("Hud.java initViews insertion anchor missing")
    hj = hj.replace(anchor, anchor + "\n        sunrisePhone = viewGroup.findViewById(R.id.sunrise_btn_phone);\n        sunriseShop = viewGroup.findViewById(R.id.sunrise_btn_shop);\n        sunriseBackpack = viewGroup.findViewById(R.id.sunrise_btn_backpack);\n        sunriseCamera = viewGroup.findViewById(R.id.sunrise_btn_camera);\n        sunriseHungerIndicator = viewGroup.findViewById(R.id.sunrise_hunger_indicator);", 1)
if "setupButtonWithAnimation(sunrisePhone" not in hj:
    anchor = "        setupButtonWithAnimation(hudButtonMenu, BUTTON_MENU);"
    if anchor not in hj: raise SystemExit("Hud.java native button setup anchor missing")
    hj = hj.replace(anchor, anchor + '''\n        setupButtonWithAnimation(sunrisePhone, BUTTON_MENU);\n        setupButtonWithAnimation(sunriseShop, BUTTON_SHOP);\n        setupButtonWithAnimation(sunriseBackpack, BUTTON_INV);\n        if (sunriseCamera != null) sunriseCamera.setOnClickListener(v -> { animateButtonPress(sunriseCamera); nativeToggleFirstPersonCamera(); });\n        int emojiButtonId = activity.getResources().getIdentifier("btn_n", "id", activity.getPackageName());\n        View emojiButton = emojiButtonId == 0 ? null : viewGroup.findViewById(emojiButtonId);\n        if (emojiButton instanceof ImageView) {\n            ((ImageView) emojiButton).setBackgroundTintList(android.content.res.ColorStateList.valueOf(0xFFFFB85C));\n            ((ImageView) emojiButton).setBackgroundTintMode(android.graphics.PorterDuff.Mode.SRC_ATOP);\n        }''', 1)
# Remove fabricated hunger percentages from the old HUD; leave the old row hidden.
hj = hj.replace('''        if (eatText != null) {
            eatText.setText("100%");
        }
''', '')
hj = hj.replace('''            if (eatText != null) {
                eatText.setText("100%");
            }
''', '')
hj = hj.replace('''            if (hudEatPb != null) hudEatPb.setProgress(100);
            if (hudEatText != null) hudEatText.setText("100");''', '''            if (hudEatPb != null) hudEatPb.setProgress(0);
            if (hudEatText != null) hudEatText.setText("?");''')
if "setProgress(100)" in hj and "hudEatPb" in hj:
    raise SystemExit("A hard-coded hunger percentage remains in Hud.java")
write(hud_java, hj)

# Add first-person camera toggle through the source's existing camera module.
hud_cpp = app / "src/main/cpp/multiplayer/java/Hud.cpp"
cpp = read(hud_cpp)
if '#include "game/CFirstPersonCamera.hpp"' not in cpp:
    cpp = cpp.replace('#include "game/game.h"', '#include "game/game.h"\n#include "game/CFirstPersonCamera.hpp"', 1)
if "Java_com_brilliant_game_ui_hud_Hud_nativeToggleFirstPersonCamera" not in cpp:
    cpp += '''\n\nextern "C"\nJNIEXPORT void JNICALL\nJava_com_brilliant_game_ui_hud_Hud_nativeToggleFirstPersonCamera(JNIEnv *env, jobject thiz) {\n    CFirstPersonCamera::Toggle();\n}\n'''
write(hud_cpp, cpp)

# Round the HTML chat-collapse control and use the requested amber accent.
chat_html = assets / "sunrise_chat_toggle.html"
chat = read(chat_html)
chat = chat.replace('width:36px;height:36px;border:1px solid rgba(255,113,87,.8);border-radius:11px;background:linear-gradient(145deg,rgba(45,16,19,.96),rgba(14,15,20,.96))', 'width:28px;height:28px;border:1px solid #ffe0a6;border-radius:50%;background:linear-gradient(145deg,#ffc66f,#a45d1d)')
chat = chat.replace('button[aria-pressed="false"]{border-color:rgba(255,191,109,.9)}', 'button[aria-pressed="false"]{border-color:#fff0c8;background:linear-gradient(145deg,#ffdb96,#b87325)}')
chat = chat.replace('svg{width:21px;height:21px;', 'svg{width:17px;height:17px;')
write(chat_html, chat)

print("Prepared SunRise 2.0.15-beta HUD overlay: existing /mm, /donate and /inv actions plus the source first-person camera toggle; smaller round amber native-chat toggle beside the radar; circular fork/knife visual remains explicitly unknown because this client has no hunger field/callback. The optional btn_n tint applies only if that view exists; current SunRise layout does not expose a btn_n emoji control.")
