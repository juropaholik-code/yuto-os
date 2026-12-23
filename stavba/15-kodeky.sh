#!/usr/bin/bash
# Kodek H.264: bez neho nejde obyčajné MP4 ani videá na Instagrame. Čistá Fedora má namiesto neho prázdnu náhradu,
# lebo skutočný smie rozdávať len v zostavení od Cisca, ktoré zaň platí patenty. To má vlastný repozitár.
set -euo pipefail
dnf() { command dnf -y --setopt=install_weak_deps=False --setopt=keepcache=True "$@"; }
dnf install --allowerasing openh264 gstreamer1-plugin-openh264 mozilla-openh264          # náhrada pritom odíde sama
rpm -qa --qf '%{NAME} %{VERSION}-%{RELEASE}\n' | sort > /usr/share/yuto-balicky.txt
