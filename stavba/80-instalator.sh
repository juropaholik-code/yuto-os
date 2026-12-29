#!/usr/bin/bash
# Živé médium: do obrazu YUTO OS pridá inštalátor a štart z USB kľúča. Táto vrstva sa do počítača neinštaluje.
set -euo pipefail
# prídavky libblockdev sú pre inštalátor len odporúčané, no bez LVM mu spadne hľadanie diskov a tvári sa, že žiadny nie je
dnf -y --setopt=install_weak_deps=False install anaconda-live anaconda-webui dracut-live grub2-efi-x64-cdboot grub2-pc-modules xorriso squashfs-tools isomd5sum \
    libblockdev-{btrfs,dm,lvm,mpath} udisks2-btrfs udisks2-lvm2
python3 - <<'KONTROLA'
import gi
gi.require_version("BlockDev", "3.0")
from gi.repository import BlockDev as B
B.ensure_init([])
from blivet.devicelibs import lvm
chyba = [p for p in "LVM BTRFS CRYPTO PART FS SWAP LOOP DM MPATH MDRAID NVME".split() if not B.is_plugin_available(getattr(B.Plugin, p))]
assert not chyba, f"inštalátoru chýba {chyba}"
lvm.lvm_dbusd_refresh()
KONTROLA
rm -f /etc/xdg/autostart/liveinst-setup.desktop
mkdir -p /boot/efi "$(realpath -m /root)" && cp -ra /usr/lib/efi/*/*/EFI /boot/efi
printf 'add_dracutmodules+=" livenet dmsquash-live "\n' > /usr/lib/dracut/dracut.conf.d/99-yuto-nazivo.conf
JADRO=$(rpm -q --qf '%{VERSION}-%{RELEASE}.%{ARCH}\n' kernel-core | tail -1); I=/usr/lib/modules/$JADRO/initramfs.img
DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "$JADRO" --reproducible -f "$I"
OBSAH=$(lsinitrd "$I"); for x in dmsquash-live-root plymouth/themes/yuto/yuto.script usr/bin/yuto-disk; do grep -q "$x" <<<"$OBSAH" || { echo "CHYBA: v initramfs chýba $x"; exit 1; }; done
