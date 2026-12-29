#!/usr/bin/bash
# Prostredie YUTO OS v kontajneri, bez obrazovky (REC=en_US.UTF-8: po anglicky, K=meno: ďalšie naraz): ./plocha.sh start | nahraj | znova | foto subor.png | js 'kód' | scena meno | app príkaz | naozaj | verzie | dennik | stop
set -euo pipefail
K=${K:-yuto-skuska}; REC=${REC:-sk_SK.UTF-8}; Y=$(cd "$(dirname "$0")/.." && pwd); OBRAZ=${OBRAZ:-localhost/yuto-tema:latest}; ROZMER=${ROZMER:-1440x900}
root() { podman exec "$K" "$@"; }
ty() { timeout -k 2 "${LIMIT:-25}" podman exec -u yuto -w /home/yuto -e XDG_RUNTIME_DIR=/run/user/1000 -e DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus -e LANG=$REC "$K" "$@"; }
nahraj() {
  root bash -c 'set -e; cp -rT --preserve=mode,links --no-preserve=ownership /src/vzhlad/hotove /; cp -rT --preserve=mode,links /src/system /; cp -rT /src/testy/plocha/skuska@yuto.os /usr/share/gnome-shell/extensions/skuska@yuto.os
    install -m755 /src/testy/plocha/claude /usr/local/bin/skusobny-claude; chmod -R go+rX /usr/share/yuto /usr/lib/yuto /usr/share/gnome-shell; G=/usr/share/gnome-shell/gnome-shell-theme.gresource; [ -f "$G.povodny" ] || cp "$G" "$G.povodny"; bash /src/stavba/20-tema.sh "" "$G.povodny"; bash /src/stavba/50-nastavenia.sh
    glib-compile-schemas /usr/share/glib-2.0/schemas 2>/dev/null; [ ! -d /etc/dconf/db/distro.d ] || dconf update; systemctl daemon-reload'
}
case ${1:-} in
  start)
    podman rm -f "$K" >/dev/null 2>&1 || true
    # keď skúška beží priamo v YUTO OS, kontajner by podľa riadka jadra pripájal /var z jeho disku; bez tohto generátora to neskúša
    podman run -d --name "$K" --hostname yuto --systemd=always --cap-add=ALL --security-opt label=disable --security-opt seccomp=unconfined --security-opt unmask=ALL --shm-size=1g -v "$Y:/src:ro" -v /dev/null:/usr/lib/systemd/system-generators/ostree-system-generator:ro "$OBRAZ" /sbin/init --unit=multi-user.target >/dev/null
    for _ in $(seq 50); do root systemctl is-active -q dbus-broker 2>/dev/null && break; sleep .2; done
    root bash -c 'useradd -m -u 1000 -G wheel yuto 2>/dev/null; echo "yuto:yuto" | chpasswd; mkdir -p /var/lib/systemd/linger; touch /var/lib/systemd/linger/yuto'
    nahraj; root systemctl start user@1000; ty /src/testy/plocha/scena.py priprav; "$0" znova;;
  nahraj) nahraj;;
  znova)
    ty bash -c 'systemctl --user stop relacia.target 2>/dev/null; systemctl --user kill -s KILL plocha 2>/dev/null; systemctl --user stop plocha yutod 2>/dev/null; for _ in $(seq 30); do systemctl --user is-active -q plocha || break; sleep .1; done; rm -f /run/user/1000/gnome-shell-disable-extensions; systemctl --user reset-failed 2>/dev/null; mkdir -p ~/.config/systemd/user/yutod.service.d; printf "[Service]\nEnvironment=YUTO_CLAUDE=/usr/local/bin/skusobny-claude YUTO_CLAUDE_OBAL=/usr/local/bin/skusobny-claude\n" > ~/.config/systemd/user/yutod.service.d/skuska.conf; printf "[Unit]\nBindsTo=graphical-session.target\n" > ~/.config/systemd/user/relacia.target; systemctl --user daemon-reload
      gsettings set org.gnome.shell enabled-extensions "[\"skuska@yuto.os\"]"; gsettings set org.gnome.desktop.input-sources sources "[(\"xkb\", \"sk\")]"' || true
    ty systemd-run --user --quiet --unit=plocha --property=ExitType=main --property=TimeoutStopSec=2 -E XDG_SESSION_TYPE=wayland -E XDG_CURRENT_DESKTOP=YUTO:GNOME -E XDG_SESSION_DESKTOP=yuto -E LANG=$REC -E LIBGL_ALWAYS_SOFTWARE=1 -E __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json gnome-shell --headless --wayland-display=wayland-0 --virtual-monitor "$ROZMER" --mode="${REZIM:-yuto}"
    for _ in $(seq 60); do ty gdbus introspect --session -d org.gnome.Shell -o /os/yuto/Skuska >/dev/null 2>&1 && break; sleep .25; done
    ty systemctl --user set-environment YUTO_CLAUDE_OBAL=/usr/local/bin/skusobny-claude YUTO_CLAUDE=/usr/local/bin/skusobny-claude WAYLAND_DISPLAY=wayland-0 XDG_CURRENT_DESKTOP=YUTO:GNOME XDG_SESSION_TYPE=wayland LANG=$REC LIBGL_ALWAYS_SOFTWARE=1 __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json; ty systemctl --user start relacia.target yutod || true; sleep 1.5;;
  foto) ty gdbus call --session -d org.gnome.Shell -o /org/gnome/Shell/Screenshot -m org.gnome.Shell.Screenshot.Screenshot false false /tmp/foto.png >/dev/null; podman cp "$K:/tmp/foto.png" "$2" >/dev/null ;;
  js) ty busctl --user --timeout=20 --json=short call org.gnome.Shell /os/yuto/Skuska os.yuto.Skuska Js s "$2" | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"][0])';;
  scena) shift; ty /src/testy/plocha/scena.py "$@"; sleep .4;;
  dennik) ty journalctl --user -b --no-pager -o cat -u plocha -u yutod -u 'app-skuska-*' "${@:2}";;
  app) shift; ty systemd-run --user --quiet --collect --unit="app-skuska-$RANDOM" -- "$@";;
  naozaj)      # skutočný Claude Code s vymysleným API; kontajner sa najprv odpojí od siete
    root bash -c 'for i in $(ls /sys/class/net | grep -v "^lo$"); do ip link set "$i" down; done; ! timeout 3 bash -c "</dev/tcp/1.1.1.1/443" 2>/dev/null || { echo "sieť stále ide von"; exit 1; }'
    ty bash -c 'V="YUTO_CLAUDE_OBAL=/usr/libexec/yuto/bin/claude YUTO_CLAUDE=/usr/bin/claude ANTHROPIC_BASE_URL=http://127.0.0.1:8787 ANTHROPIC_AUTH_TOKEN=skuska CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"; systemctl --user set-environment $V; rm -f ~/.config/systemd/user/yutod.service.d/skuska.conf; systemctl --user daemon-reload
      systemctl --user is-active -q api || systemd-run --user --quiet --unit=api /src/testy/plocha/api.py; systemctl --user restart yutod; printf "import { useState } from \"react\"\n\nconst [trieda, setTrieda] = useState(null)\nconst hodiny = vsetky.filter(jeTrieda)\n" > ~/Projekty/Rozvrh/Filter.tsx';;
  verzie) root /src/testy/plocha/verzie.py; root systemctl stop yuto-spravca 2>/dev/null || true;;      # vymyslené verzie systému; bootc a podman sú napodobeniny, heslo netreba
  ty) shift; ty "$@";;
  root) shift; root "$@";;
  stop) podman rm -f "$K" >/dev/null;;
  *) sed -n 2p "$0";;
esac
