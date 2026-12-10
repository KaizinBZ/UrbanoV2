#!/usr/bin/env python3
from pathlib import Path
import re, sys
root=Path(sys.argv[1]).resolve()

def replace(path, old, new, count=0):
 p=root/path; s=p.read_text(encoding='utf-8');
 if old not in s: raise SystemExit(f'Expected source text missing in {path}: {old[:80]!r}')
 s=s.replace(old,new,count); p.write_text(s,encoding='utf-8')

# Dedicated package identity while preserving Java namespace/JNI symbols from upstream source.
# Dedicated package identity; upstream Gradle source varies in quote style.
app_gradle = root/'app/build.gradle'
app_text = app_gradle.read_text(encoding='utf-8')
app_text, n = re.subn(r'applicationId\s+[\"\']com\.nexion\.online[\"\']', 'applicationId "com.kaizinbz.fivemcachetest"', app_text)
if n != 1: raise SystemExit(f'Expected one source applicationId, found {n}')
app_gradle.write_text(app_text, encoding='utf-8')
# Remove optional Firebase/Google Services integration from all Gradle files. Source
# revisions vary in quote style and whitespace; avoid relying on exact snippets.
def strip_optional_google_plugins():
    for rel in ('app/build.gradle', 'build.gradle', 'settings.gradle', 'settings.gradle.kts'):
        p = root / rel
        if not p.is_file():
            continue
        text = p.read_text(encoding='utf-8')
        text = re.sub(r'(?m)^\s*id\s*\(?\s*[\'\"]com\.google\.(?:gms\.google-services|firebase\.crashlytics)[\'\"][^\n]*\n', '', text)
        text = re.sub(r'(?m)^\s*apply\s+plugin\s*:\s*[\'\"]com\.google\.(?:gms\.google-services|firebase\.crashlytics)[\'\"][^\n]*\n?', '', text)
        text = re.sub(r'(?m)^\s*classpath\s*\(?\s*[\'\"]com\.google\.(?:gms:google-services|firebase:firebase-crashlytics-gradle)[^\'\"]*[\'\"][^\n]*\n?', '', text)
        text = re.sub(r'(?m)^\s*(?:implementation|api|compileOnly|runtimeOnly)\s*\(?\s*(?:platform\s*\(\s*)?[\'\"]com\.google\.firebase:[^\'\"]+[\'\"]\s*\)?[^\n]*\n?', '', text)
        m = re.search(r'(?m)^\s*(?:firebaseCrashlytics|fabricCrashlytics)\s*\{', text)
        if m:
            opening = text.find('{', m.start()); depth = 0; closing = None
            for i in range(opening, len(text)):
                if text[i] == '{': depth += 1
                elif text[i] == '}':
                    depth -= 1
                    if depth == 0:
                        closing = i + 1; break
            if closing is not None:
                text = text[:m.start()] + text[closing:]
        p.write_text(text, encoding='utf-8')
    for rel in ('app/build.gradle', 'build.gradle', 'settings.gradle', 'settings.gradle.kts'):
        p = root / rel
        if p.is_file():
            t = p.read_text(encoding='utf-8')
            if re.search(r'(?m)^\s*(?:id\s*\(?|apply\s+plugin\s*:|classpath\s*\(?)\s*[\'\"]com\.google\.(?:gms\.google-services|firebase\.crashlytics|gms:google-services|firebase:firebase-crashlytics-gradle)', t):
                raise SystemExit(f'Google/Firebase plugin remained in {rel}')
