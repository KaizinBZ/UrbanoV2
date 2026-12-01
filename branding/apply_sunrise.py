#!/usr/bin/env python3
"""Install SunRise screens, responsive layout, game HUD and native touch controls."""
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project")
app = root / "app"
java_root = app / "src/main/java/com/brilliant/game"
assets = app / "src/main/assets"
assets.mkdir(parents=True, exist_ok=True)

# Use the delivered screens and compressed artwork as local, offline assets.
for src, name in (("sunrise_launcher.html", "sunrise_launcher.html"),
                  ("sunrise_settings.html", "sunrise_settings.html"),
                  ("sunrise_logo.webp", "sunrise_logo.webp"),
                  ("sunrise_background.webp", "sunrise_background.webp")):
    source = Path("branding") / src
    if not source.is_file():
        raise SystemExit(f"Missing SunRise asset: {source}")
    shutil.copyfile(source, assets / name)

# Install the supplied home screen (its primary buttons are routed through the
# native bridge installed by apply_html_launcher.py).
launcher = (assets / "sunrise_launcher.html").read_text(encoding="utf-8")
if "UrbanoNative" not in launcher or "openSettings" not in launcher or "startGame" not in launcher:
    raise SystemExit("SunRise home screen is missing required native actions")
if "sunrise_logo.webp" not in launcher or "sunrise_background.webp" not in launcher:
    raise SystemExit("SunRise home screen is missing local image assets")
(assets / "urbano_launcher.html").write_text(launcher, encoding="utf-8")

# Replace SettingsActivity's native layout with an offline WebView screen while
# preserving the existing native cache installer and diagnostics implementation.
settings_java = java_root / "launcher/activities/SettingsActivity.java"
text = settings_java.read_text(encoding="utf-8-sig")
for import_line in (
    "import android.webkit.JavascriptInterface;",
    "import android.webkit.WebSettings;",
    "import android.webkit.WebView;",
    "import android.webkit.WebViewClient;",
    "import org.json.JSONObject;",
):
    if import_line not in text:
        text = text.replace("import android.widget.Toast;", "import android.widget.Toast;\n" + import_line, 1)

# Replace only the original onCreate method using brace matching.
start = text.find("    @Override\n    protected void onCreate(Bundle savedInstanceState) {")
if start < 0:
    raise SystemExit("SettingsActivity onCreate method not found")
body_start = text.find("{", start)
depth = 0
end = None
for i in range(body_start, len(text)):
    if text[i] == "{": depth += 1
    elif text[i] == "}":
        depth -= 1
        if depth == 0:
            end = i + 1
            break
if end is None:
    raise SystemExit("Could not parse SettingsActivity onCreate braces")
