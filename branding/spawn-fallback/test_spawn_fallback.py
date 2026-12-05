from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')

def read(rel):
    return (root / rel).read_text(encoding='utf-8-sig')

samp = read('app/src/main/java/com/brilliant/game/core/Samp.java')
selector = read('app/src/main/java/com/brilliant/game/ui/auth/SpawnSelector.java')
jni_h = read('app/src/main/cpp/multiplayer/java/jniutil.h')
jni = read('app/src/main/cpp/multiplayer/java/jniutil.cpp')
local = read('app/src/main/cpp/multiplayer/net/localplayer.cpp')
rpc = read('app/src/main/cpp/multiplayer/net/netrpc.cpp')

checks = {
    'fallback button is explicit and Portuguese': 'ENTRAR NO JOGO' in samp,
    'fallback invokes native method': 'sendFallbackSpawnRequest();' in samp,
    'native bridge sends standard CNetGame::SendSpawn': 'pNetGame->SendSpawn();' in jni,
    'native bridge is declared in Java': 'private native void sendFallbackSpawnRequest();' in samp,
    'class response offers standard fallback': 'pLocalPlayer->HandleClassSelectionOutcome(true);\n\t\tif (pJavaWrapper) pJavaWrapper->ShowFallbackSpawn();' in rpc,
    'fallback is hidden when server dialog arrives': 'pJavaWrapper->HideFallbackSpawn();\n\t\tpJavaWrapper->ShowDialog(' in rpc,
    'fallback is hidden when the custom selector opens': 'hideFallbackSpawn(); mSpawnSelector.show(' in samp,
    'fallback is hidden after successful spawn': 'pJavaWrapper->HideFallbackSpawn();' in local,
    'custom selector visibility is queryable': 'boolean isVisible()' in selector,
    'JNI wrapper declarations exist': 'void ShowFallbackSpawn();' in jni_h and 'void HideFallbackSpawn();' in jni_h,
    'standard SA-MP RPC_RequestSpawn implementation remains': 'pNetGame->GetRakClient()->RPC(&RPC_RequestSpawn' in local,
    'custom spawn packet implementation remains available': 'bsSend.Write((uint32_t)0x42);' in jni,
}
for label, ok in checks.items():
    print(('PASS' if ok else 'FAIL') + ' ' + label)
if not all(checks.values()):
    raise SystemExit(1)
print(f'PASS {len(checks)} static checks')