strip_optional_google_plugins()
# Ensure source-specific signing material/config is not used or shipped.
(root/'app/keys/keystore').unlink(missing_ok=True)
(root/'app/google-services.json').unlink(missing_ok=True)
# App-facing label and remote cache URL, no third-party Nexion endpoints.
replace('app/src/main/res/values/strings.xml','<string name="app_name">Nexion Online</string>','<string name="app_name">FiveM Cache Test</string>')
# Cache fix logic is applied after preparing source files.
api='app/src/main/java/com/lurion/launcher/api/Api.java'
s=(root/api).read_text(encoding='utf-8')
s=re.sub(r'    private static final String BASE_URL = .*?;\n    private static final String DATA_TEST_URL = .*?;\n', '    private static final String BASE_URL = "https://127.0.0.1";\n    private static final String DATA_TEST_URL = BASE_URL;\n', s)
s=re.sub(r'    public static final String GAME_CACHE_ZIP =\s*.*?;\n', '    public static final String GAME_CACHE_ZIP = "https://www.dropbox.com/scl/fi/gqsqyvwnl684x4zx8flqc/files.zip?rlkey=0wuibfcuy79klqoxlqyu9vvds&st=z98spfh0&dl=1";\n', s, flags=re.S)
s=s.replace('/Android/data/com.nexion.online/files','/Android/data/com.kaizinbz.fivemcachetest/files')
s=s.replace('https://t.me/priderussiacrmp','https://example.invalid').replace('https://vk.com/priderussiacrmp','https://example.invalid').replace('https://discord.gg/gkuGnj7Ssc','https://example.invalid').replace('https://www.instagram.com/nexion.online?igsh=MTI3MjVjcDIxOHJtNA==','https://example.invalid').replace('https://www.youtube.com/@nexiononline.oficial','https://example.invalid')
s=s.replace('https://updates.nexionoficial.online/launcher_update.json','https://127.0.0.1/disabled.json')
(root/api).write_text(s,encoding='utf-8')
# Redirect default native connection and settings to the user-authorized test destination.
p=root/'app/src/main/cpp/samp/main.cpp'; s=p.read_text(); s=s.replace('"132.243.253.240", 2467','"179.198.105.167", 7101')
# Remove external Crashlytics telemetry calls (header is an inert local declaration only).
s=re.sub(r'firebase::crashlytics::(?:SetUserId|Initialize|SetCustomKey|Log)\s*\([^;]*\);','',s,flags=re.S); p.write_text(s)
p=root/'app/src/main/cpp/samp/settings.cpp'; s=p.read_text().replace('132.243.253.240','179.198.105.167').replace('2467','7101'); p.write_text(s)
# Keep native DATA overrides aligned with the lowercase DATA files actually shipped in the cache.
hooks = root/'app/src/main/cpp/samp/game/hooks.cpp'
hooks_text = hooks.read_text(encoding='utf-8')
# Drop legacy redirects for absent SAMP-only/optional cache files; leave the hook's
# original g_pszStorage+r1 path as the fallback instead of targeting nonexistent files.
for target in ('SAMP/main.scm', 'SAMP/script.img', 'data/fonts.dat', 'data/pedstats.dat', 'data/popcycle.dat'):
    pattern = re.compile(r'(?m)^\s*if\s*\([^\n]*\)\s*\{\n\s*sprintf\(path, "\%s' + re.escape(target) + r'", g_pszStorage\);\n(?:\s*FLog\([^\n]*\);\n)?\s*\}')
    hooks_text, removed = pattern.subn('', hooks_text)
    if removed != 1: raise SystemExit(f'Expected one obsolete redirect for {target}, got {removed}')
# Keep the existing timecycle redirect, but match the cache's case/path exactly.
if hooks_text.count('sprintf(path, "%sdata/timecyc.dat", g_pszStorage);') != 1:
    raise SystemExit('Expected one timecycle redirect')
hooks_text = hooks_text.replace('sprintf(path, "%sdata/timecyc.dat", g_pszStorage);', 'sprintf(path, "%sDATA/timecyc.dat", g_pszStorage);')
redirects = {
    'sprintf(path, "%sSAMP/peds.ide", g_pszStorage);': 'sprintf(path, "%sDATA/peds.ide", g_pszStorage);',
    'sprintf(path, "%sSAMP/vehicles.ide", g_pszStorage);': 'sprintf(path, "%sDATA/vehicles.ide", g_pszStorage);',
    'sprintf(path, "%sSAMP/gta.dat", g_pszStorage);': 'sprintf(path, "%sDATA/gta.dat", g_pszStorage);',
    'sprintf(path, "%sSAMP/handling.cfg", g_pszStorage);': 'sprintf(path, "%sDATA/handling.cfg", g_pszStorage);',
    'sprintf(path, "%sSAMP/weapon.dat", g_pszStorage);': 'sprintf(path, "%sDATA/weapon.dat", g_pszStorage);',
}
for old, new in redirects.items():
    if hooks_text.count(old) != 1: raise SystemExit(f'Expected one native redirect: {old}')
    hooks_text = hooks_text.replace(old, new)
for rel in ('DATA/gta.dat', 'DATA/peds.ide', 'DATA/vehicles.ide', 'DATA/handling.cfg', 'DATA/weapon.dat'):
    if f'\"%s{rel}\"' not in hooks_text: raise SystemExit(f'Cache redirect not applied: {rel}')
