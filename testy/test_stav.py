import json
import unittest
from pomoc import *  # noqa: F401,F403
from yuto.stav import Stav
from yuto.projekty import Projekty

DOM = "/home/ty"
def E(meno, sid="s1", cwd=DOM + "/Projekty/Rozvrh", **k): return {"hook_event_name": meno, "session_id": sid, "cwd": cwd, **k}
def A(sid="s1", kind="background", **k): return {"sessionId": sid, "cwd": DOM + "/Projekty/Rozvrh", "kind": kind, "startedAt": 1000, "id": sid + "bg", **k}

class ZakladnyStav(unittest.TestCase):
    def setUp(self): self.s = Stav(Projekty(DOM, DOM + "/Projekty"))
    def p(self, t=100): return self.s.prehlad(t)
    def test_prazdny_je_ticho(self):
        self.assertEqual(self.p()["stav"], "ticho"); self.assertEqual(self.p()["prace"], [])
    def test_zadanie_rozbehne_pracu(self):
        self.s.udalost(E("UserPromptSubmit", prompt="Pridaj ručnú stránku pre ospravedlnenky"), 10)
        p = self.p(11); self.assertEqual((p["stav"], p["projekt"]), ("claude", "Rozvrh")); self.assertEqual(p["prace"][0]["nazov"], "Pridaj ručnú stránku pre ospravedlnenky")
    def test_cinnost_podla_nastroja(self):
        for nastroj, vstup, text in (("Edit", {"file_path": DOM + "/Projekty/Rozvrh/domov.tsx"}, "Upravuje domov.tsx"), ("Bash", {"command": "npm test", "description": "Spustí testy"}, "Spustí testy"),
                                     ("Bash", {"command": "npm test"}, "Spúšťa npm test"), ("Read", {"file_path": "/a/b.md"}, "Číta b.md"), ("Grep", {"pattern": "x"}, "Hľadá v súboroch"), ("WebSearch", {"query": "x"}, "Hľadá na webe"), ("mcp__x__y", {}, "Používa x")):
            self.s.udalost(E("PreToolUse", tool_name=nastroj, tool_input=vstup), 12); self.assertEqual(self.p(13)["cinnost"], text)
    def test_otazka_nastrojom(self):
        self.s.udalost(E("PreToolUse", tool_name="AskUserQuestion", tool_input={"questions": [{"question": "Má byť lístok aj na A5?", "options": [{"label": "Áno"}, {"label": "Nie"}]}]}), 12)
        p = self.p(13); self.assertEqual(p["stav"], "ty"); self.assertEqual(p["prace"][0]["text"], "Má byť lístok aj na A5?"); self.assertEqual(p["prace"][0]["moznosti"], ["Áno", "Nie"])
        self.s.udalost(E("PostToolUse", tool_name="AskUserQuestion", tool_input={}), 20); self.assertEqual(self.p(21)["stav"], "claude")
    def test_koniec_s_vysledkom_a_s_otazkou(self):
        self.s.udalost(E("UserPromptSubmit", prompt="x"), 10); self.s.udalost(E("Stop", last_assistant_message="Rozvrh má novú stránku. Testy prešli."), 20)
        w = self.p(21)["prace"][0]; self.assertEqual((w["stav"], w["text"]), ("hotovo", "Rozvrh má novú stránku.")); self.assertEqual(self.p(21)["stav"], "ticho")
        self.s.udalost(E("UserPromptSubmit", prompt="y"), 30); self.s.udalost(E("Stop", last_assistant_message="Hotovo. Mám to rovno nahrať?"), 40)
        self.assertEqual(self.p(41)["stav"], "ty"); self.assertEqual(self.p(41)["prace"][0]["text"], "Mám to rovno nahrať?")
    def test_koniec_ale_bezi_uloha_na_pozadi(self):
        self.s.udalost(E("Stop", last_assistant_message="Čakám na testy.", background_tasks=[{"id": "1", "type": "shell", "status": "running", "description": "testy"}]), 20)
        self.assertEqual(self.p(21)["stav"], "claude")
    def test_chyba_ktoru_vyriesi_len_clovek(self):
        self.s.udalost(E("StopFailure", error="authentication_failed", last_assistant_message="API Error"), 20)
        w = self.p(21)["prace"][0]; self.assertEqual(w["stav"], "caka"); self.assertIn("Prihlás", w["text"])
        self.s.udalost(E("StopFailure", sid="s2", error="invalid_request", last_assistant_message="API Error: 400"), 20); self.assertEqual({w["id"]: w["stav"] for w in self.p(21)["prace"]}["s2"], "zlyhalo")
    def test_preruseny_tah_nie_je_hotovy(self):
        self.s.udalost(E("UserPromptSubmit", prompt="x"), 10); self.s.udalost(E("Interrupt", source="user", reason="stop"), 11)
        self.assertEqual(self.p(12)["stav"], "ticho"); self.assertEqual(self.p(12)["prace"], [])
    def test_koniec_relacie_ju_odstrani(self):
        self.s.udalost(E("UserPromptSubmit", prompt="x"), 10); self.s.udalost(E("SessionEnd", reason="other"), 11); self.assertEqual(self.p(12)["prace"], [])
    def test_poskodena_udalost_nezhodi_sluzbu(self):
        for d in ({}, {"hook_event_name": "Stop"}, {"hook_event_name": "PreToolUse", "session_id": "s1", "tool_input": None}, {"hook_event_name": 5, "session_id": 7}, E("Stop", last_assistant_message=None)): self.s.udalost(d, 1)
        json.dumps(self.p())

