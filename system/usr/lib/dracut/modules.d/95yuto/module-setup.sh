#!/usr/bin/bash
# Štart v inej reči a s inou klávesnicou, než sú slovenské. Oboje hovoria parametre jadra, ktoré pridá inštalátor.
# A štart, ktorý nečaká na USB: disk.sh.
check() { return 0; }
depends() { echo i18n plymouth; return 0; }
install() {
    inst_simple /usr/share/plymouth/themes/yuto-en/yuto-en.plymouth
    inst_simple "$moddir/klavesnica.conf" "$systemdsystemunitdir/plymouth-start.service.d/yuto-klavesnica.conf"
    inst_script "$moddir/disk.sh" /usr/bin/yuto-disk
    inst_simple "$moddir/disk.conf" "$systemdsystemunitdir/dracut-initqueue.service.d/yuto-disk.conf"
    # príkaz sa berie z jednotky, ktorá je v systéme, a len sa k nemu pridá výnimka; keby ho v nej nebolo, ostane všetko po starom
    local prikaz kam="$initdir$systemdsystemunitdir/systemd-udev-trigger.service.d"
    prikaz=$(sed -n '/^ExecStart=/s/$/ --subsystem-nomatch=usb/p' "$systemdsystemunitdir/systemd-udev-trigger.service")
    [ -z "$prikaz" ] || { mkdir -p "$kam" && printf '[Service]\nExecStart=\n%s\n' "$prikaz" > "$kam/yuto-usb.conf"; }
}
