# Systém

Tento projekt je recept YUTO OS na tomto počítači. Nemení sa ním bežiaci systém: `yuto postav "čo sa zmenilo"` z neho postaví novú verziu, ktorá sa spustí po reštarte. Stará verzia ostane v Návrate.

- `FROM localhost/yuto-os:zaklad` musí ostať. Pod ním je celý YUTO OS, jeho zdrojový kód je v `/usr/share/yuto/zdroj`.
- Programy: `RUN dnf -y install názov && dnf clean all`. Názov si over cez `dnf search` alebo `dnf info`, tie práva správcu nepotrebujú.
- Novšia verzia jedného programu, napríklad Claude Code: zisti ju cez `dnf repoquery --latest-limit=1 --qf '%{version}\n' claude-code` a do receptu daj presné číslo, `RUN dnf -y install claude-code-VERZIA && dnf clean all`. Riadok bez čísla by sa zobral z predošlej stavby a nič by nezmenil.
- Príkaz z npm pre všetkých: `RUN npm install -g --prefix=/usr názov`. Bez `--prefix` by skončil mimo systému a zmizol.
- Vlastné súbory daj do tohto priečinka a pridaj ich cez `COPY`. Nastavenia patria do `/etc` alebo `/usr/lib`, nie do `/var` ani do domovského priečinka.
- Službu zapneš cez `RUN systemctl enable názov.service`.
- Posledný riadok nech je `RUN bootc container lint`.
- Do receptu nepatria heslá ani kľúče: verziu systému si prečíta každý, kto sa k počítaču prihlási.
- Stavba trvá niekoľko minút, prvá najdlhšie. Daj príkazu `yuto postav` najdlhší povolený čas, aby sa neprerušil v polovici.
- Popis pre `yuto postav` píš jazykom človeka ako výsledok: „Tlačiareň v pracovni“, nie „pridaný hplip“.
- Keď sa stavba nepodarí, prečítaj posledné riadky, ktoré `yuto postav` vypíše, oprav recept a skús to znova. Bežiacemu systému sa nič nestane.

## Keď YUTO OS nahradil Fedoru

Platí, len keď existuje `/var/lib/yuto/fedora/stav.json`. Celá stará Fedora je potom v `/var/stara-fedora`, len na čítanie, a `yuto fedora` povie, čo sa prenieslo a čo ostalo v nej.

- **Programy, ktoré tu chýbajú**, sú v `/var/lib/yuto/fedora/programy.txt` (názov, repozitár), zapnuté služby v `sluzby.txt`. Najprv over, čo tu už má náhradu a čo je na Flathube. Do receptu daj len zvyšok, a to naraz v jednom riadku `RUN`.
- **Cudzí repozitár**: súbor je v `/var/stara-fedora/etc/yum.repos.d`, kľúč v `/var/stara-fedora/etc/pki/rpm-gpg`. Skopíruj ich do tohto priečinka a pridaj cez `COPY`.
- **Údaje programov** (zväzky Dockera, modely Ollama, knižnica Jellyfin): najprv dostaň program do systému. Po reštarte jeho službu zastav a údaje skopíruj z `/var/stara-fedora` cez `yuto spravca` príkazom `cp -a --reflink=auto`, potom `restorecon -R` na nové miesto. Na tom istom disku kópia nezaberie nič navyše.
- **Zmazať ju** smieš, len keď o to človek výslovne požiada: `yuto fedora zmaz`. Predtým mu povedz, čo v nej ešte ostalo. Späť k nej sa potom už vrátiť nedá.
