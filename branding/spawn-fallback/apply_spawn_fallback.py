#!/usr/bin/env python3
"""Add a safe standard-SA-MP spawn fallback for servers without custom spawn UI."""
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')


def patch(rel, replacements):
    path = ROOT / rel
    text = path.read_text(encoding='utf-8-sig')
    original = text
    for old, new in replacements:
        if new in text:
            continue
        if old not in text:
            raise SystemExit(f'Missing patch anchor in {rel}: {old[:100]!r}')
        text = text.replace(old, new, 1)
    if text != original:
        path.write_text(text, encoding='utf-8')
        print(f'patched {rel}')
    else:
        print(f'already patched {rel}')


patch('app/src/main/java/com/brilliant/game/core/Samp.java', [
    ('    private Handler mHandler = new Handler();\n',
     '    private Handler mHandler = new Handler();\n'
     '    private android.widget.Button mFallbackSpawnButton;\n'
     '    private Runnable mFallbackSpawnRunnable;\n'),
    ('    public native void sendSpawnClick(int id);\n',
     '    public native void sendSpawnClick(int id);\n'
     '    private native void sendFallbackSpawnRequest();\n'),
    ('    public void showDialog(int dialogId, int dialogTypeId, byte[] bArr, byte[] bArr2, byte[] bArr3, byte[] bArr4) {\n',
     '    public void showDialog(int dialogId, int dialogTypeId, byte[] bArr, byte[] bArr2, byte[] bArr3, byte[] bArr4) {\n'
     '        hideFallbackSpawn();\n'),
    ('    public void ShowSpawn(int home, int fraction) { runOnUiThread(() -> { mSpawnSelector.show(home != 0, fraction != 0); });}\n'
     '    public void HideSpawn() { runOnUiThread(() -> { mSpawnSelector.hide();});}\n',
     '    public void ShowSpawn(int home, int fraction) { runOnUiThread(() -> { hideFallbackSpawn(); mSpawnSelector.show(home != 0, fraction != 0); });}\n'
     '    public void HideSpawn() { runOnUiThread(() -> { hideFallbackSpawn(); mSpawnSelector.hide();});}\n'
     '\n'
     '    private int spawnButtonDp(int value) {\n'
     '        return Math.round(value * getResources().getDisplayMetrics().density);\n'
     '    }\n'
     '\n'
     '    private void ensureFallbackSpawnButton() {\n'
     '        if (mFallbackSpawnButton != null || mBackUILayout == null) return;\n'
     '        android.widget.Button button = new android.widget.Button(this);\n'
     '        button.setText("ENTRAR NO JOGO");\n'
     '        button.setTextColor(android.graphics.Color.WHITE);\n'
     '        button.setTextSize(15.0f);\n'
     '        button.setAllCaps(false);\n'
     '        button.setTypeface(android.graphics.Typeface.DEFAULT, android.graphics.Typeface.BOLD);\n'
     '        android.graphics.drawable.GradientDrawable background = new android.graphics.drawable.GradientDrawable();\n'
     '        background.setColor(android.graphics.Color.rgb(181, 25, 38));\n'
     '        background.setCornerRadius(spawnButtonDp(18));\n'
     '        button.setBackground(background);\n'
     '        button.setElevation(spawnButtonDp(8));\n'
     '        button.setVisibility(android.view.View.GONE);\n'
     '        button.setOnClickListener(view -> {\n'
     '            hideFallbackSpawn();\n'
     '            try {\n'
     '                sendFallbackSpawnRequest();\n'
     '            } catch (UnsatisfiedLinkError error) {\n'
     '                Log.e(TAG, "Standard spawn request bridge is unavailable", error);\n'
     '                showFallbackSpawn();\n'
     '            }\n'
     '        });\n'
     '        FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(\n'
     '                spawnButtonDp(232), spawnButtonDp(58),\n'
     '                android.view.Gravity.BOTTOM | android.view.Gravity.CENTER_HORIZONTAL);\n'
     '        params.bottomMargin = spawnButtonDp(28);\n'
     '        mBackUILayout.addView(button, params);\n'
     '        mFallbackSpawnButton = button;\n'
     '    }\n'
     '\n'
     '    /** Fallback for ordinary SA-MP servers that do not send the custom spawn menu RPC. */\n'
     '    public void showFallbackSpawn() {\n'
     '        runOnUiThread(() -> {\n'
     '            ensureFallbackSpawnButton();\n'
     '            if (mFallbackSpawnButton == null) return;\n'
     '            if (mFallbackSpawnRunnable != null) mHandler.removeCallbacks(mFallbackSpawnRunnable);\n'
     '            mFallbackSpawnRunnable = () -> {\n'
     '                boolean loginDialogVisible = mDialog != null && mDialog.isShow;\n'
     '                boolean customSelectorVisible = mSpawnSelector != null && mSpawnSelector.isVisible();\n'
     '                if (loginDialogVisible || customSelectorVisible || mFallbackSpawnButton == null) {\n'
     '                    hideFallbackSpawn();\n'
     '                    return;\n'
     '                }\n'
     '                mFallbackSpawnButton.setEnabled(true);\n'
     '                mFallbackSpawnButton.setVisibility(android.view.View.VISIBLE);\n'
     '                mFallbackSpawnButton.bringToFront();\n'
     '            };\n'
     '            mHandler.postDelayed(mFallbackSpawnRunnable, 2200);\n'
     '        });\n'
     '    }\n'
     '\n'
     '    public void hideFallbackSpawn() {\n'
     '        runOnUiThread(() -> {\n'
     '            if (mFallbackSpawnRunnable != null) {\n'
     '                mHandler.removeCallbacks(mFallbackSpawnRunnable);\n'
     '                mFallbackSpawnRunnable = null;\n'
     '            }\n'
     '            if (mFallbackSpawnButton != null) {\n'
     '                mFallbackSpawnButton.setVisibility(android.view.View.GONE);\n'
     '                mFallbackSpawnButton.setEnabled(true);\n'
     '            }\n'
     '        });\n'
     '    }\n'),
    ('        mSpawnSelector = new SpawnSelector(this);\n',
     '        mSpawnSelector = new SpawnSelector(this);\n'
     '        ensureFallbackSpawnButton();\n'),
    ('    public void setConnected(boolean connected) {\n'
     '        mIsConnected = connected;\n'
     '        Log.i(TAG, "Connection state changed: " + connected);\n'
     '    }\n',
     '    public void setConnected(boolean connected) {\n'
     '        mIsConnected = connected;\n'
     '        if (!connected) hideFallbackSpawn();\n'
     '        Log.i(TAG, "Connection state changed: " + connected);\n'
     '    }\n'),
])

