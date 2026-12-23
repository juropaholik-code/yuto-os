#!/usr/bin/bash
# Živé médium: účet bez hesla, ktorý sa sám prihlási, a inštalátor, ktorý vie, čo má nainštalovať.
set -euo pipefail
. /usr/lib/yuto/verzia
sed -i "s|@OBRAZ@|$1|g" /usr/share/anaconda/interactive-defaults.ks
python3 -I "$(dirname "$0")/instalator.py"          # výmena Fedory: Windows štartuje ďalej a stará Fedora ostane na disku
mkdir -p /var/home
useradd -m -G wheel -c "YUTO OS" liveuser; passwd -d liveuser >/dev/null
install -d -o liveuser -g liveuser /var/home/liveuser/.config; echo yes > /var/home/liveuser/.config/gnome-initial-setup-done; chown liveuser:liveuser /var/home/liveuser/.config/gnome-initial-setup-done
# inštalátor si z tohto riadku berie meno a verziu systému
printf 'YUTO OS release %s\n' "$VERZIA" > /usr/lib/fedora-release
# Návrat potrebuje nainštalovaný systém, z USB kľúča nemá čo meniť
sed -i '0,/^\[Desktop Entry\]/s//[Desktop Entry]\nNoDisplay=true/' /usr/share/applications/os.yuto.Navrat.desktop
glib-compile-schemas /usr/share/glib-2.0/schemas 2>/dev/null
systemctl enable -q var-tmp.mount yuto-rec.service
systemctl mask -q bootloader-update.service rpm-ostree-fix-shadow-mode.service bootc-generic-growpart.service bootc-publish-rhsm-facts.service
desktop-file-validate /usr/share/applications/os.yuto.Instalacia.desktop
python3 -I -c 'import sys; sys.path.insert(0, "/usr/lib/yuto"); import yuto.nazivo'
rm -rf /var/log/* /var/cache/* 2>/dev/null || true
