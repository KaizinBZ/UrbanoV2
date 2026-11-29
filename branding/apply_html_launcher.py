#!/usr/bin/env python3
"""Install the user-supplied horizontal HTML launcher and bridge native actions."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

DISCORD = "https://discord.gg/Uyda8hJrT"
ANDROID = "http://schemas.android.com/apk/res/android"
root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project")
app = root / "app"
java_root = app / "src/main/java/com/brilliant/game"
activity = java_root / "launcher/activities/HomeActivity.java"
settings = java_root / "launcher/activities/SettingsActivity.java"
manifest = app / "src/main/AndroidManifest.xml"
html_source = Path(__file__).with_name("urbano_launcher.html")
html = html_source.read_text(encoding="utf-8")

# All community/purchase links open the same Discord invite, externally.
html = re.sub(r'(<a class="social"[^>]*\bhref=")[^"]*(")', rf'\g<1>{DISCORD}\g<2>', html, count=3)
html = html.replace('<header class="topbar">', '<header class="topbar" id="profileBtn" role="button" tabindex="0" aria-label="Alterar nick">', 1)
html = html.replace('.topbar{position:absolute;', '.topbar{cursor:pointer;position:absolute;', 1)
html = html.replace('Nome_SobreNome</div><span class="player-sub">Acesse sua conta</span>', 'Toque para configurar o nick</div><span class="player-sub">Toque para definir seu nick</span>', 1)

# The Android launcher is locked to landscape. Use a compact landscape layout on small phones.
mobile = re.search(r'@media\(max-width:700px\)\s*\{.*?\n\}', html, flags=re.S)
if not mobile:
    raise SystemExit("Could not locate the HTML mobile media query")
mobile_css = '''@media(max-width:700px) and (orientation:landscape){
 body{overflow:hidden}.login{min-height:100svh}.scenery{width:155%;left:-27.5%;opacity:.9}
 .topbar{top:12px;left:12px;right:auto;min-width:0;width:min(290px,42vw);height:48px;padding:0 13px;border-radius:13px}
 .player-mark{width:28px;height:28px;margin-right:9px}.player-name{font-size:13px}.player-sub{font-size:8px;letter-spacing:1px}
 .socials{top:12px;right:12px;flex-direction:row;gap:7px}.social{width:40px;height:40px;border-radius:11px}.social svg{width:19px;height:19px}
 .actions{left:12px;right:auto;bottom:12px;width:min(300px,42vw);gap:7px}.action-btn{height:47px;padding:0 12px;font-size:11px;gap:10px;border-radius:10px}.action-btn svg{width:21px;height:21px}
 .play-area{left:auto;right:12px;bottom:12px;width:min(270px,36vw)}.play{width:100%;height:55px;font-size:17px;border-radius:12px;gap:10px}
 .status{bottom:7%;font-size:9px;letter-spacing:.8px;max-width:24vw;overflow:hidden;text-overflow:ellipsis}
}'''
html = html[:mobile.start()] + mobile_css + html[mobile.end():]

# Replace placeholder modal behavior with calls into the native launcher.
replacement = '''<div class="toast" id="toast"></div>
<script>
(function(){
 const toast=document.getElementById('toast');
 function notify(message){toast.textContent=message;toast.classList.add('show');setTimeout(()=>toast.classList.remove('show'),2600)}
 function callNative(name){
  try{if(window.UrbanoNative&&typeof window.UrbanoNative[name]==='function'){window.UrbanoNative[name]();return true;}}
  catch(e){}
  notify('Ação indisponível nesta prévia.');return false;
 }
 window.setPlayerName=function(value){
  const name=(value||'').trim();
  document.querySelector('.player-name').textContent=name||'Toque para configurar o nick';
  document.querySelector('.player-sub').textContent=name?'Toque para alterar seu nick':'Toque para definir seu nick';
 };
 window.setServerStatus=function(value){document.getElementById('serverStatus').textContent=value||'STATUS SA-MP INDISPONÍVEL';};
 const profile=document.getElementById('profileBtn');
 profile.addEventListener('click',()=>callNative('openSettings'));
 profile.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();callNative('openSettings');}});
 document.querySelectorAll('.social').forEach(link=>link.addEventListener('click',e=>{e.preventDefault();callNative('openDiscord');}));
 document.getElementById('rechargeBtn').addEventListener('click',()=>callNative('openDiscord'));
 document.getElementById('logBtn').addEventListener('click',()=>callNative('sendLogs'));
 document.getElementById('playBtn').addEventListener('click',()=>callNative('startGame'));
})();
</script>'''
html, n = re.subn(r'<div class="modal-backdrop".*?</script>', replacement, html, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Could not replace placeholder HTML modal/actions")
anchor = '''</div>
</main>

<div class="toast"'''
status_anchor = '''</div>
<div class="status" id="serverStatus">STATUS SA-MP: CONSULTANDO</div>
</main>

<div class="toast"'''
if anchor not in html:
    raise SystemExit("Could not add status label to launcher")
html = html.replace(anchor, status_anchor, 1)
asset_dir = app / "src/main/assets"
asset_dir.mkdir(parents=True, exist_ok=True)
(asset_dir / "urbano_launcher.html").write_text(html, encoding="utf-8")

# Switch HomeActivity's screen to the local HTML, retaining existing game/cache/startup flows.
h = activity.read_text(encoding="utf-8-sig")
imports = '''import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
'''
if "import android.webkit.WebView;" not in h:
    h = h.replace("import android.widget.Toast;\n", "import android.widget.Toast;\n" + imports, 1)
if "private WebView launcherWebView;" not in h:
    h = h.replace("    private FirebaseAnalytics mFirebaseAnalytics;", "    private FirebaseAnalytics mFirebaseAnalytics;\n    private WebView launcherWebView;", 1)
old_create = '''            setContentView(R.layout.launcher_home_activity);

            Log.d(TAG, "ContentView set");

            initFirebaseAnalytics();
            initViews();
            setupClickListeners();
            setupContentRibbons();'''
new_create = '''            setupWebLauncher();
            Log.d(TAG, "Horizontal HTML launcher loaded");

            initFirebaseAnalytics();
            setupContentRibbons();'''
if old_create not in h:
    raise SystemExit("HomeActivity onCreate block not found; refusing partial launcher replacement")
h = h.replace(old_create, new_create, 1)

methods = r'''
    private void setupWebLauncher() {
        launcherWebView = new WebView(this);
        launcherWebView.setBackgroundColor(android.graphics.Color.rgb(16, 21, 29));
        WebSettings webSettings = launcherWebView.getSettings();
        webSettings.setJavaScriptEnabled(true);
        webSettings.setDomStorageEnabled(false);
        webSettings.setAllowFileAccess(true); // local android_asset document only
        webSettings.setAllowContentAccess(false);
        webSettings.setAllowFileAccessFromFileURLs(false);
        webSettings.setAllowUniversalAccessFromFileURLs(false);
        webSettings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        launcherWebView.addJavascriptInterface(new LauncherBridge(), "UrbanoNative");
        launcherWebView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !request.getUrl().toString().startsWith("file:///android_asset/urbano_launcher.html");
            }
            @SuppressWarnings("deprecation")
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return !url.startsWith("file:///android_asset/urbano_launcher.html");
            }
            @Override
            public void onPageFinished(WebView view, String url) {
                updateLauncherNickname();
                updateLauncherServerStatus(null);
            }
        });
        setContentView(launcherWebView);
        launcherWebView.loadUrl("file:///android_asset/urbano_launcher.html");
    }

    private final class LauncherBridge {
        @JavascriptInterface public void openSettings() {
            runOnUiThread(() -> {
                trackButtonClick("html_launcher_profile");
                startActivity(new Intent(HomeActivity.this, SettingsActivity.class));
            });
        }
        @JavascriptInterface public void startGame() {
            runOnUiThread(HomeActivity.this::handlePlayButtonClick);
        }
        @JavascriptInterface public void openDiscord() {
            runOnUiThread(() -> openCommunityLink("html_launcher_community"));
        }
        @JavascriptInterface public void sendLogs() {
            runOnUiThread(() -> {
                trackButtonClick("html_launcher_send_logs");
                Intent intent = new Intent(HomeActivity.this, SettingsActivity.class);
                intent.putExtra("share_diagnostic_report", true);
                startActivity(intent);
            });
        }
    }

    private void openCommunityLink(String actionName) {
        try {
            trackButtonClick(actionName);
            Intent browserIntent = new Intent(Intent.ACTION_VIEW, Uri.parse("https://discord.gg/Uyda8hJrT"));
            if (browserIntent.resolveActivity(getPackageManager()) != null) startActivity(browserIntent);
            else Toast.makeText(this, "Nenhum aplicativo disponível para abrir o Discord.", Toast.LENGTH_LONG).show();
        } catch (Exception e) {
            Log.e(TAG, "Falha ao abrir o Discord", e);
            Toast.makeText(this, "Não foi possível abrir o convite do Discord.", Toast.LENGTH_LONG).show();
        }
    }

    private void updateLauncherNickname() {
        if (launcherWebView == null || isFinishing() || isDestroyed()) return;
        String nickname = readSavedNickname();
        if (nickname == null) nickname = "";
        String quoted = org.json.JSONObject.quote(nickname);
        launcherWebView.evaluateJavascript("window.setPlayerName && window.setPlayerName(" + quoted + ")", null);
    }

    private void updateLauncherServerStatus(com.brilliant.game.launcher.web.ServerStatusQuery.Result status) {
        if (launcherWebView == null || isFinishing() || isDestroyed()) return;
        String label = status == null ? "STATUS SA-MP: CONSULTANDO / INDISPONÍVEL" : "JOGADORES: " + status.players + "/" + status.maxPlayers;
        String quoted = org.json.JSONObject.quote(label);
        launcherWebView.evaluateJavascript("window.setServerStatus && window.setServerStatus(" + quoted + ")", null);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (launcherWebView != null) launcherWebView.postDelayed(this::updateLauncherNickname, 200);
    }
'''
if "private void setupWebLauncher()" not in h:
    anchor = "    private boolean isFromGameReturn() {"
    if anchor not in h: raise SystemExit("HomeActivity method insertion point missing")
    h = h.replace(anchor, methods + "\n" + anchor, 1)

# Publish the live UDP result to HTML as well as retaining the old list adapter update.
if "private void refreshServerStatus()" in h and "updateLauncherServerStatus(status);" not in h:
    old_status = '''                if (serversAdapter != null) serversAdapter.notifyDataSetChanged();
            });
        });
    }

'''
    if old_status not in h:
        raise SystemExit("Could not locate live server-status callback")
    h = h.replace(old_status, '''                if (serversAdapter != null) serversAdapter.notifyDataSetChanged();
                updateLauncherServerStatus(status);
            });
        });
    }

''', 1)

# Return from native nickname settings updates the player label without reloading the page.
if "@Override\n    protected void onResume()" not in h:
    raise SystemExit("Could not install nickname refresh hook")
# Safely destroy WebView when the launcher activity is destroyed.
if "launcherWebView.destroy();" not in h:
    old_destroy = '''            handler.removeCallbacksAndMessages(null);'''
    if old_destroy not in h: raise SystemExit("HomeActivity cleanup point missing")
    h = h.replace(old_destroy, '''            handler.removeCallbacksAndMessages(null);
            if (launcherWebView != null) {
                launcherWebView.stopLoading();
                launcherWebView.removeJavascriptInterface("UrbanoNative");
                launcherWebView.destroy();
                launcherWebView = null;
            }''', 1)
activity.write_text(h, encoding="utf-8")

# Make the HTML "send logs" button generate and open the existing diagnostic share sheet.
st_text = settings.read_text(encoding="utf-8-sig")
if "share_diagnostic_report" not in st_text:
    click = '''        crashReportButton.setOnClickListener(v -> createAndShareDiagnosticReport());'''
    if click not in st_text or "private void createAndShareDiagnosticReport()" not in st_text:
        raise SystemExit("The diagnostic report feature was not installed before the HTML launcher")
    st_text = st_text.replace(click, click + '''
        if (getIntent().getBooleanExtra("share_diagnostic_report", false)) {
            crashReportButton.post(() -> createAndShareDiagnosticReport());
            getIntent().removeExtra("share_diagnostic_report");
        }''', 1)
settings.write_text(st_text, encoding="utf-8")

# Lock only the launcher (not the game/settings) to horizontal orientation.
ET.register_namespace("android", ANDROID)
ET.register_namespace("tools", "http://schemas.android.com/tools")
tree = ET.parse(manifest)
manifest_root = tree.getroot()
found = False
for node in manifest_root.find("application").findall("activity"):
    if node.get(f"{{{ANDROID}}}name") == ".launcher.activities.HomeActivity":
        node.set(f"{{{ANDROID}}}screenOrientation", "landscape")
        found = True
        break
if not found:
    raise SystemExit("HomeActivity declaration not found in AndroidManifest")
tree.write(manifest, encoding="utf-8", xml_declaration=True)
print("Installed horizontal HTML launcher with native play, nickname, diagnostic sharing and Discord actions")