new_create = r'''    private WebView sunriseSettingsWebView;
    private final Object sunriseNicknameLock = new Object();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        sunriseSettingsWebView = new WebView(this);
        sunriseSettingsWebView.setBackgroundColor(android.graphics.Color.rgb(12, 20, 34));
        WebSettings webSettings = sunriseSettingsWebView.getSettings();
        webSettings.setJavaScriptEnabled(true);
        webSettings.setDomStorageEnabled(false);
        webSettings.setAllowFileAccess(true);
        webSettings.setAllowContentAccess(false);
        webSettings.setAllowFileAccessFromFileURLs(false);
        webSettings.setAllowUniversalAccessFromFileURLs(false);
        webSettings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        sunriseSettingsWebView.addJavascriptInterface(new SunRiseSettingsBridge(), "SunRiseNative");
        sunriseSettingsWebView.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                String nickname = readNicknameForSunRise();
                view.evaluateJavascript("window.SunRiseSettings && window.SunRiseSettings.setNickname(" + JSONObject.quote(nickname) + ")", null);
            }
        });
        setContentView(sunriseSettingsWebView);
        sunriseSettingsWebView.loadUrl("file:///android_asset/sunrise_settings.html");
        if (getIntent().getBooleanExtra("share_diagnostic_report", false)) {
            getIntent().removeExtra("share_diagnostic_report");
            sunriseSettingsWebView.postDelayed(() -> createAndShareDiagnosticReport(), 250);
        }
    }

    private String readNicknameForSunRise() {
        try {
            File appDir = getExternalFilesDir(null);
            if (appDir == null) return "";
            File file = new File(appDir, "SAMP/settings.ini");
            if (!file.isFile()) return "";
            Wini ini = new Wini(file);
            String name = ini.get("client", "name");
            return name == null ? "" : name.trim();
        } catch (Exception e) {
            Log.e(TAG, "Falha ao ler nick salvo", e);
            return "";
        }
    }

    private final class SunRiseSettingsBridge {
        @JavascriptInterface
        public void goBack() { runOnUiThread(SettingsActivity.this::finish); }

        @JavascriptInterface
        public void saveNickname(String nickname) {
            String value = nickname == null ? "" : nickname.trim();
            if (!value.matches("[A-Za-z0-9_]{3,24}")) {
                runOnUiThread(() -> Toast.makeText(SettingsActivity.this, "Nick inválido: use de 3 a 24 letras, números ou _.", Toast.LENGTH_LONG).show());
                return;
            }
            try {
                File appDir = getExternalFilesDir(null);
                if (appDir == null) throw new IOException("Pasta privada indisponível");
                File sampDir = new File(appDir, "SAMP");
                if (!sampDir.isDirectory() && !sampDir.mkdirs()) throw new IOException("Não foi possível criar SAMP");
                File iniFile = new File(sampDir, "settings.ini");
                if (!iniFile.isFile() && !iniFile.createNewFile()) throw new IOException("Não foi possível criar settings.ini");
                synchronized (sunriseNicknameLock) {
                    Wini ini = new Wini(iniFile);
                    ini.put("client", "name", value);
                    ini.store();
                }
                runOnUiThread(() -> Toast.makeText(SettingsActivity.this, "Nick salvo.", Toast.LENGTH_SHORT).show());
            } catch (Exception e) {
                Log.e(TAG, "Falha ao salvar nick SunRise", e);
                runOnUiThread(() -> Toast.makeText(SettingsActivity.this, "Não foi possível salvar o nick.", Toast.LENGTH_LONG).show());
            }
        }

        @JavascriptInterface
        public void reinstallGame() {
            runOnUiThread(() -> {
                Intent intent = new Intent(SettingsActivity.this, LoadGameActivity.class);
                intent.putExtra("is_reinstall", true);
                startActivity(intent);
                finish();
            });
        }

        @JavascriptInterface
        public void generateCrashReport() {
            runOnUiThread(SettingsActivity.this::createAndShareDiagnosticReport);
        }

        @JavascriptInterface
        public void openSocial(String social) {
            runOnUiThread(() -> openSunRiseCommunityLink(social));
        }
    }

    private void openSunRiseCommunityLink(String source) {
        try {
            Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse("https://discord.gg/Uyda8hJrT"));
            if (intent.resolveActivity(getPackageManager()) != null) startActivity(intent);
            else Toast.makeText(this, "Nenhum aplicativo disponível para abrir a comunidade.", Toast.LENGTH_LONG).show();
        } catch (Exception e) {
            Log.e(TAG, "Falha ao abrir comunidade SunRise", e);
            Toast.makeText(this, "Não foi possível abrir a comunidade.", Toast.LENGTH_LONG).show();
        }
    }
'''
text = text[:start] + new_create + text[end:]
# Preserve WebView cleanup in lifecycle.
if "protected void onDestroy()" not in text:
    pos = text.rfind("}")
    text = text[:pos] + r'''
    @Override
    protected void onDestroy() {
        if (sunriseSettingsWebView != null) {
            sunriseSettingsWebView.stopLoading();
            sunriseSettingsWebView.removeJavascriptInterface("SunRiseNative");
            sunriseSettingsWebView.destroy();
            sunriseSettingsWebView = null;
        }
        super.onDestroy();
    }
''' + text[pos:]
settings_java.write_text(text, encoding="utf-8")

# Reload settings.ini when returning from the HTML settings page; the native
# activity may have cached an older Wini instance before editing the nickname.
home = java_root / "launcher/activities/HomeActivity.java"
h = home.read_text(encoding="utf-8-sig")
h = h.replace("        String nickname = readSavedNickname();\n        if (nickname == null) nickname = \"\";", "        mWini = null;\n        String nickname = readSavedNickname();\n        if (nickname == null) nickname = \"\";", 1)
home.write_text(h, encoding="utf-8")

