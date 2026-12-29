#!/usr/bin/bash
# Štart čaká len na disk so systémom. USB zariadenia sa vedia ohlasovať aj päť sekúnd, preto sa pri prvom ohlásení vynechajú
# (module-setup.sh). Ohlásia sa tu, keď sa disk neukáže: môže byť na USB, zamknutý, alebo ho ešte len hľadá inštalačné médium.
#   yuto-disk [RIADOK]     iný súbor než /proc/cmdline majú len skúšky
disk=; read -ra slova < "${1:-/proc/cmdline}"
for x in "${slova[@]}"; do
  case $x in
    root=/dev/*) disk=${x#root=};;
    root=UUID=* | root=LABEL=* | root=PARTUUID=* | root=PARTLABEL=*) x=${x#root=}; druh=${x%%=*}; disk=/dev/disk/by-${druh,,}/${x#*=};;
  esac
done
# SYSTEMD_READY=0 má disk zložený z viacerých, kým mu niektorý chýba; aj ten môže byť na USB
[ -n "$disk" ] && udevadm wait --timeout=1.5 "$disk" 2>/dev/null && [ "$(udevadm info --query=property --property=SYSTEMD_READY --value "$disk")" != 0 ] && exit 0
udevadm trigger --action=add --subsystem-match=usb