patch('app/src/main/java/com/brilliant/game/ui/auth/SpawnSelector.java', [
    ('    public ConstraintLayout getInputLayout() {\n'
     '        return mInputLayout;\n'
     '    }\n',
     '    public boolean isVisible() {\n'
     '        return mInputLayout != null && mInputLayout.getVisibility() == View.VISIBLE;\n'
     '    }\n\n'
     '    public ConstraintLayout getInputLayout() {\n'
     '        return mInputLayout;\n'
     '    }\n'),
])

patch('app/src/main/cpp/multiplayer/java/jniutil.h', [
    ('\tvoid ShowSpawn(int home, int fraction);\n',
     '\tvoid ShowSpawn(int home, int fraction);\n'
     '\tvoid ShowFallbackSpawn();\n'
     '\tvoid HideFallbackSpawn();\n'),
    ('\tjmethodID s_showSpawn;\n',
     '\tjmethodID s_showSpawn;\n'
     '\tjmethodID s_showFallbackSpawn;\n'
     '\tjmethodID s_hideFallbackSpawn;\n'),
])

patch('app/src/main/cpp/multiplayer/java/jniutil.cpp', [
    ('    s_showSpawn = env->GetMethodID(clas, "ShowSpawn", "(II)V");\n',
     '    s_showSpawn = env->GetMethodID(clas, "ShowSpawn", "(II)V");\n'
     '    s_showFallbackSpawn = env->GetMethodID(clas, "showFallbackSpawn", "()V");\n'
     '    s_hideFallbackSpawn = env->GetMethodID(clas, "hideFallbackSpawn", "()V");\n'),
    ('void CJavaWrapper::ShowAZS(int fuelId, int maxFuel, float currentFuel, int price, int balance)\n',
     'void CJavaWrapper::ShowFallbackSpawn()\n'
     '{\n'
     '    JNIEnv* env = GetEnv();\n'
     '    if (!env || !activity || !s_showFallbackSpawn) return;\n'
     '    env->CallVoidMethod(activity, s_showFallbackSpawn);\n'
     '}\n\n'
     'void CJavaWrapper::HideFallbackSpawn()\n'
     '{\n'
     '    JNIEnv* env = GetEnv();\n'
     '    if (!env || !activity || !s_hideFallbackSpawn) return;\n'
     '    env->CallVoidMethod(activity, s_hideFallbackSpawn);\n'
     '}\n\n'
     'void CJavaWrapper::ShowAZS(int fuelId, int maxFuel, float currentFuel, int price, int balance)\n'),
    ('extern "C"\n'
     'JNIEXPORT void JNICALL Java_com_brilliant_game_core_Samp_sendSpawnClick(JNIEnv* pEnv, jobject thiz, jint id)\n',
     'extern "C"\n'
     'JNIEXPORT void JNICALL Java_com_brilliant_game_core_Samp_sendFallbackSpawnRequest(JNIEnv* pEnv, jobject thiz)\n'
     '{\n'
     '    (void)pEnv;\n'
     '    (void)thiz;\n'
     '    if (!pNetGame) {\n'
     '        FLog("standard spawn request: pNetGame == null");\n'
     '        return;\n'
     '    }\n'
     '    FLog("standard spawn request: sending SA-MP RPC_RequestSpawn");\n'
     '    pNetGame->SendSpawn();\n'
     '}\n\n'
     'extern "C"\n'
     'JNIEXPORT void JNICALL Java_com_brilliant_game_core_Samp_sendSpawnClick(JNIEnv* pEnv, jobject thiz, jint id)\n'),
])

