#!/usr/bin/bash
# YUTO OS: skladanie systému. Nič z toho nemení počítač, na ktorom beží; výsledky sú v priečinku vystup.
#   ./postav.sh vzhlad   nakreslí ikony, kurzory, tapety, zvuky a témy (treba python3 s cairo, PIL, numpy, fontTools a skia-pathops)
#   ./postav.sh obraz    zostaví obraz systému (podman)
#   ./postav.sh disk     z obrazu spraví disk pre virtuálku (docker s právami správcu)
#   ./postav.sh iso      z obrazu spraví inštalačné médium (docker s právami správcu)
#   ./postav.sh test     spustí jednotkové testy
# YUTO OS: building the system. None of this changes the computer it runs on; the results go to the vystup folder.
#   ./postav.sh art      draws the icons, cursors, wallpapers, sounds and themes (needs python3 with cairo, PIL, numpy, fontTools and skia-pathops)
#   ./postav.sh image    builds the system image (podman)
#   ./postav.sh disk     turns the image into a disk for a virtual machine (docker with administrator rights)
#   ./postav.sh iso      turns the image into an installer (docker with administrator rights)
#   ./postav.sh test     runs the unit tests
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
. system/usr/lib/yuto/verzia
OBRAZ=localhost/yuto-os:$VERZIA INSTALATOR=localhost/yuto-instalator:$VERZIA NASTROJ=ghcr.io/osbuild/image-builder-cli:latest SKLAD=yuto-os-sklad

nastroj() { docker run --rm "$@"; }
do_skladu() {      # image-builder číta obrazy len z úložiska správcu, preto má v dockeri vlastné
  local tu tam; tu=$(podman image inspect -f '{{.Id}}' "$1"); tam=$(nastroj -v $SKLAD:/var/lib/containers/storage --privileged --entrypoint podman $NASTROJ image inspect -f '{{.Id}}' "$1" 2>/dev/null || true)
  [ "$tu" = "$tam" ] && return
  podman save --format oci-archive "$1" | nastroj -i -v $SKLAD:/var/lib/containers/storage --privileged --security-opt label=type:unconfined_t --entrypoint bash $NASTROJ -c "cat > /var/tmp/o.tar && skopeo copy -q oci-archive:/var/tmp/o.tar containers-storage:$1 && podman image prune -f >/dev/null"
}
sprav() {          # sprav DRUH NÁZOV_SÚBORU ďalšie prepínače…
  mkdir -p vystup; local druh=$1 meno=$2; shift 2
  nastroj --privileged --security-opt label=type:unconfined_t -v $SKLAD:/var/lib/containers/storage -v yuto-os-osbuild:/var/cache/image-builder -v "$PWD/vystup":/von --entrypoint bash $NASTROJ -c \
    "set -e; image-builder build --progress verbose --output-dir /von/tmp --output-name yuto ${*} $druh; mv -f \$(find /von/tmp -type f \( -name '*.qcow2' -o -name '*.iso' \) | head -1) /von/$meno; rm -rf /von/tmp; chown $(id -u):$(id -g) /von/$meno"
  ls -lh "vystup/$meno"
}
case ${1:-} in
  vzhlad|art) cd vzhlad && python3 vyrob.py ;;
  obraz|image) podman build -t "$OBRAZ" . ;;
  disk) do_skladu "$OBRAZ"; sprav qcow2 yuto-os-$VERZIA.qcow2 --bootc-ref "$OBRAZ" --bootc-default-fs btrfs --image-size "60GiB" ;;
  iso) podman build -t "$INSTALATOR" -f Containerfile.iso --build-arg OBRAZ="$OBRAZ" . ; do_skladu "$OBRAZ"; do_skladu "$INSTALATOR"
       sprav generic-iso yuto-os-$VERZIA.iso --bootc-ref "$INSTALATOR" --bootc-installer-payload-ref "$OBRAZ" --bootc-default-fs btrfs ;;
  test) cd testy && python3 -m unittest -q ;;
  *) [[ ${LC_ALL:-${LC_MESSAGES:-${LANG:-}}} == sk* ]] && sed -n '2,7p' "$0" || sed -n '8,13p' "$0"; exit 1 ;;
esac
