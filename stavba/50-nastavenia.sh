#!/usr/bin/bash
# Z Fedory s balíkmi spraví YUTO OS: meno systému, predvolené nastavenia, čo sa nemá ukazovať a čo sa nemá samo spúšťať.
# Dá sa spustiť aj opakovane.
set -euo pipefail
A=/usr/share/applications
. /usr/lib/yuto/verzia

# ---------- kto je tento systém ----------
FEDORA=$(sed -n 's/^OSTREE_VERSION=//p' /usr/lib/os-release | tr -d "'\"")
cat > /usr/lib/os-release <<R
NAME="YUTO OS"
VERSION="$VERZIA"
RELEASE_TYPE=stable
ID=yuto
ID_LIKE=fedora
VERSION_ID=45
VERSION_CODENAME=""
PRETTY_NAME="YUTO OS $VERZIA"
ANSI_COLOR="0;38;2;72;0;112"
LOGO=yuto-logo
DEFAULT_HOSTNAME="yuto"
VARIANT="YUTO OS"
VARIANT_ID=yuto
PLATFORM_ID="platform:f45"
OSTREE_VERSION='${FEDORA:-45}'
R
printf 'YUTO OS %s\n' "$VERZIA" > /usr/lib/fedora-release
printf 'YUTO OS %s\nJadro \\r (\\l)\n\n' "$VERZIA" > /usr/lib/issue
printf 'YUTO OS %s\nKernel \\r (\\l)\n\n' "$VERZIA" > /usr/share/yuto/issue-en          # vyberá si ho dobry-start podľa jazyka systému
printf 'YUTO OS %s\n' "$VERZIA" > /usr/lib/issue.net
# zavádzač hľadá svoj priečinok podľa mena systému, no ten na disku patrí podpísanému zavádzaču Fedory
[ ! -f /usr/sbin/grub2-switch-to-blscfg ] || sed -i 's|^EFIDIR=.*|EFIDIR="fedora"|' /usr/sbin/grub2-switch-to-blscfg

# ---------- nastavenia Fedory, ktoré majú vlastnú náhradu ----------
cd /usr/share/glib-2.0/schemas
rm -f 10_org.gnome.desktop.background.fedora.gschema.override 10_org.gnome.desktop.screensaver.fedora.gschema.override org.gnome.login-screen.gschema.override \
  org.gnome.shell.gschema.override org.gnome.Ptyxis.fedora.gschema.override org.gnome.software-fedora.gschema.override
glib-compile-schemas . 2>/dev/null
rm -f /usr/share/pixmaps/fedora-* /usr/share/pixmaps/{system-logo-white,poweredby}.png /usr/share/icons/hicolor/scalable/apps/{fedora-logo-icon,fedora-logo-sprite,goa-account-fedora,start-here}.svg
ln -sf ../apps/yuto-logo.svg /usr/share/icons/hicolor/scalable/places/start-here.svg
rm -f /usr/share/wayland-sessions/gnome-wayland.desktop
grep -q -- '--session yuto$' /usr/share/wayland-sessions/gnome.desktop
# preč s tým, čo má vlastnú náhradu: cudzie pozadia v Nastaveniach, terminál, na ktorý by odkazovali Súbory, a návod k prostrediu GNOME
for b in gnome-backgrounds ptyxis gnome-user-docs; do ! rpm -q "$b" >/dev/null 2>&1 || rpm -e "$b"; done
for f in /usr/share/gnome-background-properties/*.xml; do [ "${f##*/}" = yuto.xml ] || rm -f "$f"; done
find /usr/share/backgrounds -mindepth 1 -type d -empty -delete
gtk4-update-icon-cache -qtf /usr/share/icons/Yuto; gtk4-update-icon-cache -qtf /usr/share/icons/hicolor
fc-cache -s >/dev/null 2>&1 || true

