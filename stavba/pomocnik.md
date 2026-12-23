Obsah aplikácie Pomocník. Stránky z neho spraví stavba/pomocnik.py. Na stránky v skupine „nastavenia“ odkazujú aplikácie
klávesom F1, preto sa ich označenie nesmie meniť.

# index · YUTO OS
> Ako sa ovláda systém pre dvoch
Ľavý list si ty, pravý je Claude. Povieš, čo treba, Claude to urobí a systém ti vždy ukáže, kto je práve na ťahu.
== claude · Claude a ty
== system · Systém
== nastavenia · Nastavenia a zariadenia

# zadanie · Zadaj Claudovi prácu
@ claude
> Jedna veta stačí, práca začne na pozadí
Stlač [Super]+[medzerník], napíš, čo treba, a potvrď klávesom [Enter]. Super je kláves s logom Windows, na Macu Command.

- Pod riadkom vyberieš projekt, v ktorom sa má pracovať. Na ploche projektu je vybraný on.
- Jedno slovo nájde aj aplikáciu, súbor alebo projekt.
- Keď Claude skončí alebo sa potrebuje opýtať, uvidíš to v paneli [[na-tahu]].

# na-tahu · Kto je na ťahu
@ claude
> Čo Claude robí, čo čaká na teba a čo je hotové
Lístky v strede hornej lišty ukazujú, kto je na rade. Klikni na ne alebo stlač [Super]+[T].

- **Čaká na teba**: otázka, plán alebo krok, ktorý mu máš dovoliť. Odpovieš rovno v paneli.
- **Claude pracuje**: čo práve beží. Práca pokračuje, aj keď panel zavrieš.
- **Hotové**: výsledky. Krížikom ich z panela skryješ, v [[dennik|Denníku]] ostanú.

# povolenie · Práva správcu
@ claude
> Systém sa nezmení bez tvojho hesla
Keď Claude alebo program potrebuje práva správcu, otvorí sa okno **Povolenie**. Pri Claudovi v ňom stojí dôvod ľudskou rečou a presný príkaz, ktorý sa vykoná.

Prečítaj si ich a zadaj heslo. Keď im nerozumieš alebo ich nečakáš, okno zavri: nevykoná sa nič.

# pauza · Zastav všetko
@ claude
> Claude zamrzne tam, kde práve je
Stlač [Super]+[Esc] alebo klikni na pauzu v hornej lište. Claude aj všetko, čo spustil, sa zastaví uprostred práce.

Druhé stlačenie to pustí ďalej, nič sa nestratí.

# projekty · Projekty a plochy
@ claude
> Každý projekt je priečinok s vlastnou plochou
Karty vľavo hore sú plochy. **Domov** je vždy prvá, každý projekt má svoju. Nový založíš tlačidlom **+**.

- Zadanie, Terminál aj Súbory na ploche projektu začínajú v jeho priečinku.
- Priečinky ležia v `~/Projekty`, v Súboroch majú záložku **Projekty**.
- Vedľajšiu plochu ukáže [Super]+[Page Up] a [Super]+[Page Down].

# terminal · Claude Code v termináli
@ claude
> Príkazy a Claude Code v kartách vedľa seba
- [Ctrl]+[Shift]+[Enter] otvorí kartu s Claude Code v priečinku, v ktorom práve si.
- [Shift]+[Enter] dá v Claude Code nový riadok bez odoslania.
- Snímku obrazovky mu vložíš cez [Ctrl]+[V], súbory do okna pretiahneš myšou.
- `yuto` povie, čo sa deje, `yuto pomoc` vypíše všetko, čo ten príkaz vie.

# dennik · Čo sa v ktorý deň urobilo
@ claude
> Zadania, výsledky, povolenia a zmeny systému
Otvor aplikáciu **Denník** a vyber deň. Kliknutím na prácu uvidíš, ako dopadla, a môžeš v nej pokračovať.

# ucet · Účet Claude
@ claude
> Prihlásenie do Claude Code
Do Claude Code sa prihlasuješ vlastným účtom v aplikácii **Vitaj**. Bez neho zadanie počká a prihlásenie sa otvorí samo.

