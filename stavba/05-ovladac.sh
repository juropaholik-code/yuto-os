#!/usr/bin/bash
# Stiahne hotový ovládač NVIDIA presne pre jadro, ktoré je v tejto Fedore. Použitie: 05-ovladac.sh OBRAZ KAM
set -euo pipefail
JADRO=$(rpm -q --qf '%{VERSION}-%{RELEASE}.%{ARCH}\n' kernel-core | tail -1)
D=$(mktemp -d); trap 'rm -r "$D"' EXIT
skopeo copy --retry-times 3 "docker://$1-$JADRO" "dir:$D"      # keď preň ešte nevyšiel, stavba sa tu zastaví a človeku to povie verzie.pricina
mkdir -p "$2"
python3 -c 'import json, sys; print(*(v["digest"].split(":")[1] for v in json.load(open(sys.argv[1]))["layers"]), sep="\n")' "$D/manifest.json" | while read -r v; do tar -xf "$D/$v" -C "$2"; done
