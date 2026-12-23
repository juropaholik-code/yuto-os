#!/usr/bin/bash
# Štart počítača: obrázok pri štarte a ovládač NVIDIA hneď od začiatku. Vyrobí nový initramfs, beží raz pri skladaní obrazu.
set -euo pipefail
sed -i 's/^Theme=.*/Theme=yuto/' /usr/share/plymouth/plymouthd.defaults
[ "$(plymouth-set-default-theme)" = yuto ]
# Ovládač NVIDIA musí byť pripravený skôr než prihlasovacia obrazovka, inak môže ostať čierna (rovnako to robí Universal Blue).
N=/usr/lib/dracut/dracut.conf.d/99-nvidia.conf
[ ! -f "$N" ] || sed -i -e 's/omit_drivers/force_drivers/' -e 's/" nvidia /" i915 amdgpu nvidia /' "$N"
# nouveau sa v tomto systéme nenačíta nikdy, jeho firmvér by zbytočne pridal 100 MB ku každej verzii na zavádzacom oddiele
printf 'omit_drivers+=" nouveau nova_core nova_drm "\n' > /usr/lib/dracut/dracut.conf.d/99-yuto.conf
mkdir -p "$(realpath -m /root)"
# heslo k šifrovanému disku sa píše na slovenskej klávesnici už pred štartom systému; inú oznámi parameter jadra, viď dracut modul 95yuto
printf 'KEYMAP=sk\nXKBLAYOUT=sk\n' > /etc/vconsole.conf
JADRO=$(rpm -q --qf '%{VERSION}-%{RELEASE}.%{ARCH}\n' kernel-core | tail -1); I=/usr/lib/modules/$JADRO/initramfs.img
DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "$JADRO" --reproducible --add ostree -f "$I"
chmod 0600 "$I"
OBSAH=$(lsinitrd "$I"); for x in plymouth/themes/yuto/yuto.script plymouth/themes/yuto/heslo-en.png plymouth/themes/yuto-en/yuto-en.plymouth yuto-klavesnica.conf ostree-prepare-root kbd/keymaps/xkb/sk.map drivers/gpu/drm/amd/amdgpu nvidia-drm.ko; do grep -q "$x" <<<"$OBSAH" || { echo "CHYBA: v initramfs chýba $x"; exit 1; }; done
