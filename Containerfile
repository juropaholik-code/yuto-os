# YUTO OS 0.1: celý systém ako jeden recept. Zostaví ho ./postav.sh obraz
ARG ZAKLAD=quay.io/fedora-ostree-desktops/silverblue:45
ARG NVIDIA=ghcr.io/ublue-os/akmods-nvidia-open:main-45

FROM ${ZAKLAD} AS fedora

# hotový ovládač NVIDIA. Značka main-45 patrí vždy najnovšiemu jadru a to vo Fedore ešte nemusí byť, preto sa vyberá podľa jadra, ktoré v nej naozaj je
FROM fedora AS nvidia
ARG NVIDIA
COPY stavba/05-ovladac.sh /tmp/stavba/
RUN bash /tmp/stavba/05-ovladac.sh "$NVIDIA" /ovladac

FROM fedora AS balicky
COPY stavba/10-balicky.sh /tmp/stavba/
RUN --mount=type=bind,from=nvidia,source=/ovladac/rpms,target=/tmp/nvidia-rpms --mount=type=cache,target=/var/cache/libdnf5 bash /tmp/stavba/10-balicky.sh
COPY stavba/15-kodeky.sh /tmp/stavba/
RUN --mount=type=cache,target=/var/cache/libdnf5 bash /tmp/stavba/15-kodeky.sh

# vzhľad Shellu sa prefarbuje z toho, ktorý je v obraze, aby sadol aj po aktualizácii
FROM balicky AS tema
RUN --mount=type=cache,target=/var/cache/libdnf5 dnf -y --setopt=install_weak_deps=False install glib2-devel
COPY stavba/20-tema.sh /zdroj/stavba/
COPY vzhlad/farby.py vzhlad/prihlasenie.css.in /zdroj/vzhlad/
RUN bash /zdroj/stavba/20-tema.sh /hotove

# štart počítača sa mení zriedka, no skladá sa dlho, preto má vlastnú vrstvu
FROM balicky AS start
COPY vzhlad/hotove/usr/share/plymouth/ /usr/share/plymouth/
COPY system/usr/lib/dracut/ /usr/lib/dracut/
COPY system/usr/lib/systemd/system.conf.d/ /usr/lib/systemd/system.conf.d/
COPY stavba/60-start.sh /tmp/stavba/
RUN bash /tmp/stavba/60-start.sh

# YUTO OS. Úplný zdroj ide do obrazu tiež: z neho si systém vie sám postaviť novšiu verziu.
FROM start
COPY vzhlad/hotove/ /
COPY system/ /
COPY --from=tema /hotove/ /
COPY . /usr/share/yuto/zdroj/
RUN --mount=type=tmpfs,target=/tmp --mount=type=tmpfs,target=/run bash /usr/share/yuto/zdroj/stavba/50-nastavenia.sh
RUN --mount=type=tmpfs,target=/tmp bash /usr/share/yuto/zdroj/stavba/70-upratanie.sh && bootc container lint
LABEL containers.bootc=1 ostree.bootable=1 org.opencontainers.image.title="YUTO OS" org.opencontainers.image.version=0.1 org.opencontainers.image.description="Fedora Atomic s vlastným prostredím pre prácu s Claude Code"
