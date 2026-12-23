#!/usr/bin/bash
# Posledný krok skladania: do obrazu nepatria záznamy, vyrovnávacie súbory ani nič, čo si má systém založiť sám pri prvom štarte.
set -euo pipefail
[ -e /run/.containerenv ] || [ -e /.dockerenv ] || { echo "Toto patrí len do skladania obrazu."; exit 1; }
rm -rf /var/log/* /var/cache/* /var/tmp/* /var/lib/dnf /var/lib/rpm-state /var/lib/systemd/random-seed /var/lib/xkb/README.compiled /run/dnf /run/selinux-policy 2>/dev/null || true
: > /etc/machine-id
find /usr/share/yuto/zdroj /usr/lib/yuto -name '__pycache__' -type d -prune -exec rm -rf {} +
python3 -m compileall -q --invalidation-mode unchecked-hash /usr/lib/yuto
# skôr než sa obraz vôbec použije, musí byť jasné, že naše súbory sedia
python3 -I - <<'K'
import json, sys, pathlib
sys.path.insert(0, "/usr/lib/yuto")
for f in [*pathlib.Path("/etc/claude-code").rglob("*.json"), *pathlib.Path("/usr/share/yuto").glob("*.json"), pathlib.Path("/etc/firefox/policies/policies.json"), pathlib.Path("/etc/skel/.claude/settings.json")]: json.loads(f.read_text())
import yuto.sluzba, yuto.spravca, yuto.prikaz, yuto.prehlady  # noqa: E401,F401
K
desktop-file-validate /usr/share/applications/os.yuto.*.desktop
