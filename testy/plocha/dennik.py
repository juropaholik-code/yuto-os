#!/usr/bin/python3 -I
"""Vymyslený denník pre okno Denník; beží ako skúšobný používateľ a len v skúšobnom kontajneri."""
import datetime, json, os, sys
from pathlib import Path
if not os.path.exists("/run/.containerenv"): sys.exit("Toto patrí len do skúšobného kontajnera.")
K = Path.home() / ".local/share/yuto/dennik"; K.mkdir(parents=True, exist_ok=True); dnes = datetime.date.today(); H = str(Path.home())
def den(d, *z):
    with open(K / f"{dnes - datetime.timedelta(days=d)}.jsonl", "w") as f:
        for cas, projekt, rel, druh, text, detail, vysl in z: f.write(json.dumps({"cas": cas, "projekt": projekt, "relacia": rel, "druh": druh, "text": text, "detail": detail, "vysledok": vysl}, ensure_ascii=False) + "\n")
W, R, S = "Web obchod", "Rozvrh", "Systém"; A, B, C = "aaaaaaaa-1111", "bbbbbbbb-2222", "cccccccc-3333"
den(0, ("08:12:04", W, A, "zadanie", "Pridaj do košíka dopravu zadarmo od 50 eur", "", "ok"), ("08:12:40", W, A, "subor", "Upravil kosik.js", f"{H}/Projekty/Web obchod/src/kosik.js", "ok"), ("08:13:02", W, A, "subor", "Zapísal kosik.test.js", f"{H}/Projekty/Web obchod/test/kosik.test.js", "ok"),
    ("08:13:15", W, A, "prikaz", "Spustil testy košíka", "npm test -- kosik", "chyba"), ("08:14:20", W, A, "subor", "Upravil kosik.js", f"{H}/Projekty/Web obchod/src/kosik.js", "ok"), ("08:14:31", W, A, "prikaz", "Spustil testy košíka", "npm test -- kosik", "ok"), ("08:14:40", W, A, "hotovo", "Doprava zadarmo sa ráta od 50 € a testy prešli.", "", "ok"),
    ("08:35:00", S, C, "zadanie", "Chcem, aby fungovala tlačiareň v pracovni", "", "ok"), ("08:35:30", S, C, "web", "Hľadal na webe", "HP LaserJet M110w Fedora hplip", "ok"), ("08:36:10", S, C, "subor", "Upravil Containerfile", f"{H}/Projekty/System/Containerfile", "ok"), ("08:36:30", S, C, "povolenie", "Povolil si zmenu systému", "yuto postav", "ok"), ("08:36:40", S, C, "hotovo", "Nová verzia sa stavia, tlačiareň v nej už bude.", "", "ok"), ("08:40:11", S, "", "system", "Nová verzia: Tlačiareň v pracovni", "", "ok"),
    ("09:20:00", "Domov", "dddddddd-4444", "zadanie", "Zrýchli štart, ak sa dá", "", "ok"), ("09:20:20", "Domov", "dddddddd-4444", "prikaz", "Zistil, čo brzdí štart", "systemd-analyze blame | head -20", "ok"), ("09:21:00", "Domov", "dddddddd-4444", "spravca", "Vypnúť čakanie na sieť pri štarte", "systemctl disable NetworkManager-wait-online.service", "zamietnute"), ("09:21:10", "Domov", "dddddddd-4444", "hotovo", "Bez tvojho povolenia som nič nezmenil.", "", "ok"),
    ("10:36:00", R, B, "zadanie", "Pridaj do rozvrhu filter podľa učebne", "", "ok"), ("10:36:20", R, B, "subor", "Upravil rozvrh.py", f"{H}/Projekty/Rozvrh/rozvrh.py", "ok"), ("10:36:30", R, B, "hotovo", "V rozvrhu pribudol filter podľa učebne.", "", "ok"), ("10:37:44", R, B, "pauza", "Prerušil si Clauda", "", "ok"))
den(1, ("17:02:00", R, B, "zadanie", "Oprav posun hodín po zmene času", "", "ok"), ("17:03:00", R, B, "prikaz", "Našiel miesto, kde sa ráta čas", "rg -n 'timezone' rozvrh/", "ok"), ("17:04:00", R, B, "hotovo", "Hodiny sa už pri zmene času neposunú.", "", "ok"), ("18:20:00", S, "", "system", "Nová verzia: Čerstvá Fedora a programy", "", "ok"))
den(3, ("11:20:00", S, C, "zadanie", "Pridaj programy na strih videa", "", "ok"), ("11:21:00", S, C, "subor", "Upravil Containerfile", f"{H}/Projekty/System/Containerfile", "ok"), ("11:25:00", S, C, "hotovo", "Pridal som Kdenlive a FFmpeg.", "", "ok"))
den(12, ("09:10:00", W, A, "zadanie", "Založ projekt obchodu", "", "ok"), ("09:12:00", W, A, "hotovo", "Základ obchodu je hotový.", "", "ok"))
