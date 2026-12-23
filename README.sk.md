# YUTO OS 0.1

Linuxová distribúcia postavená okolo Claude Code. Stojí na Fedore 45 Atomic a prostredí GNOME, vlastné má prostredie, vzhľad, vrstvu pre Claude Code a inštaláciu.

**Systém pre dvoch.** Logo je Y z dvoch listov: ľavý si ty, pravý je Claude, tam, kde sa stretnú, je spoločná práca. Podľa toho sa správa všetko ostatné. Fialová je tvoja a systémová, hlinená sa objaví len tam, kde koná Claude.

![Plocha YUTO OS s otvoreným panelom Na ťahu](dokumenty/snimky/na-tahu.png)

*[English version](README.md)*

## V akom je stave

Verzia 0.1 je skorá ukážka.

- **Skúšaná je len vo virtuálnych počítačoch.** Na skutočnom ešte nebežala, takže ovládače grafiky, Wi‑Fi, Bluetooth a uspávanie overené nie sú.
- **Hotový súbor na stiahnutie zatiaľ nie je.** Systém si postavíš z tohto priečinka.

Neinštaluj ju na počítač, na ktorom je niečo, o čo nesmieš prísť.

## Vyskúšaj ju v okne

Nič sa neinštaluje a tvojho systému sa to nedotkne. Treba na to Linux s Podmanom, Dockerom a QEMU (vo Fedore `sudo dnf install qemu-kvm`), zapnutú virtualizáciu, asi 40 GB voľného miesta a dobrý internet. Prvá stavba sťahuje niekoľko GB.

```bash
./postav.sh obraz
```

```bash
./postav.sh disk
```

```bash
./vyskusaj.sh
```

- Prvé zapnutie sa opýta na jazyk, meno a heslo. Potom ťa privíta okno Vitaj a prihlási ťa do Claude Code. YUTO OS hovorí po slovensky, keď vyberieš slovenčinu, inak po anglicky.
- Skratky so Super patria tvojmu systému, kým nestlačíš **Ctrl+Alt+G**. GNOME sa prvý raz spýta, či to dovolíš: potvrď a stlač Ctrl+Alt+G ešte raz. Rovnako si ich vezmeš späť.
- Super + Esc si tvoje GNOME nechá vždy, preto Pauzu v okne skúšaj tlačidlom v hornej lište.
- Vypínaj ju v jej ponuke vpravo hore. Zavretie okna je ako vytiahnuť kábel.
- Virtuálka si všetko pamätá. Od začiatku začneš cez `./vyskusaj.sh --odznova`, a odznova začne aj vtedy, keď si postavíš nový disk.

## Nainštaluj ju na počítač

1. Postav inštalačný súbor cez `./postav.sh iso`. V aplikácii Fedora Media Writer potom vyber vlastný obraz `vystup/yuto-os-0.1.iso` a zapíš ho na USB kľúč aspoň s 8 GB. Kľúč sa pritom vymaže.
2. Naštartuj počítač z kľúča. YUTO OS sa spustí rovno z neho a dá sa vyskúšať. Po anglicky ho pustí riadok **YUTO OS in English**.
3. Klikni na **Nainštalovať** a vyber disk.

**Voľba celého disku ho vymaže.** Predtým si zálohuj, čo na ňom máš, a radšej použi disk, na ktorom nič nie je.

Systém na inom disku ostane, ako je. Windows sa po zapnutí ukáže v ponuke pod YUTO OS a máš šesť sekúnd na výber. Ostatné systémy spustíš z ponuky dosky (zvyčajne F8, F11 alebo F12).

So Secure Boot sa ovládač NVIDIA nenačíta, lebo modul je podpísaný kľúčom projektu Universal Blue. Secure Boot nechaj vypnutý.

## Nahraď ňou Fedoru

Keď je na disku Fedora Workstation, YUTO OS sa vie nainštalovať namiesto nej. Súbory, účet aj s heslom, siete, tlačiarne a aplikácie z Flathubu ostanú. Windows ostane, ako je, aj keď štartuje z toho istého disku. Fedora sa nezmaže: odloží sa vedľa a dá sa k nej vrátiť.