class BezSiete(unittest.TestCase):
    def setUp(self): self.s = Stav(Projekty(DOM, DOM + "/Projekty")); self.s.udalost(E("UserPromptSubmit", prompt="x"), 10)
    def w(self, t=100): return self.s.prehlad(t)["prace"][0]
    def test_bez_siete_vidno_na_co_sa_caka(self):
        self.s.siet = False; self.assertEqual(self.s.prehlad(11)["cinnost"], "Čaká na internet"); self.assertEqual(self.w(11)["cinnost"], "Čaká na internet")
        self.s.siet = True; self.assertEqual(self.w(12)["cinnost"], "Číta zadanie")
    def test_beziaci_prikaz_siet_nepotrebuje(self):
        self.s.siet = False; self.s.udalost(E("PreToolUse", tool_name="Bash", tool_use_id="a", tool_input={"command": "make", "description": "Stavia web"}), 12); self.assertEqual(self.w(13)["cinnost"], "Stavia web")
        self.s.udalost(E("PreToolUse", tool_name="Read", tool_use_id="b", tool_input={"file_path": "/a/b.md"}), 13); self.s.udalost(E("PostToolUse", tool_name="Read", tool_use_id="b"), 14); self.assertEqual(self.w(15)["cinnost"], "Číta b.md")
        self.s.udalost(E("PostToolUse", tool_name="Bash", tool_use_id="a"), 16); self.assertEqual(self.w(17)["cinnost"], "Čaká na internet")
    def test_vypadok_caka_na_cloveka_a_da_sa_pokracovat(self):
        self.s.udalost(E("StopFailure", error="server_error", last_assistant_message="API Error: Connection refused — a firewall or proxy may be blocking it (ECONNREFUSED)"), 20)
        w = self.w(21); self.assertEqual(w["stav"], "caka"); self.assertTrue(w["vypadok"]); self.assertIn("internet", w["text"]); self.assertNotIn("API", w["text"])
        self.s.udalost(E("UserPromptSubmit", prompt="Pokračuj"), 30); self.assertFalse(self.w(31)["vypadok"]); self.assertEqual(self.w(31)["stav"], "pracuje")
    def test_vypadok_na_strane_servera_nevini_internet(self):
        for text in ("API Error: 500 Internal server error", "API Error: 529 Overloaded", ""):
            self.s.udalost(E("StopFailure", error="server_error", last_assistant_message=text), 20); w = self.w(21); self.assertTrue(w["vypadok"]); self.assertNotIn("internet", w["text"]); self.assertIn("neodpovedá", w["text"])
    def test_vypadok_neprepise_zoznam_relacii(self):
        self.s.udalost(E("StopFailure", error="server_error", last_assistant_message="API Error: getaddrinfo ENOTFOUND"), 20)
        for st in ("failed", "done", "blocked"): self.s.zoznam([A(state=st, status="idle")], 400); self.assertEqual((self.w(401)["stav"], self.w(401)["vypadok"]), ("caka", True), st)
        self.s.zoznam([A(state="working", status="busy")], 500); self.assertEqual((self.w(501)["stav"], self.w(501)["vypadok"]), ("pracuje", False))
    def test_vypadok_prezije_nove_prihlasenie(self):
        self.s.udalost(E("StopFailure", error="server_error", last_assistant_message="API Error: ECONNRESET"), 20); t = Stav(Projekty(DOM, DOM + "/Projekty"), json.loads(json.dumps(self.s.pamat())))
        t.zoznam([A(state="blocked", status="idle")], 60); w = t.prehlad(61)["prace"][0]; self.assertEqual((w["stav"], w["vypadok"]), ("caka", True)); self.assertIn("internet", w["text"])
    def test_limit_povie_kedy_sa_obnovi(self):
        for text, cas in (("You've hit your limit · resets 3pm (Europe/Bratislava)", "o 15:00"), ("limit reached ∙ resets 12:30am", "o 0:30"), ("Your limit will reset at 9:05am.", "o 9:05")):
            self.s.udalost(E("StopFailure", error="rate_limit", last_assistant_message=text), 20); self.assertIn(cas, self.w(21)["text"], text); self.assertTrue(self.w(21)["vypadok"])
        self.s.udalost(E("StopFailure", error="rate_limit", last_assistant_message="limit · resets Dec 24, 9am"), 20); self.assertEqual(self.w(21)["text"], "Limit účtu je vyčerpaný.")

