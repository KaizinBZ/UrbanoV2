#!/usr/bin/env python3
"""Install the user-supplied SunRise launcher/settings and branding into the build source."""
from pathlib import Path
import re
import shutil
import sys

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
print("Applied SunRise home/settings screens, persistent nickname bridge, native play/reinstall/log actions, logo assets, and HUD labels")