# papierové plochy odvodené zo štýlu libadwaita patria do jedného súboru s farbami, aby ich videli aj aplikácie z Flathubu
N=/usr/share/yuto/gtk/neutralne.css
if [ -f "$N" ]; then cat "$N" >> /usr/share/yuto/gtk/gtk4.css; rm "$N"; fi
# vzhľad musí byť celý, inak by vznikol systém bez ikon alebo s cudzími farbami
head -1 /usr/share/yuto/gtk/gtk4.css | grep -q 'YUTO OS' && (cd /usr/share; ls icons/Yuto/{index.theme,cursors/default,scalable/apps/os.yuto.Navrat.svg,symbolic/vsetko} sounds/Yuto/index.theme yuto/{farby.json,avatary,start/uvod.png} backgrounds/yuto gnome-shell/extensions/yuto@yuto.os/stylesheet-light.css >/dev/null) \
  || { echo "Vzhľad nie je celý. Nakreslí ho ./postav.sh vzhlad" >&2; exit 1; }

# ---------- aplikácie: čo nemá byť v ponuke ----------
for a in gnome-system-monitor-kde org.gnome.ColorProfileViewer rygel-preferences org.gnome.Extensions org.gnome.Tecla org.freedesktop.MalcontentControl; do
  [ -f "$A/$a.desktop" ] || continue
  grep -q '^NoDisplay=' "$A/$a.desktop" && sed -i 's/^NoDisplay=.*/NoDisplay=true/' "$A/$a.desktop" || sed -i '0,/^\[Desktop Entry\]/s//[Desktop Entry]\nNoDisplay=true/' "$A/$a.desktop"
done
# prehliadač sa volá podľa toho, na čo je; že je to Firefox, hovorí popis
F=$A/org.mozilla.firefox.desktop
if [ -f "$F" ] && ! grep -q '^Name\[sk\]=Internet' "$F"; then
  sed -i '0,/^Name\[sk\]=.*/{/^Name\[sk\]=.*/d}; 0,/^GenericName\[sk\]=.*/{/^GenericName\[sk\]=.*/d}' "$F"
  sed -i '0,/^Name=.*/s//Name=Firefox\nName[sk]=Internet\nGenericName[sk]=Prehliadač Firefox/' "$F"
fi
P=/usr/lib64/firefox/browser/defaults/preferences/firefox-redhat-default-prefs.js
[ ! -f "$P" ] || sed -i -e '/browser.newtabpage.pinned/d' -e 's|"https://start.fedoraproject.org/"|"about:home"|' "$P"
# slovenčinu si prehliadač berie z priečinka výrobcu; tam, kam ju dáva Fedora, ju už nehľadá
L=/usr/lib64/firefox/langpacks/langpack-sk@firefox.mozilla.org.xpi
[ ! -f "$L" ] || install -Dm644 "$L" "/usr/lib64/firefox/distribution/extensions/${L##*/}"
# skryté programy, ktorých meno sa predsa ukáže: v oznámeniach, pri otváraní súborov a v otázkach prehliadača
while IFS='|' read -r a meno ikona; do
  f=$A/$a.desktop; [ -f "$f" ] || continue
  grep -q '^Name\[sk\]=' "$f" || sed -i "0,/^Name=.*/s//&\nName[sk]=$meno/" "$f"
  [ -z "$ikona" ] || { sed -i '/^Icon=/d' "$f"; sed -i "0,/^\[Desktop Entry\]/s//&\nIcon=$ikona/" "$f"; }
done <<'MENA'
org.gnome.Shell.CalendarServer|Pripomienky|
org.gnome.goa-daemon|Účty služieb|goa-panel
org.gnome.OnlineAccounts.OAuth2|Účty služieb|goa-panel
org.gnome.evolution-data-server.OAuth2-handler|Účty kalendára a pošty|goa-panel
gnome-software-local-file-flatpak|Inštalácia aplikácie|org.gnome.Software
gnome-software-local-file-fwupd|Aktualizácia firmvéru|org.gnome.Software
gnome-software-local-file-metainfo|Inštalácia aplikácie|org.gnome.Software
gnome-software-local-file-packagekit|Inštalácia balíka|org.gnome.Software
org.freedesktop.IBus.Panel.Emojier|Výber emoji|
org.freedesktop.MalcontentControl|Rodičovská kontrola|
gcr-viewer|Certifikát alebo kľúč|dialog-password
MENA
update-desktop-database -q "$A" || true
update-mime-database /usr/share/mime