class Prerusenie(unittest.TestCase):
    """vypnutie, odhlásenie alebo pád ukončia proces práce bez slova; rozhovor je uložený, takže sa v ňom dá pokračovať"""
    ZACIATOK = 1_797_951_128_313
    def setUp(self): self.s = self.novy()
    def novy(self, pamat=None, nabeh=0): return Stav(Projekty(DOM, DOM + "/Projekty"), pamat, nabeh)
    def po(self, nabeh=0, **k):
        """nové prihlásenie: nová služba, pamäť z disku a prvý zoznam relácií"""
        t = self.novy(json.loads(json.dumps(self.s.pamat())), nabeh); t.zoznam([A(**{"state": "failed", "startedAt": self.ZACIATOK} | k)], self.ZACIATOK / 1000 + 500); p = t.prehlad(self.ZACIATOK / 1000 + 501); return p["prace"][0], p
    def test_vypnutie_pocitaca(self):
        self.s.udalost(E("UserPromptSubmit", prompt="x"), 10); w, p = self.po(nabeh=self.ZACIATOK / 1000 + 60)
        self.assertEqual((w["stav"], w["vypadok"], w["text"]), ("caka", True, "Prácu prerušilo vypnutie počítača. Nechaj Clauda pokračovať.")); self.assertEqual((p["stav"], p["pocet"]["caka"], p["pocet"]["hotovo"]), ("ty", 1, 0))
    def test_odhlasenie(self): self.assertEqual(self.po(nabeh=self.ZACIATOK / 1000 - 60)[0]["text"], "Prácu prerušilo odhlásenie. Nechaj Clauda pokračovať.")
    def test_pad_za_behu(self):
        self.s.udalost(E("UserPromptSubmit", prompt="x"), 10); self.s.zoznam([A(state="failed")], 400); w = self.s.prehlad(401)["prace"][0]
        self.assertEqual((w["stav"], w["vypadok"], w["text"]), ("caka", True, "Práca sa nečakane prerušila. Nechaj Clauda pokračovať."))
        self.s.zoznam([A(state="failed")], 500); self.assertEqual(self.s.prehlad(501)["prace"][0]["text"], w["text"])
    def test_druhe_prihlasenie_si_dovod_pamata(self):
        self.s = self.novy(nabeh=self.ZACIATOK / 1000 + 60); self.s.zoznam([A(state="failed", startedAt=self.ZACIATOK)], self.ZACIATOK / 1000 + 90); self.s.skry("s1", self.ZACIATOK / 1000 + 91)
        w = self.novy(json.loads(json.dumps(self.s.pamat())), self.ZACIATOK / 1000 + 60); w.zoznam([A(state="failed", startedAt=self.ZACIATOK)], self.ZACIATOK / 1000 + 300); self.assertEqual(w.prehlad(self.ZACIATOK / 1000 + 301)["prace"], [], "čo si človek odložil, sa po prihlásení nevráti"); self.assertIn("vypnutie", w.prace["s1"].text)
    def test_otazka_prezije_vypnutie(self):
        self.s.udalost(E("PreToolUse", tool_name="AskUserQuestion", tool_input={"questions": [{"question": "Aj rodičom?", "options": [{"label": "Áno"}, {"label": "Nie"}]}]}), 20); w, _ = self.po(nabeh=self.ZACIATOK / 1000 + 60)
        self.assertEqual((w["stav"], w["text"], w["moznosti"], w["vypadok"], w["ziadost"]), ("caka", "Aj rodičom?", ["Áno", "Nie"], False, None))
    def test_ziadost_o_povolenie_neprezije(self):
        self.s.udalost(E("UserPromptSubmit", prompt="x"), 10); self.s.ziadost("z1", E("PermissionRequest", tool_name="Write", tool_input={"file_path": "/x/a.md"}), 20); w, _ = self.po(nabeh=self.ZACIATOK / 1000 + 60)
        self.assertEqual((w["vypadok"], w["ziadost"]), (True, None)); self.assertIn("prerušilo", w["text"])
    def test_co_sa_dopovedalo_ostane(self):
        """keď relácia sama ohlásila koniec ťahu, zánik jej procesu nič nemení"""
        t = self.ZACIATOK / 1000
        for sprava, stav in (("Filter je hotový.", "hotovo"), ("Mám to aj nasadiť?", "caka")):
            self.s = self.novy(); self.s.udalost(E("Stop", last_assistant_message=sprava), t + 20); self.s.zoznam([A(state="failed")], t + 400); w = self.s.prehlad(t + 401)["prace"][0]; self.assertEqual((w["stav"], w["text"], w["vypadok"]), (stav, sprava, False))
            w, _ = self.po(); self.assertEqual((w["stav"], w["text"], w["vypadok"]), (stav, sprava, False))
    def test_chyba_s_dovodom_ostane_chybou(self):
        t = self.ZACIATOK / 1000; self.s.udalost(E("StopFailure", error="unknown", last_assistant_message="Model sa nenašiel."), t + 20); self.s.zoznam([A(state="failed")], t + 400); p = self.s.prehlad(t + 401)
        self.assertEqual((p["prace"][0]["stav"], p["prace"][0]["text"], p["pocet"]["zlyhalo"], p["pocet"]["hotovo"]), ("zlyhalo", "Model sa nenašiel.", 1, 0)); self.assertEqual((self.po()[0]["stav"], self.po()[0]["text"]), ("zlyhalo", "Model sa nenašiel."))
    def test_prihlasenie_ostane_na_cloveku(self):
        self.s.udalost(E("StopFailure", error="authentication_failed", last_assistant_message="API Error"), 20); t = self.s.prehlad(21)["prace"][0]["text"]
        self.s.zoznam([A(state="failed")], 400); w = self.s.prehlad(401)["prace"][0]; self.assertEqual((w["stav"], w["text"]), ("caka", t)); w, _ = self.po(); self.assertEqual((w["stav"], w["text"], w["vypadok"]), ("caka", t, False))
    def test_nedorucene_pokracuj_sa_da_skusit_znova(self):
        self.s.udalost(E("StopFailure", error="server_error", last_assistant_message="API Error: ECONNRESET"), 20); self.s.odpisuje("s1", "Pokračuj", 30); self.assertEqual(self.s.prehlad(31)["prace"][0]["stav"], "pracuje")
        self.s.odpis_zlyhal("s1", 33); w = self.s.prehlad(34)["prace"][0]; self.assertEqual((w["stav"], w["vypadok"]), ("caka", True))
    def test_vypadok_a_zoznam_po_prihlaseni(self):
        self.s.udalost(E("StopFailure", error="server_error", last_assistant_message="API Error: ECONNRESET"), 20)
        for st in ("failed", "done", "blocked"): w, _ = self.po(state=st); self.assertEqual((w["stav"], w["vypadok"]), ("caka", True), st); self.assertIn("internet", w["text"])

