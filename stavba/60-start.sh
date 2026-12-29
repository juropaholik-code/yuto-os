#!/usr/bin/bash
# Štart počítača: obrázok pri štarte a štartovací balík (initramfs) len s tým, na čo sa oplatí čakať. Beží raz pri skladaní obrazu.
set -euo pipefail
# Obrázok sa od prvej chvíle kreslí na obrazovku, ktorú pripravil firmvér, aj keď je disk šifrovaný. Podľa toho istého riadka nechá dracut
# von ovládače grafiky: načítavajú sa aj štyri sekundy a tu by na ne čakal celý štart. Popri ostatnom ich načíta až yuto-grafika.service.
sed -i -e '/^UseSimpledrm/d' -e 's/^Theme=.*/Theme=yuto\nUseSimpledrm=1/' /usr/share/plymouth/plymouthd.defaults
[ "$(plymouth-set-default-theme)" = yuto ]
mkdir -p "$(realpath -m /root)"
# heslo k šifrovanému disku sa píše na slovenskej klávesnici už pred štartom systému; inú oznámi parameter jadra, viď dracut modul 95yuto
printf 'KEYMAP=sk\nXKBLAYOUT=sk\n' > /etc/vconsole.conf
JADRO=$(rpm -q --qf '%{VERSION}-%{RELEASE}.%{ARCH}\n' kernel-core | tail -1); I=/usr/lib/modules/$JADRO/initramfs.img
DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "$JADRO" --reproducible --add ostree -f "$I"
chmod 0600 "$I"
OBSAH=$(lsinitrd "$I"); for x in plymouth/themes/yuto/yuto.script plymouth/themes/yuto/heslo-en.png plymouth/themes/yuto-en/yuto-en.plymouth yuto-klavesnica.conf ostree-prepare-root kbd/keymaps/xkb/sk.map usr/bin/yuto-disk dracut-initqueue.service.d/yuto-disk.conf system.conf.d/10-yuto.conf; do grep -q "$x" <<<"$OBSAH" || { echo "CHYBA: v initramfs chýba $x"; exit 1; }; done
# aj s firmvérom by pridali vyše 100 MB ku každej verzii na zavádzacom oddiele a bez neho by kartu nechali v polovičnom stave
! grep -E '/(nvidia[^/]*|nouveau|nova_[^/]*|i915|xe|amdgpu|radeon)\.ko' <<<"$OBSAH" || { echo "CHYBA: v initramfs je ovládač grafiky"; exit 1; }