if re.search(r'sprintf\(path, \"%sSAMP/', hooks_text): raise SystemExit('Obsolete absent SAMP redirect remains')
# Bump only the test app version; package id and signing configuration remain unchanged.
gradle = root/'app/build.gradle'
gradle_text = gradle.read_text(encoding='utf-8')
gradle_text, count_code = re.subn(r'(?m)^(\s*versionCode\s+)106\s*$', r'\g<1>108', gradle_text)
gradle_text, count_name = re.subn(r'(?m)^(\s*versionName\s+)[\"\']build_1\.0\.1[\"\']\s*$', r'\g<1>"build_1.0.3"', gradle_text)
if count_code != 1 or count_name != 1: raise SystemExit(f'Expected versionCode 106/versionName build_1.0.1 once (got {count_code}/{count_name})')
hooks.write_text(hooks_text, encoding='utf-8')
gradle.write_text(gradle_text, encoding='utf-8')

# Hard-coded native external-storage paths follow this independently installable app id.
for rel in ['app/src/main/cpp/samp/main.h','app/src/main/cpp/samp/game/hooks.cpp']:
 p=root/rel; p.write_text(p.read_text().replace('com.nexion.online','com.kaizinbz.fivemcachetest'))
# Avoid Firebase init/analytics in app lifecycle, retain empty Application subclass.
p=root/'app/src/main/java/com/lurion/launcher/util/MyApplication.java'
p.write_text('package com.nexion.launcher.util;\n\npublic class MyApplication extends android.app.Application {\n    @Override public void onCreate() { super.onCreate(); }\n}\n')
p=root/'app/src/main/java/com/lurion/rp/SAMP.java'; s=p.read_text(); s=re.sub(r'import com\.google\.firebase\.crashlytics\.FirebaseCrashlytics;\n','',s); s=re.sub(r'\s*FirebaseCrashlytics\.getInstance\(\)\.setCrashlyticsCollectionEnabled\(false\);','',s); p.write_text(s)

# Fix cache extraction path, completion reporting and repeat-download behavior.
install = root/'app/src/main/java/com/lurion/launcher/activity/InstallActivity.java'
t = install.read_text(encoding='utf-8')
t = t.replace("""        String url = Api.GAME_CACHE_ZIP;
        updateInstallProgress("Atualizando arquivos", "cache.zip", 0, 0, 0);
        createDownloadTask(url, folder.getPath()).start();

        updateNotification("Baixando jogo", "Iniciando download...", 0, 100, true);""", """        if (isCacheValid()) { isDownloadInProgress = false; finishInstallSuccess(0L); return; }
        File zip = new File(folder, "cache.zip");
        if (zip.isFile() && zip.length() > 0 && isArchiveUsable(zip)) { UnZipCache(); return; }
        if (zip.exists()) zip.delete();
        String url = Api.GAME_CACHE_ZIP;
        updateInstallProgress("Atualizando arquivos", "cache.zip", 0, 0, 0);
        createDownloadTask(url, folder.getPath()).start();
        updateNotification("Baixando jogo", "Iniciando download...", 0, 100, true);""")
t = t.replace("""                File extractedDir = new File(Api.GAME_INSTALL_PATH);
                if (!extractedDir.exists() || !extractedDir.isDirectory()) {
                    throw new Exception("Os arquivos não foram extraídos corretamente");
                }""", """                if (!isCacheValid()) throw new Exception("Cache incompleto: DATA/gta.dat ou texdb/imglistv2.dat ausente");""")
t = t.replace("""                    updateNotification("Sucesso", "Extração concluída", 100, 100, false);
                    afterDownload();""", """                    updateNotification("Sucesso", "Extração concluída", 100, 100, false);
                    finishInstallSuccess(extractedTotalBytes);""")
t = t.replace("""                    updateNotification("Erro", "Erro na extração", 0, 100, false);
                    returnToMainActivity();""", """                    updateNotification("Erro", "Cache inválido; tente novamente", 0, 100, false);
                    isDownloadInProgress = false;
                    setResult(RESULT_CANCELED);
                    returnToMainActivity();""")
