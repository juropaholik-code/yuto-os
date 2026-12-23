import datetime
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from pomoc import *  # noqa: F401,F403
from yuto import prehlady as p

D = datetime.datetime
T = D(2026, 12, 22, 14, 5)
def ver(n, popis="x", stav="pripravena", **k): return {"verzia": n, "cas": D(2026, 12, 10 + n, 9, 0).timestamp(), "popis": popis, "autor": "claude", "zmeny": [], "stav": stav, "obraz": f"o:{n}", "teraz": False, "dalsia": False, "da_sa": True, **k}
def zaz(cas, druh, text="t", **k): return {"cas": cas, "projekt": "Rozvrh", "relacia": "r1", "druh": druh, "text": text, "detail": "", "vysledok": "ok", **k}

class TCas(unittest.TestCase):
    def test_den(self):
        d = lambda *a: p.nazov_dna(datetime.date(*a), T.date())
        self.assertEqual([d(2026, 12, 22), d(2026, 12, 21), d(2026, 12, 19), d(2026, 12, 15), d(2025, 1, 3)], ["Dnes", "Včera", "Sobota", "15. decembra", "3. januára 2025"])
    def test_datum(self): self.assertEqual(p.datum(datetime.date(2026, 12, 22), T.date()), "22. decembra"); self.assertEqual(p.datum(datetime.date(2025, 5, 1), T.date()), "1. mája 2025")
    def test_kedy(self): self.assertEqual([p.kedy(D(*a).timestamp(), T.timestamp()) for a in ((2026, 12, 22, 13, 40), (2026, 12, 21, 18, 20), (2026, 12, 19, 9, 5), (2025, 12, 12, 1, 1))], ["Dnes 13:40", "Včera 18:20", "19. decembra", "12. decembra 2025"])
    def test_hodiny_podla_nastaveni(self):
        self.assertEqual([p.hodiny(x) for x in ("20:10:18", "00:05:00", "zle:ne")], ["20:10", "00:05", "zle:n"])
        with mock.patch.object(p, "HODINY", "%-I:%M %p"): self.assertEqual([p.hodiny(x) for x in ("20:10:18", "00:05:00")] + [p.kedy(D(2026, 12, 22, 13, 40).timestamp(), T.timestamp())], ["8:10 PM", "12:05 AM", "Dnes 1:40 PM"])

class TNavrat(unittest.TestCase):
    def test_dozadu_zmizne(self):
        v = [ver(4, "Tlačiareň v pracovni", teraz=True), ver(3, "Pokazená", "zlyhala"), ver(2, "Programy na strih"), ver(1, "Prvá inštalácia")]
        self.assertEqual(p.prechod(v, 1), (["Tlačiareň v pracovni", "Programy na strih"], [])); self.assertEqual(p.prechod(v, 2), (["Tlačiareň v pracovni"], [])); self.assertEqual(p.prechod(v, 4), ([], []))
    def test_dopredu_pribudne(self): v = [ver(3, "C"), ver(2, "B"), ver(1, "A", teraz=True)]; self.assertEqual(p.prechod(v, 3), ([], ["C", "B"])); self.assertEqual(p.prechod([ver(2), ver(1)], 1), ([], []))
    def test_vymenovanie(self): self.assertEqual([p.vymenuj(list(x)) for x in ("", "A", "AB", "ABC", "ABCD", "ABCDEFGH")], ["", "A", "A, B", "A, B a ešte jedna zmena", "A, B a ešte 2 zmeny", "A, B a ešte 6 zmien"])
    def test_riadky(self):
        v = [ver(3, "Tlačiareň v pracovni", teraz=True), ver(2, "Programy na strih"), ver(1, "Prvá inštalácia")]; r = p.co_sa_stane(v, 2)
        self.assertEqual([x[1] for x in r], ["Zmizne", "Ostane", "Dá sa vziať späť"]); self.assertEqual(r[0][2], "Tlačiareň v pracovni"); self.assertIn("súbory", r[1][2])
        self.assertEqual([x[1] for x in p.co_sa_stane([ver(2, "B"), ver(1, "A", teraz=True)], 2)], ["Pribudne", "Ostane", "Dá sa vziať späť"]); self.assertIn("pri zapnutí", p.co_sa_stane([ver(2, "B"), ver(1, "A", teraz=True)], 2)[-1][2]); self.assertNotIn("pri zapnutí", r[-1][2])
    def test_po_navrate_sa_nerata_to_z_coho_sa_clovek_vratil(self):
        v = [ver(4, "Čerstvá Fedora", na=1), ver(3, "Kalkulačka", na=2), ver(2, "Tlačiareň", na=1), ver(1, "Prvá inštalácia", na=0)]; bezi = lambda n: [{**x, "teraz": x["verzia"] == n} for x in v]
        self.assertEqual(p.prechod(bezi(1), 4), ([], ["Čerstvá Fedora"])); self.assertEqual(p.prechod(bezi(3), 4), (["Kalkulačka", "Tlačiareň"], ["Čerstvá Fedora"])); self.assertEqual(p.prechod(bezi(4), 2), (["Čerstvá Fedora"], ["Tlačiareň"]))
    def test_zrusena_stavba_nie_je_chyba(self): self.assertEqual(p.stitok(ver(1, stav="zlyhala", zrusena=True))[0], "Zrušená")
    def test_stitok(self): self.assertEqual([p.stitok(x) for x in (ver(1, teraz=True), ver(1, dalsia=True), ver(1, stav="stavia"), ver(1, stav="zlyhala"), ver(1))], [("Teraz", "hotovo"), ("Po reštarte", "ty"), ("Stavia sa", "claude"), ("Nepostavená", "zlyhalo"), None])
    def test_ktoru_ukazat(self):
        v = [ver(3), ver(2, teraz=True), ver(1)]; self.assertEqual(p.vychodzia(v), 2); self.assertEqual(p.vychodzia([ver(4, stav="stavia"), *v]), 4); self.assertEqual(p.vychodzia([ver(4, dalsia=True), *v]), 4); self.assertEqual(p.vychodzia([]), 0); self.assertEqual(p.vychodzia([ver(5)]), 5)

