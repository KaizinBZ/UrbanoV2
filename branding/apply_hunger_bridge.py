from pathlib import Path
import sys
root = Path(sys.argv[1])

def edit(rel, old, new):
    p = root / rel
    s = p.read_text(encoding='utf-8')
    if new in s:
        return
    if old not in s:
        raise SystemExit(f'Expected integration anchor missing: {rel}: {old[:80]!r}')
    p.write_text(s.replace(old, new, 1), encoding='utf-8')

hud_h = 'app/src/main/cpp/multiplayer/java/Hud.h'
edit(hud_h, '    static void UpdateHudInfo();\n', '    static void UpdateHudInfo();\n    static void SetHunger(int value);\n')
hud_cpp = 'app/src/main/cpp/multiplayer/java/Hud.cpp'
edit(hud_cpp, 'static jmethodID jUpdateHudInfo = nullptr;\n', 'static jmethodID jUpdateHudInfo = nullptr;\nstatic jmethodID jUpdateHunger = nullptr;\n')
edit(hud_cpp, 'jUpdateHudInfo = env->GetMethodID(env->GetObjectClass(thiz), "UpdateHudInfo", "(II)V");\n', 'jUpdateHudInfo = env->GetMethodID(env->GetObjectClass(thiz), "UpdateHudInfo", "(II)V");\njUpdateHunger = env->GetMethodID(env->GetObjectClass(thiz), "UpdateHunger", "(I)V");\n')
anchor='void CHud::UpdateAmmo() {'
method='''void CHud::SetHunger(int value) {\n    if (value < 0) value = 0;\n    if (value > 100) value = 100;\n    JNIEnv* env = CJavaWrapper::GetEnv();\n    if (!env || !jUpdateHunger || !thiz) return;\n    env->CallVoidMethod(thiz, jUpdateHunger, value);\n}\n\n'''
edit(hud_cpp, anchor, method+anchor)
netrpc = 'app/src/main/cpp/multiplayer/net/netrpc.cpp'
edit(netrpc, '#include "../settings.h"\n', '#include "../settings.h"\n#include "../java/Hud.h"\n#include <cstring>\n')
old='''\t\tLog::addParameter("szMsg", szMsg);\n\t\t        if (pUI) pUI->chat()->addClientMessage(Encoding::cp2utf(szMsg), UI::fixcolor(dwColor));\t}\n}\n'''
new='''\t\tLog::addParameter("szMsg", szMsg);\n        static const char hungerPrefix[] = "#SUNRISE_HUNGER:";\n        const size_t hungerPrefixLength = sizeof(hungerPrefix) - 1;\n        if (dwStrLen >= hungerPrefixLength &&\n            memcmp(szMsg, hungerPrefix, hungerPrefixLength) == 0)\n        {\n            int hunger = 0;\n            const uint32_t valueLength = dwStrLen - hungerPrefixLength;\n            bool valid = valueLength >= 1 && valueLength <= 3;\n            for (uint32_t i = hungerPrefixLength; valid && i < dwStrLen; ++i)\n            {\n                if (szMsg[i] < '0' || szMsg[i] > '9') { valid = false; break; }\n                hunger = hunger * 10 + (szMsg[i] - '0');\n            }\n            if (hunger > 100) valid = false;\n            if (valid) CHud::SetHunger(hunger);\n            return; // Reserved GM-to-HUD packet; never expose it as chat.\n        }\n        if (pUI) pUI->chat()->addClientMessage(Encoding::cp2utf(szMsg), UI::fixcolor(dwColor));\n    }\n}\n'''
edit(netrpc, old, new)
hud_java = 'app/src/main/java/com/brilliant/game/ui/hud/Hud.java'
p = root / hud_java
s = p.read_text(encoding='utf-8')
# Do not seed an unverified 100% before the server sends hunger.
s=s.replace('''        if (eatText != null) {\n            eatText.setText("100%");\n        }\n''', '''        if (eatText != null) eatText.setText("--");\n        if (hudEatPb != null) hudEatPb.setProgress(0);\n        if (hudEatText != null) hudEatText.setText("--");\n''')
s=s.replace('''            if (eatText != null) {\n                eatText.setText("100%");\n            }\n''','')
s=s.replace('            if (hudEatPb != null) hudEatPb.setProgress(100);\n            if (hudEatText != null) hudEatText.setText("100");\n','')
if 'public void UpdateHunger(int hunger)' not in s:
    anchor='    public void UpdateAmmo(int weaponid, int ammo, int ammoclip) {'
    method='''    public void UpdateHunger(int hunger) {\n        final int value = Math.max(0, Math.min(100, hunger));\n        activity.runOnUiThread(() -> {\n            if (eatText != null) eatText.setText(value + "%");\n            if (hudEatPb != null) hudEatPb.setProgress(value);\n            if (hudEatText != null) hudEatText.setText(Integer.toString(value));\n        });\n    }\n\n'''
    if anchor not in s: raise SystemExit('Missing UpdateAmmo anchor in HUD')
    s=s.replace(anchor, method+anchor,1)
p.write_text(s,encoding='utf-8')
# Invert only the control's side; preserve its dimensions and 2dp gap.
layout_script=root/'branding/apply_sunrise_next.py'
s=layout_script.read_text(encoding='utf-8')
s=s.replace('web.set(attr(APP, "layout_constraintStart_toEndOf"), "@id/action_buttons_container")','web.set(attr(APP, "layout_constraintEnd_toStartOf"), "@id/action_buttons_container")')
s=s.replace('web.set(attr(ANDROID, "layout_marginStart"), "2dp")','web.set(attr(ANDROID, "layout_marginEnd"), "2dp")')
if 'layout_constraintEnd_toStartOf' not in s or 'layout_marginEnd"), "2dp"' not in s:
    raise SystemExit('Could not invert chat toggle placement while retaining 2dp spacing')
layout_script.write_text(s,encoding='utf-8')
# Stop at build/artifact; no public release.
workflow=root/'.github/workflows/android.yml'
s=workflow.read_text(encoding='utf-8')
s=s.replace('versionCode\\s+)\\d+','versionCode\\s+)2022') if False else s
s=s.replace('\\g<1>2021', '\\g<1>2022')
s=s.replace('"2.0.21"', '"2.0.22-hunger"')
s=s.replace("versionCode='2021' versionName='2.0.21-beta'", "versionCode='2022' versionName='2.0.22-hunger-beta'")
s=s.replace('name: SunRise-signed-2.0.21', 'name: SunRise-signed-2.0.22-hunger')
s=s.replace('retention-days: 30', 'retention-days: 30')
# Remove the publication command safely while preserving the step as a no-op.
marker='      - name: Publish public SunRise beta release\n'
if marker in s:
    start=s.index(marker)
    # step extends to end of workflow; replace with explicit disabled publishing step
    s=s[:start]+'''      - name: Public release disabled for this user-requested candidate\n        if: false\n        run: echo "Artifact-only build; no public release."\n'''
# Add the explicit application script after the last branding/source mutation and before SDK build.
anchor='      - name: Set up Java 17\n'
step='      - name: Apply server-fed hunger HUD and invert chat toggle side\n        run: python3 branding/apply_hunger_bridge.py project\n'
if step not in s:
    if anchor not in s: raise SystemExit('Missing workflow build anchor')
    s=s.replace(anchor,step+anchor,1)
workflow.write_text(s,encoding='utf-8')