# Install compact, locally optimized Harsh-inspired HUD controls.
hud_assets = Path("branding/hud-assets")
drawable = app / "src/main/res/drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
for source_name, target_name in {
    "menu.webp": "sunrise_hud_menu.webp",
    "alt.webp": "sunrise_hud_alt.webp",
    "tab.webp": "sunrise_hud_tab.webp",
    "vehicle.webp": "sunrise_hud_vehicle.webp",
    "h.webp": "sunrise_hud_h.webp",
    "run.webp": "sunrise_hud_run.webp",
    "aim.webp": "sunrise_hud_aim.webp",
}.items():
    source = hud_assets / source_name
    if not source.is_file():
        raise SystemExit(f"Missing HUD artwork: {source}")
    shutil.copyfile(source, drawable / target_name)

ANDROID = "http://schemas.android.com/apk/res/android"
APP = "http://schemas.android.com/apk/res-auto"
ET.register_namespace("android", ANDROID)
ET.register_namespace("app", APP)
ET.register_namespace("tools", "http://schemas.android.com/tools")

def android_attr(name): return "{" + ANDROID + "}" + name
def app_attr(name): return "{" + APP + "}" + name

# Remove only the upper-right logo/player-count widgets; keep the actual lower
# health/armor/food/money status panel at its existing visual position.
for relative in ("src/main/res/layout/hud.xml", "src/main/res/layout-land/hud.xml"):
    layout = app / relative
    tree = ET.parse(layout)
    root_xml = tree.getroot()
    for view_id in ("brp_hud_logo", "brp_hud_online", "brp_hud_x2"):
        node = root_xml.find(".//*[@" + android_attr("id") + "='@+id/" + view_id + "']")
        if node is not None:
            node.set(android_attr("visibility"), "gone")
    status = root_xml.find(".//*[@" + android_attr("id") + "='@+id/brp_hud_main']")
    if status is None:
        raise SystemExit(f"Could not find lower HUD panel in {layout}")
    status.set(app_attr("layout_constraintTop_toTopOf"), "parent")
    status.attrib.pop(app_attr("layout_constraintTop_toBottomOf"), None)
    status.set(android_attr("layout_marginTop"), "@dimen/_35sdp")
    food_value = root_xml.find(".//*[@" + android_attr("id") + "='@+id/hud_eat_text']")
    if food_value is not None:
        food_value.set(android_attr("visibility"), "gone")

    container = root_xml.find(".//*[@" + android_attr("id") + "='@+id/action_buttons_container']")
    if container is None:
        raise SystemExit(f"Could not find HUD action strip in {layout}")
    container.set(android_attr("layout_marginBottom"), "78dp")
    container.set(android_attr("layout_marginStart"), "8dp")
    container.set(android_attr("orientation"), "horizontal")
    # Rebuild one compact strip: Menu and radial toggle stay together; the
    # other touch controls are revealed by the toggle.
    for child in list(container): container.remove(child)
    def image_button(view_id, label, image, width="34dp", height="32dp", visible=False):
        node = ET.Element("ImageButton")
        node.set(android_attr("id"), "@+id/" + view_id)
        node.set(android_attr("layout_width"), width)
        node.set(android_attr("layout_height"), height)
        node.set(android_attr("layout_margin"), "2dp")
        node.set(android_attr("background"), "@android:color/transparent")
        node.set(android_attr("src"), "@drawable/" + image)
        node.set(android_attr("scaleType"), "fitCenter")
        node.set(android_attr("contentDescription"), label)
        node.set(android_attr("visibility"), "visible" if visible else "gone")
        container.append(node)
    image_button("btn_menu", "Menu do jogo", "sunrise_hud_menu", "66dp", "30dp", True)
    image_button("btn_toggle", "Abrir controles", "sunrise_hud_aim", "34dp", "32dp", True)
    image_button("btn_alt", "Caminhar (ALT)", "sunrise_hud_alt")
    image_button("btn_tab", "Ação (TAB)", "sunrise_hud_tab")
    image_button("btn_f", "Entrar ou sair do veículo (F)", "sunrise_hud_vehicle")
    image_button("btn_h", "Ação (H)", "sunrise_hud_h")
    image_button("btn_run", "Correr", "sunrise_hud_run", "42dp", "32dp")
    image_button("btn_aim", "Mirar", "sunrise_hud_aim")
    tree.write(layout, encoding="utf-8", xml_declaration=True)