class TDennik(unittest.TestCase):
    def test_tah_od_zadania_po_vysledok(self):
        z = [zaz("10:00:00", "zadanie", "pridaj filter"), zaz("10:00:05", "prikaz", detail="ls"), zaz("10:00:09", "subor", "Upravil a", detail="/a"), zaz("10:00:10", "subor", "Upravil a", detail="/a"), zaz("10:01:00", "hotovo", "Filter je hotový.")]; t = p.tahy(z)
        self.assertEqual(len(t), 1); self.assertEqual((t[0]["zadanie"], t[0]["cas"], t[0]["projekt"], t[0]["koniec"]["text"], len(t[0]["kroky"])), ("pridaj filter", "10:00:00", "Rozvrh", "Filter je hotový.", 3)); self.assertEqual(t[0]["sumar"], "Upravil 1 súbor, spustil 1 príkaz")
    def test_dve_relacie_sa_nepomiesaju(self):
        z = [zaz("10:00", "zadanie", "a"), zaz("10:01", "zadanie", "b", relacia="r2"), zaz("10:02", "prikaz", relacia="r1"), zaz("10:03", "hotovo", "A", relacia="r1"), zaz("10:04", "hotovo", "B", relacia="r2")]; self.assertEqual([(x["zadanie"], x["koniec"]["text"], len(x["kroky"])) for x in p.tahy(z)], [("a", "A", 1), ("b", "B", 0)])
    def test_dalsie_zadanie_je_dalsi_tah(self): self.assertEqual([(x["zadanie"], bool(x["koniec"])) for x in p.tahy([zaz("1", "zadanie", "a"), zaz("2", "zadanie", "b"), zaz("3", "hotovo")])], [("a", False), ("b", True)])
    def test_povolenie_patri_k_tahu_projektu(self):
        """príkaz s právami správcu zapisuje iný program, preto nemá reláciu; patrí k poslednému ťahu projektu"""
        t = p.tahy([zaz("1", "zadanie", "a"), zaz("2", "spravca", "Zapnúť tlač", relacia="", detail="systemctl enable cups"), zaz("3", "hotovo")]); self.assertEqual([k["druh"] for k in t[0]["kroky"]], ["spravca"]); self.assertEqual(t[0]["sumar"], "1× práva správcu")
        t = p.tahy([zaz("2", "spravca", "x", relacia="", projekt="Iný")]); self.assertEqual((len(t), t[0]["zadanie"]), (1, ""))
    def test_samostatne(self): t = p.tahy([zaz("1", "pauza", "Pauza: všetko stojí", relacia="", projekt=""), zaz("2", "system", "Nová verzia", relacia="", projekt="Systém")]); self.assertEqual([x["samo"]["text"] for x in t], ["Pauza: všetko stojí", "Nová verzia"])
    def test_sumar(self):
        s = lambda *k: p.sumar([zaz("1", d, detail=x, vysledok=v) for d, x, v in k])
        self.assertEqual(s(), ""); self.assertEqual(s(("prikaz", "a", "ok"), ("prikaz", "b", "chyba")), "Spustil 2 príkazy, 1 sa nepodaril"); self.assertEqual(s(("prikaz", "a", "zamietnute")), "Spustil 1 príkaz, 1 si nepovolil"); self.assertEqual(s(*[("prikaz", str(i), "chyba") for i in range(5)]), "Spustil 5 príkazov, 5 sa nepodarilo"); self.assertEqual(s(("web", "u", "ok"), ("web", "w", "ok"), ("nastroj", "", "ok")), "Otvoril 2 stránky, použil 1 nástroj"); self.assertEqual(s(*[("subor", str(i), "ok") for i in range(5)]), "Upravil 5 súborov"); self.assertEqual(s(("web", "u", "ok")), "Otvoril 1 stránku")
    def test_hladanie(self):
        t = p.tahy([zaz("1", "zadanie", "Pridaj Tlačiareň"), zaz("2", "prikaz", "x", detail="dnf install HPLIP"), zaz("3", "hotovo", "Hotovo."), zaz("4", "zadanie", "iné", relacia="r2", projekt="Web")])
        self.assertEqual(len(p.hladaj(t, "tlaciaren")), 1); self.assertEqual(len(p.hladaj(t, "hplip")), 1); self.assertEqual(len(p.hladaj(t, "web")), 1); self.assertEqual(len(p.hladaj(t, "")), 2); self.assertEqual(p.hladaj(t, "pridaj hplip"), p.hladaj(t, "hplip")); self.assertEqual(p.hladaj(t, "nic take"), [])
    def test_poskodene_zaznamy(self): self.assertEqual(len(p.tahy([{}, {"druh": 5}, {"cas": None, "druh": "zadanie", "text": None}])), 1)

