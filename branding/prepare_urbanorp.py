#!/usr/bin/env python3
"""Apply UrbanoRP branding/package metadata to the sanitized source before CI build."""
from pathlib import Path
import base64
import json
import shutil
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project")
app = root / "app"
old = "com.brilliant.game"
new = "com.urbanorp.city"

# Keep the existing Java namespace (internal class/package references), but give
# the installed app its distinct UrbanoRP application ID.
gradle = app / "build.gradle"
g = gradle.read_text(encoding="utf-8")
g = g.replace('applicationId "com.brilliant.game"', f'applicationId "{new}"')
g = g.replace('versionCode 2001', 'versionCode 2010')
g = g.replace('versionCode 2002', 'versionCode 2010')
g = g.replace('versionCode 2003', 'versionCode 2010')
g = g.replace('versionCode 2004', 'versionCode 2010')
g = g.replace('versionCode 2005', 'versionCode 2010')
g = g.replace('versionCode 2006', 'versionCode 2010')
g = g.replace('versionCode 2007', 'versionCode 2010')
g = g.replace('versionCode 2008', 'versionCode 2010')
g = g.replace('versionCode 2009', 'versionCode 2010')
g = g.replace('versionName "2.0.1"', 'versionName "2.0.10"')
g = g.replace('versionName "2.0.2"', 'versionName "2.0.10"')
g = g.replace('versionName "2.0.3"', 'versionName "2.0.10"')
g = g.replace('versionName "2.0.4"', 'versionName "2.0.10"')
g = g.replace('versionName "2.0.5"', 'versionName "2.0.10"')
g = g.replace('versionName "2.0.6"', 'versionName "2.0.10"')
g = g.replace('versionName "2.0.7"', 'versionName "2.0.10"')
g = g.replace('versionName "2.0.8"', 'versionName "2.0.10"')
g = g.replace('versionName "2.0.9"', 'versionName "2.0.10"')
g = g.replace('UrbanoV2-${buildType}.apk', 'UrbanoCity-${buildType}.apk')
if f'applicationId "{new}"' not in g:
    raise SystemExit("Failed to set UrbanoRP applicationId")
signing = '''    signingConfigs {\n        urbanorpRelease {\n            storeFile file(System.getenv("URBANORP_KEYSTORE_PATH"))\n            storePassword System.getenv("URBANORP_KEYSTORE_PASSWORD")\n            keyAlias System.getenv("URBANORP_KEY_ALIAS")\n            keyPassword System.getenv("URBANORP_KEYSTORE_PASSWORD")\n            enableV1Signing false\n            enableV2Signing true\n        }\n    }\n\n'''
if 'urbanorpRelease {' not in g:
    g = g.replace('    buildTypes {\n', signing + '    buildTypes {\n', 1)
if 'signingConfig signingConfigs.urbanorpRelease' not in g:
    g = g.replace('        debug {\n', '        debug {\n            signingConfig signingConfigs.urbanorpRelease\n', 1)
if 'signingConfig signingConfigs.urbanorpRelease' not in g:
    raise SystemExit("Failed to configure persistent UrbanoRP signing")
gradle.write_text(g, encoding="utf-8")

# Keep app id and version visible in the source project's update metadata.

# The Firebase project config is a client config, not a signing credential.
# Select the UrbanoRP package for the existing client entry so the Google
# Services Gradle plugin can generate resources for this application ID.
gs = app / "google-services.json"
obj = json.loads(gs.read_text(encoding="utf-8"))
found = False
for client in obj.get("client", []):
    info = client.get("client_info", {}).get("android_client_info", {})
    if info.get("package_name") == old:
        info["package_name"] = new
        found = True
        break
if not found:
    raise SystemExit("Could not locate source Android client in google-services.json")
gs.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Update user-visible title and architecture label.
strings_path = app / "src/main/res/values/strings.xml"
tree = ET.parse(strings_path)
for node in tree.getroot().findall("string"):
    if node.attrib.get("name") == "app_name":
        node.text = "Urbano City"
    elif node.attrib.get("name") == "lildrug":
        node.text = "URBANORP (arm64-v8a)"
tree.write(strings_path, encoding="utf-8", xml_declaration=True)

# Update app-specific external storage paths, not Java package declarations.
path_files = [
    app / "src/main/cpp/multiplayer/main.h",
    app / "src/main/java/com/brilliant/game/launcher/activities/LoadApkActivity.java",
    app / "src/main/java/com/brilliant/game/launcher/activities/HomeActivity.java",
    app / "src/main/res/xml/provider_paths.xml",
]
for path in path_files:
    text = path.read_text(encoding="utf-8-sig")
    text = text.replace("/Android/data/" + old, "/Android/data/" + new)
    text = text.replace("Android/data/" + old, "Android/data/" + new)
    text = text.replace("/Android/" + old, "/Android/" + new)
    path.write_text(text, encoding="utf-8")

# Keep the instrumentation assertion aligned with the new installed package.
test = app / "src/androidTest/java/com/brilliant/game/ExampleInstrumentedTest.java"
if test.exists():
    t = test.read_text(encoding="utf-8-sig").replace(f'assertEquals("{old}", appContext.getPackageName())', f'assertEquals("{new}", appContext.getPackageName())')
    test.write_text(t, encoding="utf-8")

# Copy the supplied Urbano City logo into launcher/app icon resources.
icons = Path("branding/icons")
def materialize_icon(name: str) -> Path:
    encoded = icons / (name + ".b64")
    png = icons / name
    if encoded.exists():
        png.write_bytes(base64.b64decode(encoded.read_text(encoding="ascii")))
    if not png.exists():
        raise SystemExit(f"Missing logo asset: {name}")
    return png

for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
    target = app / f"src/main/res/mipmap-{density}-v4"
    target.mkdir(parents=True, exist_ok=True)
    icon = materialize_icon(f"{density}-ic_launcher.png")
    shutil.copyfile(icon, target / "ic_launcher.png")
    shutil.copyfile(icon, target / "ic_launcher_round.png")
    fg = materialize_icon(f"{density}-ic_launcher_foreground.png")
    shutil.copyfile(fg, target / "ic_launcher_foreground.png")

play = materialize_icon("ic_launcher-playstore.png")
shutil.copyfile(play, app / "src/main/ic_launcher-playstore.png")
drawable = app / "src/main/res/drawable"
drawable.mkdir(parents=True, exist_ok=True)
shutil.copyfile(materialize_icon("xxxhdpi-ic_launcher.png"), drawable / "ic_launcher.png")

# Adaptive icon with a black background and the user-provided white wordmark.
for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
    path = app / "src/main/res/mipmap-anydpi-v26" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('''<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@android:color/black" />\n    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n</adaptive-icon>\n''', encoding="utf-8")

print(f"Prepared Urbano City / {new} / version 2.0.10-beta using provided logo; validate v2 for minSdk 26 and v1 separately for API 23 compatibility")
