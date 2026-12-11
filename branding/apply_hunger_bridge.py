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
old='\t\tLog::addParameter(\"szMsg\", szMsg);'
new='''\t\tLog::addParameter(\"szMsg\", szMsg);
        static const char hungerPrefix[] = \"#SUNRISE_HUNGER:\";
        const size_t hungerPrefixLength = sizeof(hungerPrefix) - 1;
        if (dwStrLen >= hungerPrefixLength &&
            memcmp(szMsg, hungerPrefix, hungerPrefixLength) == 0)
        {
            int hunger = 0;
            const uint32_t valueLength = dwStrLen - hungerPrefixLength;
            bool valid = valueLength >= 1 && valueLength <= 3;
            for (uint32_t i = hungerPrefixLength; valid && i < dwStrLen; ++i)
            {
                if (szMsg[i] < \'0\' || szMsg[i] > \'9\') { valid = false; break; }
                hunger = hunger * 10 + (szMsg[i] - \'0\');
            }
            if (hunger > 100) valid = false;
            if (valid) CHud::SetHunger(hunger);
            return;
        }'''

edit(netrpc, old, new)
hud_java = 'app/src/main/java/com/brilliant/game/ui/hud/Hud.java'
p = root / hud_java
s = p.read_text(encoding='utf-8')
# Deliver the validated server value to the combined Sunrise HUD, which owns the hunger ring.
if 'public void UpdateHunger(int hunger)' not in s:
    anchor='    public void UpdateAmmo(int weaponid, int ammo, int ammoclip) {'
    java_method='''    public void UpdateHunger(int hunger) {
        final int value = Math.max(0, Math.min(100, hunger));
        activity.runOnUiThread(() -> {
            if (sunriseHudStatus != null) sunriseHudStatus.setHunger(value);
        });
    }

'''
    if anchor not in s: raise SystemExit('Missing UpdateAmmo anchor in HUD')
    s=s.replace(anchor, java_method+anchor,1)
p.write_text(s,encoding='utf-8')
status = root / 'app/src/main/java/com/brilliant/game/ui/hud/SunriseHudStatusView.java'
text = status.read_text(encoding='utf-8')
if 'public void setHunger(int hunger)' not in text:
    anchor = '    private int clamp(int value) { return Math.max(0, Math.min(100, value)); }'
    method = '''    public void setHunger(int hunger) {
        int nextHunger = clamp(hunger);
        if (values[2] == nextHunger) return;
        values[2] = nextHunger;
        updateDescription();
        invalidate();
    }

'''
    if anchor not in text: raise SystemExit('Missing SunriseHudStatusView clamp anchor')
    status.write_text(text.replace(anchor, method + anchor, 1), encoding='utf-8')