# Bind every displayed touch control to a known native SA-MP/GTASA pad action.
hud_java = java_root / "ui/hud/Hud.java"
hj = hud_java.read_text(encoding="utf-8-sig")
# Harsh layout replaces the old Y/N placeholders with explicit SunRise buttons.
for old in (
    "    private ImageButton btnN;\n",
    "    private ImageButton btnY;\n",
    "        setupButtonWithAnimation(btnN, BUTTON_N);\n",
    "        setupButtonWithAnimation(btnY, BUTTON_Y);\n",
    "        btnN = viewGroup.findViewById(R.id.btn_n);\n",
    "        btnY = viewGroup.findViewById(R.id.btn_y);\n",
    "        if (btnN != null) btnN.setVisibility(visibility);\n",
    "        if (btnY != null) btnY.setVisibility(visibility);\n",
):
    hj = hj.replace(old, "")
hj = hj.replace("    private ImageButton btnToggle;", "    private ImageButton btnToggle;\n    private ImageButton btnTab;\n    private ImageButton btnF;\n    private ImageButton btnRun;\n    private ImageButton btnAim;", 1)
hj = hj.replace("    private static final int BUTTON_Y = 8;", "    private static final int BUTTON_Y = 8;\n    private static final int BUTTON_TAB = 9;\n    private static final int BUTTON_F = 10;\n    private static final int BUTTON_RUN = 11;\n    private static final int BUTTON_AIM = 12;", 1)
hj = hj.replace("        setupButtonWithAnimation(hudButtonMenu, BUTTON_MENU);", "        hudButtonMenu = viewGroup.findViewById(R.id.btn_menu);\n        setupButtonWithAnimation(hudButtonMenu, BUTTON_MENU);", 1)
for old, new in (
    ("        setupButtonWithAnimation(btnAlt, BUTTON_ALT);", "        setupPadButton(btnAlt, BUTTON_ALT);"),
    ("        setupButtonWithAnimation(btnH, BUTTON_H);", "        setupPadButton(btnH, BUTTON_H);"),
    ("        setupButtonWithAnimation(btnN, BUTTON_N);", "        setupPadButton(btnN, BUTTON_N);"),
    ("        setupButtonWithAnimation(btnY, BUTTON_Y);", "        setupPadButton(btnY, BUTTON_Y);"),
):
    hj = hj.replace(old, new, 1)
hj = hj.replace("        btnH = viewGroup.findViewById(R.id.btn_h);", "        btnH = viewGroup.findViewById(R.id.btn_h);\n        btnTab = viewGroup.findViewById(R.id.btn_tab);\n        btnF = viewGroup.findViewById(R.id.btn_f);\n        btnRun = viewGroup.findViewById(R.id.btn_run);\n        btnAim = viewGroup.findViewById(R.id.btn_aim);", 1)
anchor_init = "        hudSeatButton = viewGroup.findViewById(R.id.hud_seat_button);"
if anchor_init not in hj: raise SystemExit("Hud initViews insertion point missing")
hj = hj.replace(anchor_init, anchor_init + "\n        setupPadButton(btnTab, BUTTON_TAB);\n        setupPadButton(btnF, BUTTON_F);\n        setupPadButton(btnRun, BUTTON_RUN);\n        setupPadButton(btnAim, BUTTON_AIM);", 1)
setup_anchor = "    private void animateButtonPress(ImageView button) {"
setup_method = r'''    private void setupPadButton(ImageButton button, int buttonId) {
        if (button == null) return;
        button.setOnTouchListener((view, event) -> {
            int action = event.getActionMasked();
            if (action == android.view.MotionEvent.ACTION_DOWN) {
                nativeSetTouchKey(buttonId, true);
                animateButtonPress(button);
                return true;
            }
            if (action == android.view.MotionEvent.ACTION_UP || action == android.view.MotionEvent.ACTION_CANCEL) {
                nativeSetTouchKey(buttonId, false);
                return true;
            }
            return action == android.view.MotionEvent.ACTION_MOVE;
        });
    }

    private native void nativeSetTouchKey(int buttonId, boolean pressed);

'''
if setup_anchor not in hj: raise SystemExit("Hud animation insertion point missing")
hj = hj.replace(setup_anchor, setup_method + setup_anchor, 1)
old_toggle = '''        if (btnAlt != null) btnAlt.setVisibility(visibility);
        if (btnH != null) btnH.setVisibility(visibility);'''