# obchod s aplikáciami: celý Flathub, aby v ňom bolo všetko, čo ľudia čakajú
F=/usr/lib/fedora-third-party/conf.d/fedora-flathub.flatpakrepo
if [ -f "$F" ]; then mkdir -p /usr/share/flatpak/remotes.d; sed '/^Filter=/d' "$F" > /usr/share/flatpak/remotes.d/flathub.flatpakrepo; rm -f /usr/lib/fedora-third-party/conf.d/fedora-flathub.*; fi
grep -q '^Url=https://dl.flathub.org/repo/$' /usr/share/flatpak/remotes.d/flathub.flatpakrepo
N=$A/nvidia-settings.desktop
[ ! -f "$N" ] || grep -q '^Name\[sk\]' "$N" || sed -i '0,/^Name=.*/s//Name=NVIDIA Settings\nName[sk]=Nastavenia NVIDIA/' "$N"

# ---------- služby ----------
# systém sa mení, len keď o tom človek vie: žiadne tiché aktualizácie a hlásenia
systemctl disable -q mcelog.service bootc-fetch-apply-updates.timer rpm-ostreed-automatic.timer rpm-ostree-countme.timer dnf-makecache.timer flatpak-add-fedora-repos.service fedora-third-party-refresh.service 2>/dev/null || true
systemctl --global mask -q grub-boot-success.timer          # dobrý štart značí yuto-dobry-start; toto na /boot len na čítanie zlyhá pri každom prihlásení
[ ! -f /usr/lib/systemd/system/nvidia-persistenced.service ] || systemctl enable -q nvidia-persistenced.service 2>/dev/null || true
# Prihlásenie sieť nepotrebuje, no čakalo by na ňu: priamo aj cez gssproxy, za ktorým stoja sieťové disky. Kým karta nadviaže spojenie, prejde aj sekunda.
for s in systemd-user-sessions gssproxy; do
  f=/usr/lib/systemd/system/$s.service; [ ! -f "$f" ] || sed -i '/^After=/s/\([= ]\)network\.target\( \|$\)/\1/' "$f"
done

# ---------- zavádzač ----------
for f in /usr/lib/bootupd/grub2-static/configs.d/*.cfg; do grub2-script-check "$f"; done          # s chybou v nich by počítač nenaštartoval
# meno v ponuke firmvéru, keď ho zapisuje zavádzač sám (disk pre virtuálku alebo prenesený do iného počítača); súbor je v UTF-16
LC_ALL=C sed -i 's/F\x00e\x00d\x00o\x00r\x00a/Y\x00U\x00T\x00O\x00 \x00O\x00S/g' /usr/lib/efi/shim/*/EFI/fedora/BOOT*.CSV
for f in /usr/lib/efi/shim/*/EFI/fedora/BOOT*.CSV; do iconv -f UTF-16 -t UTF-8 "$f" | grep -q '^shim[a-z0-9]*\.efi,YUTO OS,,'; done

# ---------- dve reči ----------
python3 "$(dirname "$0")/preklad.py" "$(dirname "$0")/preklad"                       # vety, ktoré Fedora po slovensky nemá
# návod: pod menom gnome-help ho otvára Pomocník aj kláves F1 v aplikáciách; kto nemá slovenčinu, dostane ten v priečinku C
python3 "$(dirname "$0")/pomocnik.py" en "$(dirname "$0")/pomocnik.en.md" /usr/share/help/C/gnome-help /usr/share/yelp/xslt/yelp-common.xsl /usr/share/yuto/farby.json
python3 "$(dirname "$0")/pomocnik.py" sk "$(dirname "$0")/pomocnik.md" /usr/share/help/sk/gnome-help
sed -i -e 's/^Comment=.*/Comment=How to use YUTO OS/' -e 's/^Comment\[sk\]=.*/Comment[sk]=Ako sa ovláda YUTO OS/' -e '/^Comment\[\(sk\)\]/!{/^Comment\[/d}' "$A/org.gnome.Yelp.desktop"
printf 'LANG=sk_SK.UTF-8\n' > /etc/locale.conf
ln -sf ../usr/share/zoneinfo/Europe/Bratislava /etc/localtime          # kým si človek nevyberie mesto
grep -q '^KEYMAP=' /etc/vconsole.conf 2>/dev/null || printf 'KEYMAP=sk\nXKBLAYOUT=sk\n' > /etc/vconsole.conf