1. Skopíruj si inam to, o čo nesmieš prísť. Výmena súbory nemaže, no každý zásah do disku sa môže pokaziť.
2. Naštartuj počítač z kľúča ako vyššie, zvoľ **Najprv vyskúšať** a presvedč sa, že ide obraz, zvuk a internet.
3. Otvor inštalátor z doku, daj **Ďalej** a klikni na **Zmeniť cieľ**. Predvolený nie je žiadny disk. Vyber ten, pri ktorom je „Aktuálne nainštalované: Fedora Linux“. Riaď sa menom disku, nie písmenami ako sda.
4. Nechaj vybrané **Nahradiť Fedoru**. Na poslednej strane musí byť veta „Fedora Linux ostane odložená na tom istom disku“ a nikde slovo „odstrániť“.
5. Potvrď to. Trvá to asi tri minúty, z pomalšieho kľúča dlhšie. Potom klikni na **Reštartovať** a kľúč vytiahni.

Prihlásiš sa heslom, ktoré máš teraz. V ponuke po zapnutí je YUTO OS, Windows aj odložená Fedora.

- **Čo sa neprenesie:** programy nainštalované cez `dnf` a údaje, ktoré neležia v domovskom priečinku, napríklad zväzky Dockera. Okno Vitaj ti ich ukáže a Claude ich na požiadanie doplní.
- **Späť k Fedore:** vyber ju v ponuke po zapnutí a v jej termináli napíš `sudo naspat-na-fedoru`. Vráti sa taká, aká bola.
- **Keď inštalácia zlyhá,** okno povie prečo. Ukonči ho a YUTO OS hneď ponúkne **Vrátiť Fedoru**.
- **Keď uprostred vypadne prúd,** počítač môže ostať stáť na čiernej obrazovke s nápisom `grub>`. Spusti ho cez ponuku dosky znova z kľúča, ponuka na vrátenie Fedory sa ukáže sama.
- **Keď už Fedoru nechceš,** napíš v YUTO OS `yuto fedora zmaz`. Späť sa potom už ísť nedá.

Platí to pre Fedoru rozdelenú tak, ako to robí jej inštalátor (UEFI, btrfs, `/boot` v ext4), a na disku treba 30 GB voľných. Keď niečo z toho nesedí, inštalátor nič nezmení a povie prečo.

## Ako sa ovláda

| Čo | Ako |
|---|---|
| **Zadanie**: povieš vetu a Claude začne pracovať na pozadí. Nájde aj aplikácie a súbory | Super + medzerník |
| **Na ťahu**: kto je na rade. Klik na lístky v hornej lište ukáže všetky práce | Super + T |
| **Pauza**: zmrazí všetko, čo Claude robí. Druhé stlačenie to pustí | Super + Esc |
| **Povolenie**: práva správcu vždy cez okno s dôvodom, presným príkazom a tvojím heslom | otvorí sa samo |
| **Projekty**: každý má vlastnú plochu a kartu v hornej lište. Zadanie, Terminál aj Súbory na nej začínajú v ňom | tlačidlo + |
| **Návrat**: verzie systému, rozdiely medzi nimi a cesta späť | aplikácia Návrat |
| **Denník**: čo sa zadalo, dokončilo, povolilo a zmenilo | aplikácia Denník |

Rovnaký návod je aj v systéme v aplikácii **Pomocník** a v Nastaveniach či v Súboroch ho otvorí F1. V termináli to isté robí príkaz `yuto`, zoznam ukáže `yuto pomoc`.

V okne s Claude Code dá **Shift+Enter** nový riadok bez odoslania. Snímku obrazovky (Print Screen) mu vložíš cez **Ctrl+V** a súbory do okna pretiahneš myšou.

Keď vypadne internet, rozrobená práca naň počká. Ak sa ho nedočká, panel to povie a ty ju pustíš ďalej tlačidlom **Pokračovať**.

To isté platí, keď počítač vypneš alebo sa odhlásiš uprostred práce. Okno pri vypnutí ťa na ňu upozorní a po ďalšom prihlásení ju nájdeš v paneli aj s otázkou, ktorá čaká na odpoveď.

### Systém sa mení vetou

Bežiaci systém sa neprepisuje. Povieš napríklad „chcem tlačiareň“, Claude upraví recept v `~/Projekty/System`, ty heslom potvrdíš presné znenie zmeny a vedľa bežiaceho systému sa postaví nová verzia. Spustí sa po reštarte, predošlá ostane uložená.