marker = '    private long extractZipWithProgress(File zipFile, File outputDir) throws Exception {'
helpers = """    private boolean isCacheValid() {
        File gta = new File(Api.GAME_CACHE_PATH, "DATA/gta.dat");
        File tex = new File(Api.GAME_CACHE_PATH, "texdb/imglistv2.dat");
        return gta.isFile() && gta.length() > 0 && tex.isFile() && tex.length() > 0;
    }
    private boolean isArchiveUsable(File zip) {
        try (ZipFile z = new ZipFile(zip)) {
            return z.getEntry("files/DATA/gta.dat") != null && z.getEntry("files/texdb/imglistv2.dat") != null;
        } catch (Exception e) { return false; }
    }
    private void finishInstallSuccess(long bytes) {
        createFteamFile(Api.GAME_CACHE_PATH); createVersionFile(Api.GAME_CACHE_PATH);
        showCompletionNotification(); safeShowToast("Jogo instalado com sucesso!");
        mainHandler.postDelayed(() -> { setResult(RESULT_OK); returnToMainActivity(); }, 1000);
    }
"""
if marker not in t: raise SystemExit('extract marker absent')
t=t.replace(marker,helpers+marker)
t=t.replace('                String entryName = entry.getName();', '                String entryName = entry.getName();\n                if (entryName.equals("files/")) continue;\n                if (entryName.startsWith("files/")) entryName = entryName.substring(6);')
install.write_text(t,encoding='utf-8')
p = root/'app/src/main/java/com/lurion/launcher/activity/MainActivity.java'
t = p.read_text(encoding='utf-8')
a=t.index('    private boolean IsGameInstalled() {')
b=t.index('\n    private boolean checkFteamFile',a)
t=t[:a]+"""    private boolean IsGameInstalled() {
        File gta = new File(Api.GAME_CACHE_PATH, "DATA/gta.dat");
        File tex = new File(Api.GAME_TEXDB_PATH, "imglistv2.dat");
        return gta.isFile() && gta.length() > 0 && tex.isFile() && tex.length() > 0;
    }
"""+t[b:]
p.write_text(t,encoding='utf-8')

#!/usr/bin/env python3
"""Patch isolated FiveM source to export a safe startup diagnostic via Android Sharesheet."""
from pathlib import Path
import re, sys
root = Path(sys.argv[1]).resolve()

main = root / 'app/src/main/java/com/lurion/launcher/activity/MainActivity.java'
s = main.read_text(encoding='utf-8')
imports = [
    ('import android.content.ClipData;\n', 'import android.content.Intent;\n'),
    ('import android.content.res.ColorStateList;\n', 'import android.content.ClipData;\n'),
    ('import androidx.constraintlayout.widget.ConstraintLayout;\n', 'import androidx.appcompat.app.AppCompatActivity;\n'),
    ('import java.io.RandomAccessFile;\n', 'import java.io.InputStream;\n'),
]
for line, anchor in imports:
    if line not in s:
        if anchor not in s:
            raise SystemExit(f'Missing import anchor: {anchor.strip()}')
        s = s.replace(anchor, anchor + line, 1)

anchor = '        setContentView(R.layout.activity_main);'
if s.count(anchor) != 1:
    raise SystemExit('MainActivity content view insertion point changed')
s = s.replace(anchor, anchor + '\n        addDiagnosticsButton();', 1)

