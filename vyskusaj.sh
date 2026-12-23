#!/usr/bin/bash
# Otvorí YUTO OS v okne ako virtuálny počítač. Tvojho systému sa nedotkne, všetko si pamätá vo vystup/skuska.
#   ./vyskusaj.sh             pokračuje tam, kde si naposledy skončil
#   ./vyskusaj.sh --odznova   začne od prvého zapnutia
#   YUTO_VELKOST=1280x800 ./vyskusaj.sh   menšie okno
# Ctrl+Alt+G dá klávesnicu virtuálke (treba na skratky so Super), druhé stlačenie ju vráti. GNOME sa prvý raz spýta, či to smie:
# po potvrdení treba Ctrl+Alt+G stlačiť ešte raz. Super+Esc si GNOME nechá vždy, Pauza je v okne len tlačidlom v hornej lište.
#
# Opens YUTO OS in a window as a virtual machine. Your own system isn't touched, everything is kept in vystup/skuska.
#   ./vyskusaj.sh             continues where you left off
#   ./vyskusaj.sh --fresh     starts from the very first boot
#   YUTO_VELKOST=1280x800 ./vyskusaj.sh   a smaller window
# Ctrl+Alt+G hands the keyboard to the virtual machine (needed for Super shortcuts) and takes it back. The first time, GNOME asks
# whether that's allowed: confirm it and press Ctrl+Alt+G once more. GNOME always keeps Super+Esc, so use the Pause button in the top bar.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
. system/usr/lib/yuto/verzia
povedz() { [[ ${LC_ALL:-${LC_MESSAGES:-${LANG:-}}} == sk* ]] && echo "$1" || echo "$2"; }
D=yuto-os-$VERZIA.qcow2 K=vystup/skuska O=/usr/share/edk2/ovmf
[ -f "vystup/$D" ] || { povedz "Chýba vystup/$D. Postaví ho: ./postav.sh obraz && ./postav.sh disk" "vystup/$D is missing. Build it with: ./postav.sh image && ./postav.sh disk"; exit 1; }
for x in qemu-system-x86_64 qemu-img; do command -v $x >/dev/null || { povedz "Chýba $x. Vo Fedore ho pridá: sudo dnf install qemu-kvm" "$x is missing. On Fedora, add it with: sudo dnf install qemu-kvm"; exit 1; }; done
[ -w /dev/kvm ] || { povedz "Virtualizácia nie je dostupná (/dev/kvm). Zapína sa v nastaveniach UEFI." "Virtualization isn't available (/dev/kvm). Turn it on in the UEFI settings."; exit 1; }
mkdir -p "$K"; zaklad=$(stat -c '%Y %s' "vystup/$D")
if [ "${1:-}" = --odznova ] || [ "${1:-}" = --fresh ]; then rm -f "$K"/{disk.qcow2,vars.qcow2,zaklad}
elif [ -f "$K/zaklad" ] && [ "$(cat "$K/zaklad")" != "$zaklad" ]; then povedz "Disk vo vystup je novší než tvoja skúška, preto začína odznova." "The disk in vystup is newer than your trial, so it starts over."; rm -f "$K"/{disk.qcow2,vars.qcow2}; fi
# vrstva nad diskom: samotný disk sa nemení a priečinok sa dá presunúť
[ -f "$K/disk.qcow2" ] || qemu-img create -q -f qcow2 -F qcow2 -b "../$D" "$K/disk.qcow2"
[ -f "$K/vars.qcow2" ] || cp "$O/OVMF_VARS_4M.qcow2" "$K/vars.qcow2"
echo "$zaklad" > "$K/zaklad"
V=${YUTO_VELKOST:-1600x1000}
# okno SDL drží zadanú veľkosť, GTK začne na 640x480 a systém sa mu prispôsobí
W=${YUTO_OKNO:-$(qemu-system-x86_64 -display help | grep -qx sdl && echo sdl,gl=on || echo gtk,gl=on)}
exec qemu-system-x86_64 -name "YUTO OS" -machine q35 -accel kvm -cpu host -smp "$(( $(nproc) > 8 ? 8 : $(nproc) > 2 ? $(nproc) - 1 : 2 ))" -m 8G -nodefaults \
  -drive "if=pflash,format=qcow2,unit=0,readonly=on,file=$O/OVMF_CODE_4M.qcow2" -drive "if=pflash,format=qcow2,unit=1,file=$K/vars.qcow2" \
  -drive "if=virtio,format=qcow2,discard=unmap,file=$K/disk.qcow2" -device "virtio-vga-gl,xres=${V%x*},yres=${V#*x}" -display "$W" \
  -device qemu-xhci -device usb-kbd -device usb-tablet -device virtio-rng-pci -nic user,model=virtio-net-pci \
  -audiodev "${YUTO_ZVUK:-pipewire},id=z" -device ich9-intel-hda -device hda-duplex,audiodev=z ${YUTO_NAVYSE:-}
