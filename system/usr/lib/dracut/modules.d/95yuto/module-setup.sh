#!/usr/bin/bash
# Štart v inej reči a s inou klávesnicou, než sú slovenské. Oboje hovoria parametre jadra, ktoré pridá inštalátor.
check() { return 0; }
depends() { echo i18n plymouth; return 0; }
install() {
    inst_simple /usr/share/plymouth/themes/yuto-en/yuto-en.plymouth
    inst_simple "$moddir/klavesnica.conf" "$systemdsystemunitdir/plymouth-start.service.d/yuto-klavesnica.conf"
}
