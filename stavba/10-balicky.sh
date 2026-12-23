#!/usr/bin/bash
# Balíky: čo k čistej Fedore pribudne a čo z nej odíde. Beží raz, pri skladaní obrazu.
set -euo pipefail
NV=${NV:-/tmp/nvidia-rpms}
dnf() { command dnf -y --setopt=install_weak_deps=False --setopt=keepcache=True "$@"; }

# Claude Code z oficiálneho zdroja Anthropicu, nezmenený
cat > /etc/yum.repos.d/claude-code.repo <<'R'
[claude-code]
name=Claude Code
baseurl=https://downloads.claude.ai/claude-code/rpm/stable
enabled=1
gpgcheck=1
gpgkey=https://downloads.claude.ai/keys/claude-code.asc
R

# preč: obrázky, sprievodca a doplnky Fedory, ktoré YUTO OS nahrádza vlastnými
dnf remove --no-autoremove gnome-tour gnome-shell-extension-background-logo gnome-classic-session gnome-shell-extension-{apps-menu,launch-new-instance,places-menu,window-list} \
  fedora-workstation-backgrounds f45-backgrounds-gnome f45-backgrounds-base gnome-software-rpm-ostree fedora-bookmarks || true
dnf swap fedora-logos generic-logos

APPS=(gnome-text-editor gnome-calculator gnome-calendar gnome-clocks gnome-weather gnome-contacts gnome-maps loupe papers papers-nautilus showtime gnome-music decibels snapshot baobab
  gnome-characters gnome-font-viewer gnome-logs gnome-connections simple-scan gnome-sound-recorder seahorse gnome-extensions-app nautilus-python)
PRACA=(claude-code git gh ripgrep fd-find jq nodejs nodejs-npm uv bubblewrap socat xdg-terminal-exec)
VZHLAD=(adw-gtk3-theme atkinson-hyperlegible-next-fonts atkinson-hyperlegible-mono-fonts plymouth-plugin-script plymouth-plugin-label langpacks-sk hunspell-sk)
dnf install "${APPS[@]}" "${PRACA[@]}" "${VZHLAD[@]}"

# ovládač NVIDIA (otvorené moduly) presne pre jadro, ktoré je v obraze
if [ -d "$NV/kmods" ]; then
  source "$NV/kmods/nvidia-vars"
  JADRO=$(rpm -q --qf '%{VERSION}-%{RELEASE}.%{ARCH}\n' kernel-core | tail -1)
  if [ "$JADRO" != "$KERNEL_VERSION" ]; then echo "CHYBA: ovládač NVIDIA je pre jadro $KERNEL_VERSION, v obraze je $JADRO"; exit 1; fi
  # pravidlá SELinux pre ovládač má len jeho vlastný zdroj; ostane vypnutý, zapne sa iba na tento krok
  cat > /etc/yum.repos.d/nvidia-ovladac.repo <<'R'
[nvidia-ovladac]
name=negativo17 - Nvidia
baseurl=https://negativo17.org/repos/nvidia/fedora-$releasever/$basearch/
enabled=0
gpgcheck=1
gpgkey=https://negativo17.org/repos/RPM-GPG-KEY-slaanesh
R
  dnf --enablerepo=nvidia-ovladac install "$NV"/nvidia/*.x86_64.rpm "$NV"/nvidia/*.noarch.rpm "$NV/kmods/kmod-nvidia-$KERNEL_VERSION-$NVIDIA_AKMOD_VERSION.$DIST_ARCH.rpm" egl-wayland
  [ "$(rpm -q --qf '%{VERSION}' kmod-nvidia)" = "$(rpm -q --qf '%{VERSION}' nvidia-driver)" ] || { echo "CHYBA: modul a ovládač NVIDIA majú rôzne verzie"; exit 1; }
fi
rpm -qa --qf '%{NAME} %{VERSION}-%{RELEASE}\n' | sort > /usr/share/yuto-balicky.txt