patch('app/src/main/cpp/multiplayer/net/netrpc.cpp', [
    ('\t\tpLocalPlayer->HandleClassSelectionOutcome(true);\n',
     '\t\tpLocalPlayer->HandleClassSelectionOutcome(true);\n'
     '\t\tif (pJavaWrapper) pJavaWrapper->ShowFallbackSpawn();\n'),
    ('\t\tpLocalPlayer->HandleClassSelectionOutcome(false);\n',
     '\t\tpLocalPlayer->HandleClassSelectionOutcome(false);\n'),
    ('\telse {\n'
     '\t\tpLocalPlayer->m_bWaitingForSpawnRequestReply = false;\n'
     '\t}\n',
     '\telse {\n'
     '\t\tpLocalPlayer->m_bWaitingForSpawnRequestReply = false;\n'
     '\t\tif (pJavaWrapper) pJavaWrapper->ShowFallbackSpawn();\n'
     '\t}\n'),
    ('\t\tpJavaWrapper->ShowDialog(byteDialogStyle, wDialogID, (char*)Encoding::cp2utf(szTitle).c_str(), (char*) Encoding::cp2utf(szMessage).c_str(), (char*) Encoding::cp2utf(szButton1).c_str(), (char*) Encoding::cp2utf(szButton2).c_str());\n',
     '\t\tpJavaWrapper->HideFallbackSpawn();\n'
     '\t\tpJavaWrapper->ShowDialog(byteDialogStyle, wDialogID, (char*)Encoding::cp2utf(szTitle).c_str(), (char*) Encoding::cp2utf(szMessage).c_str(), (char*) Encoding::cp2utf(szButton1).c_str(), (char*) Encoding::cp2utf(szButton2).c_str());\n'),
])

patch('app/src/main/cpp/multiplayer/net/localplayer.cpp', [
    ('    m_bIsActive = true;\n'
     '    m_bWaitingForSpawnRequestReply = false;\n',
     '    m_bIsActive = true;\n'
     '    m_bWaitingForSpawnRequestReply = false;\n'
     '    if (pJavaWrapper) pJavaWrapper->HideFallbackSpawn();\n'),
])

print('spawn fallback patch complete')