class TZaznamStavby(unittest.TestCase):
    def test_posledne_riadky(self): self.assertEqual(p.chvost("a\nb\n\x1b[31mc\x1b[0m\r\n\n", 2), "b\nc")

class TZFedory(unittest.TestCase):
    """prvá strana po výmene Fedory: povie len to, čo sa naozaj stalo"""
    STAV = {"aplikacie": 23, "programy": ["btop"] * 60, "v_ponuke": True, "neprenieslo": [], "udaje": []}
    def test_vsetko_preslo(self):
        u, prog, o = p.z_fedory(self.STAV); self.assertIn("Prišlo aj 23 aplikácií z Flathubu.", u); self.assertEqual(prog[1], "60 programov tu ešte nie je"); self.assertEqual([x[1] for x in o], ["Stará Fedora ostala na disku"]); self.assertIn("z ponuky pri štarte", o[0][2])
    def test_tvary(self):
        for n, a, b in ((0, "", None), (1, "Prišla aj 1 aplikácia", "1 program tu ešte nie je"), (3, "Prišli aj 3 aplikácie", "3 programy tu ešte nie sú"), (5, "Prišlo aj 5 aplikácií", "5 programov tu ešte nie je")):
            u, prog, _o = p.z_fedory(self.STAV | {"aplikacie": n, "programy": ["x"] * n}); self.assertIn(a, u); self.assertEqual("Flathub" in u, bool(n)); self.assertEqual(prog and prog[1], b)
    def test_co_nevyslo_sa_neskryje(self):
        _u, _p, o = p.z_fedory(self.STAV | {"v_ponuke": False, "neprenieslo": [{"co": "siete", "preco": "cp: x"}, {"co": "riadok v ponuke pri štarte", "preco": "y"}], "udaje": [{"co": "zväzky Dockera", "kde": "/x", "kolko": 390}, {"co": "modely Ollama", "kde": "/y", "kolko": 1}]})
        self.assertEqual([x[1] for x in o], ["Niečo sa neprenieslo", "Stará Fedora ostala na disku", "Ostali v nej aj tieto údaje"]); self.assertTrue(o[0][2].startswith("Siete a riadok v ponuke pri štarte.")); self.assertNotIn("Spustíš ju", o[1][2]); self.assertTrue(o[2][2].startswith("Zväzky Dockera a modely Ollama."))

class TVitaj(unittest.TestCase):
    def test_adresa_prihlasenia(self):
        self.assertEqual(p.adresa("Opening browser to sign in…\r\nIf the browser didn't open, visit:\r\nhttps://claude.ai/oauth/authorize?abc=1&x=2\r\nPaste code"), "https://claude.ai/oauth/authorize?abc=1&x=2")
        self.assertEqual(p.adresa("nič"), ""); self.assertEqual(p.adresa("https://zle.example/oauth"), "")

class Prepis(unittest.TestCase):
    """z denníka sa dá vrátiť do práce, kým ju Claude Code má uloženú"""
    def test_priecinok_sa_najde_podla_prepisu(self):
        with tempfile.TemporaryDirectory() as d:
            k = Path(d, ".claude/projects/-var-home-ja-Projekty-Rozvrh"); k.mkdir(parents=True)
            (k / "11112222-aaaa.jsonl").write_text('{"type":"summary"}\nzlý riadok\n{"type":"user","cwd":"/var/home/ja/Projekty/Rozvrh"}\n')
            self.assertEqual(p.kde_bezala(d, "11112222-aaaa"), "/var/home/ja/Projekty/Rozvrh")
            self.assertEqual(p.kde_bezala(d, "33334444-bbbb"), "")
    def test_cudzi_nazov_neopusti_priecinok(self):
        with tempfile.TemporaryDirectory() as d:
            for zle in ("", "../../../etc/passwd", "*", "a/b", None): self.assertEqual(p.kde_bezala(d, zle), "")

if __name__ == "__main__": unittest.main()