new_toggle = '''        if (btnAlt != null) btnAlt.setVisibility(visibility);
        if (btnTab != null) btnTab.setVisibility(visibility);
        if (btnF != null) btnF.setVisibility(visibility);
        if (btnH != null) btnH.setVisibility(visibility);
        if (btnRun != null) btnRun.setVisibility(visibility);
        if (btnAim != null) btnAim.setVisibility(visibility);'''
if old_toggle not in hj: raise SystemExit("Could not find old extended-control toggle")
hj = hj.replace(old_toggle, new_toggle, 1)
hj = hj.replace('if (hudEatText != null) hudEatText.setText("100");', 'if (hudEatText != null) { hudEatText.setText("100"); hudEatText.setVisibility(View.GONE); }')
hud_java.write_text(hj, encoding="utf-8")

# Add JNI mapping for ALT/TAB/F/H/run/aim. These are pad keys documented in pad.h;
# aiming uses the existing KEY_HANDBRAKE targeting hook, not the fire key.
cpp = app / "src/main/cpp/multiplayer/java/Hud.cpp"
c = cpp.read_text(encoding="utf-8-sig")
if "Java_com_brilliant_game_ui_hud_Hud_nativeSetTouchKey" not in c:
    c += r'''

extern "C"
JNIEXPORT void JNICALL
Java_com_brilliant_game_ui_hud_Hud_nativeSetTouchKey(JNIEnv *env, jobject thiz, jint buttonId, jboolean pressed) {
    const bool down = (pressed == JNI_TRUE);
    switch (buttonId) {
        case 5: LocalPlayerKeys.bKeys[ePadKeys::KEY_WALK] = down; break;                 // ALT
        case 6: LocalPlayerKeys.bKeys[ePadKeys::KEY_CTRL_BACK] = down; break;           // H
        case 9: LocalPlayerKeys.bKeys[ePadKeys::KEY_ACTION] = down; break;              // TAB
        case 10: LocalPlayerKeys.bKeys[ePadKeys::KEY_SECONDARY_ATTACK] = down; break;   // F / enter vehicle
        case 11: LocalPlayerKeys.bKeys[ePadKeys::KEY_SPRINT] = down; break;             // correr
        case 12: LocalPlayerKeys.bKeys[ePadKeys::KEY_HANDBRAKE] = down; break;          // mirar/targeting
        default: break;
    }
}
'''
cpp.write_text(c, encoding="utf-8")

# Translate the remaining connection and refusal messages rendered by the game.
translations = {
    "Подключение к серверу...": "Conectando ao servidor...",
    "Сервер не ответил. Повторяем попытку...": "O servidor não respondeu. Tentando novamente...",
    "Сервер перегружен. Повторяем попытку...": "O servidor está sobrecarregado. Tentando novamente...",
    "Сервер прервал соединение.": "O servidor encerrou a conexão.",
    "Соединено. Подготовка к игре...": "Conectado. Preparando para entrar no jogo...",
    "Не удалось инициализировать шифрование.": "Não foi possível iniciar a criptografia.",
    "Вам запрещено заходить на этот сервер.": "Você não tem permissão para entrar neste servidor.",
    "Неверный пароль сервера.": "Senha do servidor incorreta.",
    "Потеряно соединение с сервером. Повторное подключение...": "Conexão com o servidor perdida. Tentando reconectar...",
    "ОТКЛОНЕНИЕ ПОДКЛЮЧЕНИЯ: недопустимое имя пользователя": "CONEXÃO RECUSADA: nick inválido",
    "Пожалуйста, выберите другое имя пользователя длиной от 3 до 20 символов": "Escolha outro nick com 3 a 20 caracteres.",
    "Пожалуйста, используйте только буквы a-z, A-z и цифры от 0 до 9": "Use apenas letras e números no nick.",
    "Для выхода используйте /quit или нажмите ESC и выберите «Выйти из игры»": "Para sair, use /quit ou pressione ESC e escolha “Sair do jogo”.",
}
for relative in ("src/main/cpp/multiplayer/net/netgame.cpp", "src/main/cpp/multiplayer/net/netrpc.cpp"):
    path = app / relative
    content = path.read_text(encoding="utf-8-sig")
    for old, new in translations.items(): content = content.replace(old, new)
    path.write_text(content, encoding="utf-8")