YUTO OS nevydal Anthropic. Účet, jeho limity aj ceny spravuje [claude.ai](https://claude.ai).

# skratky · Klávesové skratky
@ system
> Najdôležitejšie klávesy na jednom mieste
| Zadať prácu | [Super]+[medzerník] |
| Kto je na ťahu | [Super]+[T] |
| Zastaviť alebo pustiť Clauda | [Super]+[Esc] |
| Prehľad okien | [Super] |
| Všetky aplikácie | [Super]+[A] |
| Prepnúť aplikáciu | [Super]+[Tab] |
| Okno na polovicu obrazovky | [Super]+[←] a [Super]+[→] |
| Okno na celú obrazovku a späť | [Super]+[↑] a [Super]+[↓] |
| Zavrieť okno | [Alt]+[F4] |
| Vedľajšia plocha | [Super]+[Page Up] a [Super]+[Page Down] |
| Snímka obrazovky | [Print Screen] |
| Nahrať obrazovku | [Ctrl]+[Alt]+[Shift]+[R] |
| Prepnúť klávesnicu | [Super]+[Shift]+[medzerník] |
| Zamknúť | [Super]+[L] |

# zmena · Zmeň systém vetou
@ system
> Nový program či nastavenie príde ako nová verzia
Povedz Claudovi napríklad „chcem tlačiareň“. Upraví recept systému v `~/Projekty/System`, ty heslom potvrdíš presné znenie zmeny a vedľa bežiaceho systému sa postaví nová verzia.

Spustí sa po reštarte. Predošlá ostane uložená a dá sa k nej [[navrat|vrátiť]].

Prvá zmena trvá dve až tri minúty a na disku zaberie asi 8 GB. Každá ďalšia je hotová zhruba za pol minúty a čas, kým sa stiahnu nové programy.

# navrat · Vráť sa k staršej verzii
@ system
> Tvoje súbory pritom ostanú, ako sú
1. Otvor aplikáciu **Návrat** a vyber verziu.
2. Klikni na **Vrátiť systém sem** a potvrď to heslom.
3. Reštartuj počítač.

Keby sa nová verzia nedostala až na plochu, počítač ti pri ďalšom zapnutí ponúkne predošlú. Ponuku verzií otvorí aj [Esc] hneď po zapnutí.

# aktualizacie · Aktualizuj systém
@ system
> Čerstvá Fedora, ovládače a programy naraz
V aplikácii **Návrat** klikni na **Aktualizovať systém**. Stiahne sa asi 3 GB a postaví sa nová verzia, ktorá sa spustí po reštarte.

Systém sa nikdy nemení sám od seba. Po dvoch týždňoch ti aktualizáciu pripomenie panel [[na-tahu]].

# programy · Pridaj programy
@ system
> Bežné aplikácie, súčasti systému a nástroje do terminálu
- Bežné aplikácie nájdeš v aplikácii **Softvér**. Sú z Flathubu, aktualizujú sa samy a systém sa nimi nemení.
- O to, čo tam nie je, povedz Claudovi. Pridá to do [[zmena|novej verzie systému]].
- Nástroje do terminálu nainštaluje `npm install -g` alebo `uv tool install` aj bez hesla.

# fedora · Čo ostalo v starej Fedore
@ system
> Ako z nej niečo preniesť, vrátiť sa k nej alebo ju zmazať
Keď YUTO OS nahradil Fedoru, tvoje súbory, účet, siete a aplikácie z Flathubu ostali. Samotná Fedora je odložená na tom istom disku. Čo sa z nej neprenieslo, vypíše v termináli príkaz `yuto fedora`.

- **Chýba ti program**: povedz Claudovi, ktorý chceš. Zoznam tých, ktoré si vo Fedore mal, si nájde sám.
- **Chýbajú ti údaje programu**, napríklad databázy z Dockera: povedz Claudovi, aby ich preniesol. Stará Fedora je v priečinku `/var/stara-fedora`, len na čítanie.
- **Chceš ju na chvíľu spustiť**: vyber ju v ponuke po zapnutí. Domovský priečinok má spoločný s YUTO OS.
- **Chceš sa k nej vrátiť**: spusti ju a v jej termináli napíš `sudo naspat-na-fedoru`. YUTO OS zmizne, tvoje súbory ostanú.
- **Už ju nechceš**: napíš `yuto fedora zmaz`. Uvoľní sa miesto na disku, no späť sa už nedá ísť.

Priečinky sa volajú tak ako predtým. Ak boli po anglicky, projekty máš v `~/Projects`.

# problemy · Keď niečo nejde
@ system
> Internet, video, grafika a verzia, ktorá sa nespustí
**Vypadol internet.** Rozrobená práca naň počká. Ak sa ho nedočká, pustíš ju ďalej v paneli [[na-tahu]] tlačidlom **Pokračovať**.

**Nová verzia systému sa nespustila.** Zapni počítač znova, ponúkne ti predošlú.

**V počítači je aj iný systém.** Po zapnutí sa na šesť sekúnd ukáže ponuka, v ktorej je pod YUTO OS aj Windows a [[fedora|odložená Fedora]]. Šípkami vyber systém a stlač [Enter]. Ostatné systémy sú v ponuke dosky, zvyčajne cez [F8], [F11] alebo [F12].

**Video z iPhonu sa neprehrá.** Formát HEVC Fedora nedodáva. Nainštaluj si zo Softvéru prehrávač VLC, ten si ho nesie so sebou.

**Karta NVIDIA nejde naplno.** Vypni v nastaveniach počítača (BIOS) Secure Boot, inak sa jej ovládač nenačíta.

# prefs · Nastavenia
@ nastavenia
> Kde sa čo mení
Nastavenia otvoríš z doku alebo ozubeným kolieskom v ponuke vpravo hore. Hľadať sa v nich dá písaním.

Keď nevieš, kde niečo je, povedz to Claudovi: [Super]+[medzerník].

# look-background · Pozadie, deň a noc
@ nastavenia
> Papierová krajina má dve tváre
Deň a noc prepína slnko alebo mesiac v hornej lište. Pozadie zmeníš v Nastaveniach, časť **Vzhľad**.

# net · Sieť a internet
@ nastavenia
> Kábel, VPN a mobilná sieť
Kábel stačí zapojiť. VPN a ručné nastavenia sú v Nastaveniach, časť **Sieť**.

# net-wireless · Wi-Fi
@ nastavenia
> Pripojenie bez kábla
Klikni na ikony vpravo hore, vyber **Wi-Fi** a svoju sieť. Uložené siete a prístupový bod nájdeš v Nastaveniach, časť **Wi-Fi**.

# bluetooth · Bluetooth
@ nastavenia
> Slúchadlá, myši a klávesnice
Zapni zariadeniu párovanie a vyber ho v Nastaveniach, časť **Bluetooth**. Nabudúce sa pripojí samo.

# prefs-display · Obrazovky
@ nastavenia
> Rozlíšenie, mierka a viac monitorov
V Nastaveniach, časť **Displeje**, presunieš obrazovky tak, ako stoja na stole, a vyberieš hlavnú. Keď je písmo primalé, zväčši mierku.

# media · Zvuk a video
@ nastavenia
> Hlasitosť, výstup a mikrofón
Hlasitosť aj výstup zmeníš v ponuke vpravo hore. Mikrofón a zvuky systému sú v Nastaveniach, časť **Zvuk**.

Prehrávače sú v doku a medzi aplikáciami. Keď sa video neprehrá, pozri [[problemy]].

# keyboard · Klávesnica
@ nastavenia
> Rozloženie a vlastné skratky
Rozloženie pridáš v Nastaveniach, časť **Klávesnica**, a prepneš ho cez [Super]+[Shift]+[medzerník]. Na tom istom mieste zmeníš aj [[skratky]].

# mouse · Myš a touchpad
@ nastavenia
> Rýchlosť, smer a gestá
Rýchlosť ukazovateľa, smer posúvania a klepnutie namiesto kliknutia zmeníš v Nastaveniach, časť **Myš a touchpad**.

# power · Napájanie
@ nastavenia
> Šetrenie energie a uspanie
Kedy obrazovka zhasne a počítač zaspí, určíš v Nastaveniach, časť **Napájanie**. Kým Claude pracuje, počítač sám nezaspí.

# printing · Tlačiarne
@ nastavenia
> Pripojenie tlačiarne
Tlačiareň v sieti alebo na kábli pridáš v Nastaveniach, časť **Tlačiarne**. Ak jej chýba ovládač, povedz Claudovi, akú máš, a pridá ho do [[zmena|novej verzie systému]].

# files · Súbory
@ nastavenia
> Priečinky, hľadanie a záložky
Hľadať začneš písaním. Priečinok si pripneš do bočného panela, keď ho tam pretiahneš. Vymazané súbory čakajú v Koši.

# files-templates · Šablóny dokumentov
@ nastavenia
> Vlastné prázdne dokumenty
Súbor, ktorý uložíš do priečinka **Šablóny**, sa ponúkne v Súboroch pod pravým tlačidlom ako **Nový dokument**.

# disk · Disky
@ nastavenia
> Pripojenie, zdravie a formátovanie
Aplikácia **Disky** ukáže, čo je na ktorom disku a ako je na tom. Formátovanie z disku všetko vymaže, preto najprv skontroluj, ktorý je vybraný.

# prefs-sharing · Zdieľanie
@ nastavenia
> Súbory a obrazovka pre iné počítače
Zdieľanie súborov zapneš v Nastaveniach, časť **Zdieľanie**, vzdialenú plochu v časti **Systém**. Zapni ich len v sieti, ktorej veríš.

# accounts · Účty služieb
@ nastavenia
> Kalendár, kontakty a súbory z internetu
Účet pridáš v Nastaveniach, časť **Účty služieb**. Kalendár, Kontakty a Súbory ho potom použijú samy. Účet Claude sem nepatrí, ten má [[ucet|vlastné miesto]].

# contacts · Kontakty
@ nastavenia
> Adresár v počítači aj z tvojich účtov
Kontakty si aplikácia drží v počítači alebo ich berie z účtov, ktoré máš v časti [[accounts]].

# shell-notifications · Oznámenia
@ nastavenia
> Čo ťa smie vyrušiť
Prehľad oznámení otvorí [Super]+[V]. Pre jednotlivé aplikácie ich vypneš v Nastaveniach, časť **Oznámenia**. Tam je aj režim, v ktorom ťa nevyruší nič.

# shell-wellbeing · Čas pri obrazovke
@ nastavenia
> Prestávky a denný limit
Pripomienky prestávok a denný limit zapneš v Nastaveniach, časť **Starostlivosť o zdravie**.

# privacy · Súkromie
@ nastavenia
> Čo si systém pamätá a kto to vidí
V Nastaveniach, časť **Súkromie a bezpečnosť**, určíš, kto smie používať kameru, mikrofón a polohu a ako dlho si systém pamätá otvorené súbory.

Čo zadáš Claudovi, posiela Claude Code spoločnosti Anthropic pod tvojím účtom. YUTO OS sám tvoje údaje nikam neposiela.

# privacy-location · Poloha
@ nastavenia
> Ktoré aplikácie smú vedieť, kde si
Polohu zapneš a jednotlivým aplikáciám dovolíš v Nastaveniach, časť **Súkromie a bezpečnosť**.

# privacy-screen-lock · Zamknutie obrazovky
@ nastavenia
> Kedy sa obrazovka zamkne
Hneď ju zamkne [Super]+[L]. Kedy sa zamkne sama, určíš v Nastaveniach, časť **Súkromie a bezpečnosť**. Claude pracuje ďalej aj za zamknutou obrazovkou.

# a11y · Zjednodušenie ovládania
@ nastavenia
> Zrak, sluch a ovládanie bez myši
Väčšie písmo, vysoký kontrast, lupu, čítačku obrazovky a ovládanie klávesnicou zapneš v Nastaveniach, časť **Zjednodušenie ovládania**.

# color · Správa farieb
@ nastavenia
> Aby farby na obrazovke sedeli
Farebný profil obrazovky či tlačiarne vyberieš v Nastaveniach, časť **Správa farieb**.

# color-whyimportant · Prečo sa farby líšia
@ nastavenia
> Každá obrazovka ukazuje farby inak
Tá istá fotka vyzerá na dvoch obrazovkách inak. Farebný profil hovorí systému, ako farby ukazuje tá tvoja, aby ich vedel vyrovnať. Potrebuješ ho najmä na úpravu fotiek a tlač.

# color-howtoimport · Pridaj farebný profil
@ nastavenia
> Súbor ICC od výrobcu
1. Otvor Nastavenia, časť **Správa farieb**, a vyber zariadenie.
2. Klikni na **Pridať profil** a vyber súbor s príponou `.icc` alebo `.icm`.

# wacom · Grafický tablet
@ nastavenia
> Pero, tlačidlá a mapovanie
Tablet pripoj a nastav v Nastaveniach, časť **Grafické tablety**. Pero, tlačidlá aj plocha, na ktorej kreslíš, sa dajú zmeniť.

# wacom-tablet-unknown · Neznámy tablet
@ nastavenia
> Tablet kreslí, ale nastaviť sa nedá
Systém tento model ešte nepozná. Kresliť sa s ním zvyčajne dá. Povedz Claudovi, aký tablet máš, a zistí, či preň existuje podpora.
