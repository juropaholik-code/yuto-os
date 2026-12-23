# Do počítača sa nainštaluje presne ten obraz, ktorý je na tomto médiu; sieť na to netreba.
bootc --source-imgref containers-storage:@OBRAZ@ --target-imgref @OBRAZ@

# bez internetu by inak nechal New York; mesto si človek vyberie pri prvom spustení
timezone Europe/Bratislava --utc

%post --nochroot --log=/tmp/yuto-po-instalacii.log
set -x
D=${ANA_INSTALL_PATH:-/mnt/sysroot}
# jazyk a klávesnicu si už vypýtal inštalátor, prvé spustenie sa na ne druhýkrát nepýta
mkdir -p "$D/etc/gnome-initial-setup"
printf '[pages]\nskip=language;keyboard;software\n' > "$D/etc/gnome-initial-setup/vendor.conf"
# koreň je len na čítanie a pripája ho initramfs: riadok vo fstab by len zhodil systemd-remount-fs a s ním aj kompresiu,
# preto sa kompresia povie rovno jadru
sed -i '\|^[^#[:space:]]\+[[:space:]]\+/[[:space:]]|d' "$D/etc/fstab"
# denník má byť na disku už od prvého štartu; bez správnej značky by ho tam systém nesmel zapísať
mkdir -p "$D/var/log/journal"; chcon -R -t var_log_t "$D/var/log"; ls -ldZ "$D/var/log/journal"
# aj súbor s heslami prepísal inštalátor zvonka a nechal mu obyčajnú značku; za behu ju opraviť nesmie ani systemd-tmpfiles
chcon -u system_u -t shadow_t "$D"/etc/shadow "$D"/etc/shadow- "$D"/etc/gshadow "$D"/etc/gshadow-
B=/mnt/sysimage/boot          # inštalátor ho pripája len na čítanie
mount -o remount,rw "$B"
for z in "$B"/loader/entries/*.conf; do sed -i '/compress=/!s|rootflags=subvol=[^ ]*|&,compress=zstd:1|' "$z"; done
# Fedora, ktorú inštalátor pred prvou zmenou odložil: účet, siete, aplikácie, nastavenia a riadok v ponuke pri štarte
python3 -I /usr/lib/yuto/yuto/fedora.py prenes "$D" "$B"
/usr/libexec/yuto/dobry-start "$B" "$D"          # ponuka má vzhľad aj reč od prvého štartu
# heslo k disku sa má dať napísať klávesnicou, na ktorej vzniklo; slovenskú pozná štart sám od seba
k=$(sed -n 's/^KEYMAP="\?\([A-Za-z0-9_-]\+\)"\?$/\1/p' "$D/etc/vconsole.conf" | tail -1)
[ "${k:-sk}" = sk ] || for z in "$B"/loader/entries/*.conf; do sed -i "/rd\.vconsole\.keymap=/!s|^options .*|& rd.vconsole.keymap=$k|" "$z"; done
mount -o remount,ro "$B"
grep -h ^options "$B"/loader/entries/*.conf
%end