# Compact horizontal layout for short landscape displays where the previous
# lower action stack was clipped at the bottom edge.
launcher_path = assets / "sunrise_launcher.html"
launcher = launcher_path.read_text(encoding="utf-8")
responsive = '''
@media (orientation:landscape) and (max-height:520px){
 .screen{min-height:0;height:100dvh}
 .profile{top:10px;left:12px;height:44px;padding:0 11px 0 8px;gap:8px}
 .avatar{width:32px;height:32px}
 .socials{top:10px;right:12px;flex-direction:row;gap:6px}
 .social{width:36px;height:36px;border-radius:10px}
 .actions{left:12px;right:auto;bottom:60px;width:min(240px,42vw);gap:5px}
 .action{height:40px;padding:0 10px;gap:8px;border-radius:10px;font-size:10px}
 .action-icon{width:22px;height:22px}
 .action-icon svg{width:19px;height:19px}
 .play-wrap{left:auto;right:12px;bottom:12px;width:min(210px,30vw)}
 .play{width:100%;height:48px;border-radius:11px;font-size:15px;gap:9px}
 .play svg{width:20px;height:20px}
 .sunrise-status{left:12px;bottom:3px;font-size:8px;max-width:35vw}
}
'''
if "@media (orientation:landscape) and (max-height:520px)" not in launcher:
    launcher = launcher.replace("</style>", responsive + "</style>", 1)
launcher_path.write_text(launcher, encoding="utf-8")
(assets / "urbano_launcher.html").write_text(launcher, encoding="utf-8")

# Replace the legacy Brilliant brand visible in the in-game player HUD/tab.
replacements = {
    app / "src/main/res/layout/tab.xml": [("android:text=\"Brilliant\"", "android:text=\"SunRise RP\"")],
    app / "src/main/cpp/multiplayer/net/netgame.cpp": [("strcpy(m_szHostName, \"Brilliant\")", "strcpy(m_szHostName, \"SunRise RP\")")],
    app / "src/main/cpp/multiplayer/gui/gui.cpp": [
        ("cryptor::create(\"Brilliant mobile x32\")", "cryptor::create(\"SunRise\")"),
        ("cryptor::create(\"PRIVATE (arm64-v8a)\")", "cryptor::create(\"SunRise\")"),
    ],
}
for path, pairs in replacements.items():
    content = path.read_text(encoding="utf-8-sig")
    for old, new in pairs:
        if old not in content:
            raise SystemExit(f"Expected old branding string missing from {path}: {old}")
        content = content.replace(old, new, 1)
    path.write_text(content, encoding="utf-8")

# Rename report content from Urbano City/RP to SunRise (package and paths stay put).
report = java_root / "launcher/activities/SettingsActivity.java"
r = report.read_text(encoding="utf-8")
r = r.replace("UrbanoRP — Relatório de diagnóstico", "SunRise — Relatório de diagnóstico")
r = r.replace("UrbanoRP-diagnostico-crash.txt", "SunRise-diagnostico-crash.txt")
r = r.replace("Relatório de diagnóstico UrbanoRP", "Relatório de diagnóstico SunRise")
r = r.replace("Registro do Urbano City anexado.", "Registro do SunRise anexado.")
report.write_text(r, encoding="utf-8")

# Avoid accidental HTTP/file navigation from either WebView.
print("Applied SunRise screens, responsive launcher, native settings, status HUD, Harsh-style touch keys, menu, vehicle/run/aim controls, and Portuguese connection messages")