class Povolenia(unittest.TestCase):
    def setUp(self): self.s = Stav(Projekty(DOM, DOM + "/Projekty")); self.s.udalost(E("UserPromptSubmit", prompt="x"), 1)
    def test_ziadost_caka_a_po_odpovedi_pokracuje(self):
        self.s.ziadost("z1", E("PermissionRequest", tool_name="Bash", tool_input={"command": "npm publish", "description": "Zverejní balík"}), 5)
        w = self.s.prehlad(6)["prace"][0]; self.assertEqual(w["stav"], "caka"); self.assertEqual(w["ziadost"]["id"], "z1"); self.assertEqual(w["ziadost"]["prikaz"], "npm publish"); self.assertEqual(w["text"], "Zverejní balík")
        self.s.vybav("z1", 7); w = self.s.prehlad(8)["prace"][0]; self.assertEqual(w["stav"], "pracuje"); self.assertIsNone(w["ziadost"])
    def test_dve_ziadosti_jednej_relacie(self):
        for z in ("z1", "z2"): self.s.ziadost(z, E("PermissionRequest", tool_name="Write", tool_input={"file_path": "/x/" + z}), 5)
        self.s.vybav("z1", 6); w = self.s.prehlad(8)["prace"][0]; self.assertEqual((w["stav"], w["ziadost"]["id"]), ("caka", "z2"))
    def test_neznama_ziadost_nic_nepokazi(self): self.s.vybav("nie je", 6); self.assertEqual(self.s.prehlad(7)["stav"], "claude")