Prvá zmena si najprv skopíruje celý systém (asi 8 GB na disku a dve až tri minúty), každá ďalšia je hotová zhruba za pol minúty a čas, kým sa stiahnu nové programy.

Keby sa nová verzia nedostala až na plochu, pri ďalšom zapnutí ti počítač sám ponúkne predošlú. Ponuku verzií vyvoláš aj sám: hneď po zapnutí stlač Esc.

Aktualizácia je to isté: v Návrate **Aktualizovať systém**, alebo `yuto obnov`. Stiahne čerstvú Fedoru, ovládače a programy (asi 3 GB) a postaví z nich novú verziu. Sám od seba sa systém nemení nikdy. Keď je Fedora pod ním staršia než dva týždne, ticho ti to pripomenie panel Na ťahu a krížikom to o týždeň odložíš. Ak chceš novší len Claude Code, povedz mu to, je to zmena systému ako každá iná.

## Čo je odkiaľ

| Časť | Odkiaľ |
|---|---|
| Jadro, GNOME, programy | Fedora 45 (`silverblue:45`) |
| Ovládač NVIDIA | modul jadra hotový z Universal Blue (`akmods-nvidia-open`), ostatné z negativo17 |
| Claude Code | oficiálny repozitár Anthropicu, bez úprav |
| Kodek H.264 (MP4, videá na webe) | OpenH264 v zostavení od Cisca, z repozitára, na ktorý odkazuje Fedora |
| Prostredie, aplikácie, služby, vzhľad, zvuky, inštalácia | tento priečinok |
| Písmo | Playfair Display, Atkinson Hyperlegible (licencia OFL) |
| Slovenčina | GNOME a Fedora, chýbajúcich 670 viet a celý Pomocník z tohto priečinka |
| Angličtina | GNOME a Fedora, texty YUTO OS a celý Pomocník z tohto priečinka |

Video HEVC, v ktorom natáča iPhone, Fedora pre patenty nedodáva. Pomôže VLC z aplikácie Softvér, to si kodeky nesie so sebou.

YUTO OS nevydal Anthropic ani Fedora. Claude aj Anthropic sú ochranné známky spoločnosti Anthropic, preto nie sú v názve systému, v názvoch funkcií ani v logu. Do Claude Code sa každý prihlasuje vlastným účtom.

## Čo je v ktorom priečinku

Celý systém je tento priečinok, výsledky stavby sa ukladajú do `vystup/`. `disk` a `iso` púšťajú kontajner s právami správcu, lebo delia a formátujú disk v súbore. Ikony, kurzory, tapety a zvuky kreslí `./postav.sh vzhlad` (treba `python3` s balíkmi cairo, PIL, numpy, fontTools a skia-pathops a program `grub2-mkfont`), testy spustí `./postav.sh test`.

| Priečinok | Obsah |
|---|---|
| `Containerfile`, `stavba/` | recept systému a kroky, ktoré ho skladajú; `stavba/preklad/` dopĺňa slovenčinu, `stavba/pomocnik.md` je návod v systéme |
| `Containerfile.iso`, `nazivo/` | inštalačné médium |
| `system/` | aplikácie, služby, rozšírenie prostredia a nastavenia tak, ako ležia v systéme; anglický slovník je v `system/usr/share/yuto/jazyk/` |
| `vzhlad/` | program, ktorý kreslí celý vzhľad |
| `testy/` | jednotkové testy a ovládanie skúšobnej virtuálky |
| `dokumenty/` | snímky obrazovky |

## Licencia

Vlastný kód, vzhľad, zvuky a texty YUTO OS sú slobodný softvér pod licenciou [GNU GPL](LICENSE), verzia 3 alebo novšia. Písmo Playfair Display vo `vzhlad/` má licenciu [SIL Open Font License](vzhlad/pismo/OFL.txt).

Čo sa sťahuje pri stavbe, má licenciu vlastnú. Ovládač NVIDIA a Claude Code nie sú otvorený softvér a pre Claude Code platia [podmienky Anthropicu](https://code.claude.com/docs/en/legal-and-compliance). Keby si chcel šíriť hotový obraz alebo ISO, pozri si najprv podmienky Claude Code a [kodeku OpenH264](https://www.openh264.org/BINARY_LICENSE.txt).
