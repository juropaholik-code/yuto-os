#!/usr/bin/bash
# Vzhľad, ktorý sa odvodzuje z programov v obraze, aby sadol aj po ich aktualizácii: 20-tema.sh KAM [pôvodný gnome-shell-theme.gresource]
#   GNOME Shell a prihlásenie, papierové plochy pre libadwaita (GTK 4) a základ témy pre staršie aplikácie (GTK 3)
set -euo pipefail
TU=$(cd "$(dirname "$0")/.." && pwd); G=/usr/share/gnome-shell/gnome-shell-theme.gresource; KAM=$1; Z=${2:-$G}; T=$(mktemp -d); trap 'rm -r "$T"' EXIT
export PYTHONPATH="$TU/vzhlad" PYTHONDONTWRITEBYTECODE=1
P=/org/gnome/shell/theme
for r in $(gresource list "$Z"); do gresource extract "$Z" "$r" > "$T/${r#$P/}"; done
python3 - "$T" "$TU/vzhlad" <<'P'
import sys
from pathlib import Path
import farby
t, v = Path(sys.argv[1]), Path(sys.argv[2])
for meno, noc in (("light", False), ("dark", True)):
    c = t / f"gnome-shell-{meno}.css"; s = farby.shell(c.read_text(), noc)
    # lišta mimo plochy, napríklad pri prvom nastavení; prihlásenie a zámok ju majú priehľadnú, lebo ich pravidlá sú presnejšie
    s += farby.sablona("#panel { background-color: @chrome@; }\n#panel .panel-button { color: @ink@; }\n", noc)
    if noc: s += farby.sablona((v / "prihlasenie.css.in").read_text(), True)
    c.write_text(s)
x = "".join(f"    <file>{f.name}</file>\n" for f in sorted(t.iterdir()))
(t / "yuto.gresource.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<gresources>\n  <gresource prefix="/org/gnome/shell/theme">\n{x}  </gresource>\n</gresources>\n')
P
mkdir -p "$KAM/usr/share/gnome-shell" "$KAM/usr/share/yuto/gtk" "$KAM"/usr/share/themes/{Yuto,Yuto-noc}/gtk-3.0
glib-compile-resources --sourcedir="$T" --target="$KAM$G" "$T/yuto.gresource.xml"
N=$KAM/usr/share/yuto/gtk/neutralne.css
gresource extract /usr/lib64/libadwaita-1.so.0 /org/gnome/Adwaita/styles/gtk.css | python3 -c 'import sys, farby; sys.stdout.write(farby.neutralne(sys.stdin.read()))' > "$N"; grep -q yuto-neutral "$N"
for v in "adw-gtk3 zaklad" "adw-gtk3-dark zaklad-noc"; do set -- $v
  python3 -c 'import sys, farby; k = "/usr/share/themes/" + sys.argv[1] + "/gtk-3.0"; sys.stdout.write(farby.gtk3_zaklad(open(k + "/gtk.css").read(), k))' "$1" | tee "$KAM/usr/share/themes/Yuto/gtk-3.0/$2.css" > "$KAM/usr/share/themes/Yuto-noc/gtk-3.0/$2.css"; grep -q yuto_neutral "$KAM/usr/share/themes/Yuto/gtk-3.0/$2.css"
done
# mapa sveta pri výbere časového pásma (prvé nastavenie): more a pevnina v našich farbách
M=$KAM/usr/share/yuto/start; mkdir -p "$M"
for v in "bg mapa D3BEF4" "bg_dim mapa-tlmena E6DDCB"; do set -- $v
  gresource extract /usr/libexec/gnome-initial-setup "/org/gnome/control-center/datetime/$1.png" > "$T/$1.png"
  python3 -c 'import sys, farby; farby.mapa(*sys.argv[1:])' "$T/$1.png" "$M/$2.png" "$3" FFFDF9
done
