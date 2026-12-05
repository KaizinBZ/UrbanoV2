#!/usr/bin/env python3
"""Set the SunRise SA-MP endpoint consistently in launcher and native client."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("project")
files = {
    "native server list": root / "app/src/main/cpp/multiplayer/servers.h",
    "saved launcher endpoint": root / "app/src/main/java/com/brilliant/game/launcher/activities/HomeActivity.java",
    "launcher server catalogue": root / "app/src/main/java/com/brilliant/game/launcher/web/ContentLoader.java",
}
for label, path in files.items():
    if not path.is_file():
        raise SystemExit(f"Missing {label}: {path}")

p = files["native server list"]
s = p.read_text(encoding="utf-8-sig")
s, n = re.subn(r"(?m)^(\s*int iPort\s*=\s*)7101(\s*;\s*)$", r"\g<1>7708\g<2>", s)
if n != 1:
    raise SystemExit(f"Expected one native port 7101, found {n}")
p.write_text(s, encoding="utf-8")

p = files["saved launcher endpoint"]
s = p.read_text(encoding="utf-8-sig")
old = 'mWini.put("client", "port", "7101");'
new = 'mWini.put("client", "port", "7708");'
if s.count(old) != 1:
    raise SystemExit(f"Expected one saved launcher port, found {s.count(old)}")
p.write_text(s.replace(old, new), encoding="utf-8")

p = files["launcher server catalogue"]
s = p.read_text(encoding="utf-8-sig")
old = 'new Servers("179.198.105.167", 7101, "Urbano City", -1, 50)'
new = 'new Servers("179.198.105.167", 7708, "Urbano City", -1, 50)'
if s.count(old) != 1:
    raise SystemExit(f"Expected one launcher server list entry, found {s.count(old)}")
p.write_text(s.replace(old, new), encoding="utf-8")

assert 'int iPort = 7708;' in files["native server list"].read_text(encoding="utf-8")
assert 'mWini.put("client", "port", "7708");' in files["saved launcher endpoint"].read_text(encoding="utf-8")
assert 'new Servers("179.198.105.167", 7708, "Urbano City", -1, 50)' in files["launcher server catalogue"].read_text(encoding="utf-8")
print("SunRise server endpoint set consistently to 179.198.105.167:7708")