methods = r'''
    private int diagnosticsDp(float value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private void addDiagnosticsButton() {
        ConstraintLayout root = findViewById(R.id.main_activity_root);
        if (root == null) return;
        AppCompatButton button = new AppCompatButton(this);
        button.setId(View.generateViewId());
        button.setText("ENVIAR LOGS");
        button.setTextColor(android.graphics.Color.WHITE);
        button.setTextSize(11.0f);
        button.setAllCaps(false);
        button.setBackgroundTintList(ColorStateList.valueOf(0xD9212121));
        button.setElevation(diagnosticsDp(4));
        ConstraintLayout.LayoutParams params = new ConstraintLayout.LayoutParams(
                diagnosticsDp(132), diagnosticsDp(42));
        params.topToTop = ConstraintLayout.LayoutParams.PARENT_ID;
        params.endToEnd = ConstraintLayout.LayoutParams.PARENT_ID;
        params.setMargins(0, diagnosticsDp(14), diagnosticsDp(16), 0);
        root.addView(button, params);
        button.setOnClickListener(v -> shareDiagnosticLog());
    }

    private void shareDiagnosticLog() {
        File report = new File(getCacheDir(), "fivem-diagnostico.txt");
        File nativeLog = new File(Api.GAME_CACHE_PATH, "samp_log.txt");
        StringBuilder header = new StringBuilder();
        header.append("Diagnóstico FiveM Cache Test\n")
                .append("Android: ").append(Build.VERSION.RELEASE)
                .append(" (API ").append(Build.VERSION.SDK_INT).append(")\n")
                .append("Dispositivo: ").append(Build.MANUFACTURER).append(' ').append(Build.MODEL).append("\n");
        try {
            header.append("Versão do app: ")
                    .append(getPackageManager().getPackageInfo(getPackageName(), 0).versionName)
                    .append("\n");
        } catch (Exception ignored) { header.append("Versão do app: desconhecida\n"); }
        header.append("\n--- Verificação dos arquivos principais do cache ---\n");
        String[] paths = { "DATA/gta.dat", "DATA/peds.ide", "DATA/vehicles.ide",
                "DATA/handling.cfg", "DATA/weapon.dat", "DATA/timecyc.dat",
                "texdb/imglistv2.dat", "texdb/BASE_01.img" };
        for (String path : paths) {
            File file = new File(Api.GAME_CACHE_PATH, path);
            header.append(path).append(": ")
                    .append(file.isFile() ? "OK, " + file.length() + " bytes" : "AUSENTE")
                    .append('\n');
        }
        header.append("\n--- Log nativo (samp_log.txt; últimas 2 MB) ---\n");
        try (FileOutputStream output = new FileOutputStream(report, false)) {
            output.write(header.toString().getBytes(StandardCharsets.UTF_8));
            if (nativeLog.isFile() && nativeLog.canRead()) {
                try (RandomAccessFile input = new RandomAccessFile(nativeLog, "r")) {
                    long length = input.length();
                    long start = Math.max(0L, length - 2L * 1024L * 1024L);
                    if (start > 0) output.write("[Início do arquivo omitido]\n".getBytes(StandardCharsets.UTF_8));
                    input.seek(start);
                    byte[] buffer = new byte[8192];
                    int count;
                    while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
                }
            } else {
                output.write("O log nativo não foi criado ou não está acessível.\n"
                        .getBytes(StandardCharsets.UTF_8));
            }
        } catch (Exception e) {
            Toast.makeText(this, "Não consegui preparar os logs: " + e.getMessage(), Toast.LENGTH_LONG).show();
            return;
        }
        try {
            Uri uri = FileProvider.getUriForFile(this, getPackageName() + ".provider", report);
            Intent share = new Intent(Intent.ACTION_SEND);
            share.setType("text/plain");
            share.putExtra(Intent.EXTRA_SUBJECT, "Log de diagnóstico FiveM");
            share.putExtra(Intent.EXTRA_STREAM, uri);
            share.setClipData(ClipData.newUri(getContentResolver(), "diagnostico", uri));
            share.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            startActivity(Intent.createChooser(share, "Enviar logs"));
        } catch (Exception e) {
            Toast.makeText(this, "Não consegui abrir o envio dos logs: " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }
'''
insert = '    private boolean IsGameInstalled() {'
if s.count(insert) != 1:
    raise SystemExit('MainActivity method insertion point changed')
s = s.replace(insert, methods + '\n' + insert, 1)
main.write_text(s, encoding='utf-8')

#!/usr/bin/env python3
from pathlib import Path
import sys
root = Path(sys.argv[1]).resolve()
war = root / 'app/src/main/java/com/wardrumstudios/utils/WarMedia.java'
s = war.read_text(encoding='utf-8')
needle = '        this.baseDirectory = GetGameBaseDirectory();'
if s.count(needle) != 1:
    raise SystemExit('WarMedia baseDirectory anchor changed')
s = s.replace(needle, needle + '\n        installEnglishTextTable();', 1)
method = r'''
    private void installEnglishTextTable() {
        if (baseDirectory == null || baseDirectory.isEmpty()) return;
        File directory = new File(baseDirectory, "TEXT");
        File target = new File(directory, "AMERICAN.GXT");
        if (target.isFile() && target.length() == 1339424L) return;
        if (!directory.isDirectory() && !directory.mkdirs()) {
            android.util.Log.e("FiveMStartup", "Cannot create TEXT directory: " + directory);
            return;
        }
        File temporary = new File(directory, "AMERICAN.GXT.tmp");
        try (InputStream input = getAssets().open("Text/american.gxt");
             FileOutputStream output = new FileOutputStream(temporary, false)) {
            byte[] buffer = new byte[64 * 1024];
            int count;
            while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
            output.flush();
            if (temporary.length() != 1339424L) throw new IOException("English text asset size mismatch");
            if (target.exists() && !target.delete()) throw new IOException("Cannot replace old text table");
            if (!temporary.renameTo(target)) throw new IOException("Cannot publish English text table");
            android.util.Log.i("FiveMStartup", "Installed TEXT/AMERICAN.GXT (" + target.length() + " bytes)");
        } catch (Exception e) {
            if (temporary.exists()) temporary.delete();
            android.util.Log.e("FiveMStartup", "Unable to install TEXT/AMERICAN.GXT", e);
        }
    }
'''
anchor = '    /**\n     * Instala os assets nativos usados pelo radar:'
if s.count(anchor) != 1:
    raise SystemExit('WarMedia insertion anchor changed')
s = s.replace(anchor, method + '\n' + anchor, 1)
war.write_text(s, encoding='utf-8')