class ZoznamPrac(unittest.TestCase):
    def setUp(self): self.s = Stav(Projekty(DOM, DOM + "/Projekty"))
    def test_stavy_zo_zoznamu(self):
        self.s.zoznam([A("a", state="working", status="busy", name="Rozvrh"), A("b", state="blocked", status="waiting", waitingFor="permission prompt"), A("c", state="done"), A("d", state="failed"), A("e", state="stopped")], 50)
        self.assertEqual({w["id"]: w["stav"] for w in self.s.prehlad(51)["prace"]}, {"a": "pracuje", "b": "caka", "c": "hotovo", "d": "caka"})
    def test_ohlaseny_koniec_plati(self):
        """keď Claude sám ohlási koniec ťahu, zoznam ho neprepíše na prácu, kým sa relácia naozaj nepohne"""
        self.s.udalost(E("UserPromptSubmit", prompt="x"), 10); self.s.udalost(E("Stop", last_assistant_message="Filter pribudol."), 20)
        self.s.zoznam([A(state="working", status="idle")], 60); self.assertEqual(self.s.prehlad(61)["prace"][0]["stav"], "hotovo")
        self.s.zoznam([A(state="working")], 70); self.assertEqual(self.s.prehlad(71)["prace"][0]["stav"], "hotovo")
        self.s.zoznam([A(state="blocked", status="idle")], 80); self.assertEqual(self.s.prehlad(81)["prace"][0]["stav"], "caka")
        self.s.zoznam([A(state="working", status="busy")], 90); self.assertEqual(self.s.prehlad(91)["prace"][0]["stav"], "pracuje")
        self.s.zoznam([A(state="working", status="idle")], 95); self.assertEqual(self.s.prehlad(96)["prace"][0]["stav"], "pracuje")
    def test_otazka_na_konci_caka_aj_ked_zoznam_povie_hotovo(self):
        self.s.udalost(E("Stop", last_assistant_message="Hotovo. Mám to rovno nahrať?"), 20); self.s.zoznam([A(state="done", status="idle")], 60); w = self.s.prehlad(61)["prace"][0]; self.assertEqual((w["stav"], w["text"]), ("caka", "Mám to rovno nahrať?"))
    def test_odpoved_na_pozadi_nezmizne_z_prehladu(self):
        """odpoveď reláciu na chvíľu zastaví; medzitým je vidno, že sa pracuje, a keď sa to nepodarí, otázka sa vráti"""
        self.s.udalost(E("Stop", last_assistant_message="Mám to nahrať?"), 20); self.s.zoznam([A(state="blocked", status="idle")], 60)
        self.s.odpisuje("s1", "áno", 61); w = self.s.prehlad(61)["prace"][0]; self.assertEqual((w["stav"], w["cinnost"]), ("pracuje", "Číta tvoju odpoveď"))
        self.s.udalost(E("SessionEnd", reason="other"), 61.2); self.s.zoznam([A(state="stopped")], 64); self.assertEqual(self.s.prehlad(64)["prace"][0]["stav"], "pracuje")
        self.s.odpis_zlyhal("s1", 65); w = self.s.prehlad(65)["prace"][0]; self.assertEqual((w["stav"], w["text"]), ("caka", "Mám to nahrať?"))
        self.s.odpisuje("s1", "áno", 70); self.s.zoznam([A(state="stopped")], 100); self.assertEqual(self.s.prehlad(101)["prace"], [])
    def test_relacia_ktora_zmizla_zmizne(self):
        self.s.zoznam([A("a", state="working")], 50); self.s.zoznam([], 60); self.assertEqual(self.s.prehlad(61)["prace"], [])
    def test_cerstva_udalost_ma_prednost_pred_starsim_zoznamom(self):
        self.s.zoznam([A(state="working", status="busy")], 50); self.s.udalost(E("Stop", last_assistant_message="Hotovo."), 60); self.s.zoznam([A(state="working", status="busy")], 60.5)
        self.assertEqual(self.s.prehlad(61)["prace"][0]["stav"], "hotovo")
    def test_nova_relacia_este_nie_je_v_zozname(self):
        self.s.udalost(E("UserPromptSubmit", prompt="x"), 60); self.s.zoznam([], 61); self.assertEqual(len(self.s.prehlad(62)["prace"]), 1)
    def test_terminal_bez_prace_sa_neukazuje_a_otazka_ostane(self):
        self.s.zoznam([A("t", kind="interactive", status="idle")], 50); self.assertEqual(self.s.prehlad(51)["prace"], [])
        self.s.udalost(E("Stop", sid="t", last_assistant_message="Mám pokračovať?"), 52); self.s.zoznam([A("t", kind="interactive", status="idle")], 70); self.assertEqual(self.s.prehlad(71)["stav"], "ty")
        self.s.zoznam([A("t", kind="interactive", status="busy")], 80); self.assertEqual(self.s.prehlad(81)["stav"], "claude")
    def test_videne_uz_nevyrusuje(self):
        self.s.zoznam([A("a", state="done"), A("b", state="blocked")], 50); self.s.skry("b", 51); p = self.s.prehlad(52); self.assertEqual(p["stav"], "ticho"); self.assertEqual([w["id"] for w in p["prace"]], ["a"])
        self.s.zoznam([A("a", state="done"), A("b", state="working")], 60); self.s.zoznam([A("a", state="done"), A("b", state="blocked")], 70); self.assertEqual(self.s.prehlad(71)["stav"], "ty")
    def test_cudzi_vystup_nezhodi_sluzbu(self):
        self.s.zoznam([{"x": 1}, 5, None, A("a", state="novy stav")], 50); json.dumps(self.s.prehlad(51))

