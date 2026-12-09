# FiveM Cache Test (isolated)

This directory and the `fivem-cache-test` branch are a separate project. CI fetches the fixed-hash Android source archive from MediaFire, adapts it locally and builds an unsigned test APK. The cache is fetched directly by the app from Dropbox and is not committed here.

The package ID is `com.kaizinbz.fivemcachetest`, the visible label is `FiveM Cache Test`, and the default multiplayer destination is `179.198.105.167:7101`. Native storage paths and Java app-cache paths use this unique package identity. Cache ZIP extraction keeps its existing canonical-path traversal protection and removes only its outer `files/` folder so that the native runtime sees the expected data root. The installer checks `DATA/gta.dat` and `texdb/imglistv2.dat`, both present in the supplied cache.

The project source does not include signing credentials. CI compiles the fetched code in a job with no secrets, uploads an unsigned artifact, and only a separate job with the dedicated `FIVEM_TEST_*` signing secrets runs the official Android signing and verification tools. The test signing key is separate from every other app key. No device was available in this workflow; connection, cache runtime compatibility and device installation need real-device testing.