class Prehlad(unittest.TestCase):
    def setUp(self): self.s = Stav(Projekty(DOM, DOM + "/Projekty"))
    def test_cakajuci_ma_prednost_a_najdlhsie_cakajuci_je_prvy(self):
        self.s.udalost(E("Stop", sid="a", last_assistant_message="A?"), 30); self.s.udalost(E("Stop", sid="b", cwd=DOM + "/Projekty/YUTO", last_assistant_message="B?"), 20); self.s.udalost(E("UserPromptSubmit", sid="c", prompt="c"), 40)
        p = self.s.prehlad(50); self.assertEqual((p["stav"], p["projekt"]), ("ty", "YUTO")); self.assertEqual([w["id"] for w in p["prace"]], ["b", "a", "c"]); self.assertEqual(p["pocet"], {"caka": 2, "pracuje": 1, "hotovo": 0, "zlyhalo": 0})
    def test_pauza(self):
        self.s.udalost(E("UserPromptSubmit", prompt="c"), 40); self.s.pauza = True; p = self.s.prehlad(41); self.assertEqual(p["stav"], "stoji"); self.assertEqual(p["zhrnutie"], "Claude stojí, jedna práca čaká")
    def test_zhrnutie_pre_zamok(self):
        self.assertEqual(self.s.prehlad(1)["zhrnutie"], "")
        self.s.udalost(E("UserPromptSubmit", sid="a", prompt="c"), 1); self.assertEqual(self.s.prehlad(2)["zhrnutie"], "Claude pracuje na jednej veci")
        self.s.udalost(E("UserPromptSubmit", sid="b", prompt="c"), 1); self.s.udalost(E("Stop", sid="c", last_assistant_message="A?"), 1); self.assertEqual(self.s.prehlad(2)["zhrnutie"], "Claude pracuje na dvoch veciach, jedna čaká na teba")
    def test_stav_projektov(self):
        self.s.udalost(E("Stop", sid="a", last_assistant_message="A?"), 1); self.s.udalost(E("UserPromptSubmit", sid="b", cwd=DOM + "/Projekty/YUTO/web", prompt="c"), 1); self.assertEqual(self.s.prehlad(2)["projekty_stav"], {"Rozvrh": "ty", "YUTO": "claude"})
    def test_po_novom_prihlaseni_ostane_text_aj_zatvorene(self):
        """služba sa pri prihlásení spúšťa znova: hotová práca si pamätá výsledok, otázka znenie a čo si zavrel, ostane zavreté"""
        for sid, t, m in (("a", 20, "Filter pribudol."), ("b", 21, "Mám to nahrať?"), ("c", 22, "Testy prešli.")): self.s.udalost(E("Stop", sid, last_assistant_message=m), t)
        self.s.skry("c", 23); n = Stav(Projekty(DOM, DOM + "/Projekty"), json.loads(json.dumps(self.s.pamat())))
        n.zoznam([A("a", state="done"), A("b", state="blocked"), A("c", state="done")], 900)
        self.assertEqual([(w["id"], w["text"], w["zmena"]) for w in n.prehlad(901)["prace"]], [("b", "Mám to nahrať?", 21), ("a", "Filter pribudol.", 20)])
    def test_pamat_neplati_ked_sa_praca_medzitym_pohla(self):
        self.s.udalost(E("Stop", "a", last_assistant_message="Filter pribudol."), 20); n = Stav(Projekty(DOM, DOM + "/Projekty"), self.s.pamat())
        n.zoznam([A("a", state="blocked")], 900); w = n.prehlad(901)["prace"][0]; self.assertEqual((w["text"], w["zmena"]), ("Čaká na tvoju odpoveď", 900))
    def test_poskodena_pamat_neprekaza(self):
        for x in (None, [], 5, {"a": 5}, {"a": {"stav": "hotovo", "text": 7, "zmena": "x"}}, {"a": {}}):
            n = Stav(Projekty(DOM, DOM + "/Projekty"), x); n.zoznam([A("a", state="done")], 900); self.assertEqual(n.prehlad(901)["prace"][0]["text"], "Hotovo", x)
    def test_hotove_po_dni_zmiznu(self):
        self.s.zoznam([A("a", state="done")], 50); self.assertEqual(len(self.s.prehlad(60)["prace"]), 1); self.assertEqual(self.s.prehlad(50 + 90000)["prace"], [])
if __name__ == "__main__": unittest.main()
