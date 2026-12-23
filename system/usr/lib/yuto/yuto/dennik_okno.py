"""Denník: čo Claude v ktorý deň urobil. Po ťahoch, teda tvoje zadanie, jeho kroky a ako to dopadlo."""
import datetime
import os
import subprocess
import sys
import threading
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk
from . import dennik, okno, prehlady
from .okno import CENTER, END, START, hlavicka, ikona, ikonove, napis, rad, rolovanie, stlpec, tlacidlo, trieda, vyprazdni
from .jazyk import preklad
from .projekty import Projekty

tr = preklad("dennik_okno")

NARAZ = 60
_KROK = {"prikaz": "utilities-terminal-symbolic", "subor": "document-edit-symbolic", "web": "web-browser-symbolic", "nastroj": "extensions-symbolic", "povolenie": "security-high-symbolic", "spravca": "security-high-symbolic", "pauza": "media-playback-pause-symbolic"}
_SAMO = {"pauza": "media-playback-pause-symbolic", "system": "yuto-navrat-symbolic"}

class Okno(Adw.ApplicationWindow):
    __gtype_name__ = "YutoDennikOkno"
    def __init__(self, app):
        super().__init__(application=app, title=tr("Denník"), default_width=980, default_height=660, width_request=720, height_request=440, icon_name="os.yuto.Dennik")
        self.dom = Path.home(); self.p = Projekty(self.dom); self.d = dennik.Dennik(self.dom / ".local/share/yuto/dennik", self.p); self.praca = okno.Praca()
        self.den, self.projekt, self.relacia, self.text = "", "", "", ""; self.kolko, self.rozbalene, self.pamat, self.beh, self.caka = NARAZ, set(), {}, 0, 0
        h, _n, _p = hlavicka("os.yuto.Dennik", tr("Denník"), tr("čo Claude urobil"))
        self.hladanie = Gtk.SearchEntry(placeholder_text=tr("Hľadať vo všetkých dňoch"), width_chars=25, valign=CENTER); self.hladanie.connect("search-changed", self._hladaj); self.hladanie.connect("stop-search", lambda e: e.set_text(""))
        m = Gio.Menu(); m.append(tr("Vymazať tento deň…"), "win.vymaz-den"); m.append(tr("Vymazať celý denník…"), "win.vymaz-vsetko"); self.ponuka = trieda(Gtk.MenuButton(icon_name="view-more-symbolic", menu_model=m, tooltip_text=tr("Ďalšie možnosti"), valign=CENTER), "flat", "y-ikonove"); h.pack_end(self.ponuka); h.pack_end(self.hladanie)
        for meno, f in (("vymaz-den", self._vymaz_den), ("vymaz-vsetko", self._vymaz_vsetko), ("hladaj", lambda: self.hladanie.grab_focus())): a = Gio.SimpleAction.new(meno, None); a.connect("activate", lambda *_, f=f: f()); self.add_action(a)
        app.set_accels_for_action("win.hladaj", ["<Control>f"])
        self.dni = trieda(Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE), "y-dni"); self.dni.connect("row-selected", self._vybral); self.telo = trieda(stlpec(0), "y-obsah", "y-listy"); self.rolka = rolovanie(self.telo, hexpand=True)
        t = Adw.ToolbarView(content=rad(0, trieda(stlpec(0, rolovanie(self.dni, vexpand=True), width_request=212), "y-bok"), self.rolka)); t.add_top_bar(h); self.set_content(t)
        self.d.k.mkdir(parents=True, exist_ok=True, mode=0o700); self.strazca = Gio.File.new_for_path(str(self.d.k)).monitor_directory(0, None); self.strazca.connect("changed", self._zmenilo_sa); self._dni()
    def prepni(self, argv):
        p, r = okno.prepinac(argv, "projekt"), okno.prepinac(argv, "relacia"); self.hladanie.set_text(""); self.text = ""; self.kolko = NARAZ
        if p or r: self.projekt, self.relacia, self.den = p or "", r or "", ""
        elif not self.den: self.projekt = self.relacia = ""; self.den = next(iter(self.d.dni()), "")
        self._dni(); self._ukaz(True)
    # ------------------------------------------------------------ údaje
    def _tahy(self, den):
        """ťahy dňa; súbor sa číta znova, len keď pribudol"""
        try: s = os.stat(self.d.k / f"{den}.jsonl"); z = (s.st_mtime_ns, s.st_size)
        except OSError: return []
        if self.pamat.get(den, (None,))[0] != z: self.pamat[den] = (z, prehlady.tahy(self.d.den(den)))
        return self.pamat[den][1]
    def _zmenilo_sa(self, _m, f, _g, _u):
        if self.caka or not (f.get_basename() or "").endswith(".jsonl"): return
        def rob(): self.caka = 0; self._dni(); self._ukaz(); return False
        self.caka = GLib.timeout_add(350, rob)
    def _zozbieraj(self, hotovo):
        """nazbiera ťahy pre to, čo je vybrané; hľadanie cez všetky dni beží mimo okna"""
        self.beh += 1; beh, den, p, r, text, kolko = self.beh, self.den, self.projekt, self.relacia, self.text, self.kolko
        def sedi(t): return (not p or t["projekt"] == p) and (not r or t["relacia"] == r)
        if den and not text: v = [(den, t) for t in reversed(self._tahy(den)) if sedi(t)]; return hotovo(v[:kolko], len(v) > kolko)
        def rob():
            o = []
            for d in self.d.dni():
                if self.beh != beh: return
                o += [(d, t) for t in reversed(prehlady.hladaj(self._tahy(d), text) if text else self._tahy(d)) if sedi(t)]
                if len(o) > kolko: break
            GLib.idle_add(lambda: (self.beh == beh and hotovo(o[:kolko], len(o) > kolko)) and False)
        threading.Thread(target=rob, daemon=True).start()
    # ------------------------------------------------------------ dni vľavo
    def _dni(self):
        dni, dnes = self.d.dni(), datetime.date.today()
        if getattr(self, "_mam", None) != (dni, dnes):
            self._mam = (dni, dnes); self.dni.handler_block_by_func(self._vybral); vyprazdni(self.dni)
            for x in dni:
                d = datetime.date.fromisoformat(x); n = prehlady.nazov_dna(d, dnes); druhy = prehlady.datum(d, dnes); r = Gtk.ListBoxRow(child=stlpec(1, napis(n, "y-tucne"), napis(prehlady.TYZDEN[d.weekday()].lower() if n == druhy else druhy, "y-popis"))); r.den = x; self.dni.append(r)
            self.dni.handler_unblock_by_func(self._vybral)
        self.dni.handler_block_by_func(self._vybral); r = self.dni.get_first_child(); ciel = None
        while r: ciel = r if r.den == self.den and not self.text else ciel; r = r.get_next_sibling()
        self.dni.select_row(ciel) if ciel else self.dni.unselect_all(); self.dni.handler_unblock_by_func(self._vybral)
        self.hladanie.set_placeholder_text(tr("Hľadať v projekte {}", self.projekt) if self.projekt and not self.den else tr("Hľadať vo všetkých dňoch"))
        self.lookup_action("vymaz-den").set_enabled(bool(self.den) and not self.text); self.lookup_action("vymaz-vsetko").set_enabled(bool(dni)); self.ponuka.set_visible(bool(dni))
    def _vybral(self, _z, r):
        if r: self.den, self.projekt, self.relacia, self.kolko = r.den, "", "", NARAZ; self.text = ""; self.hladanie.set_text(""); self._dni(); self._ukaz(True)
    def _hladaj(self, e):
        t = e.get_text().strip()
        if t != self.text:
            self.text, self.kolko = t, NARAZ
            if not t and not self.den and not self.projekt and not self.relacia: self.den = next(iter(self.d.dni()), "")
            self._dni(); self._ukaz(True)
    def _projekt(self, p): self.den, self.projekt, self.relacia, self.kolko = "", p, "", NARAZ; self._dni(); self._ukaz(True)
    def _zrus(self): self.projekt = self.relacia = ""; self.den = next(iter(self.d.dni()), ""); self._dni(); self._ukaz(True)
    # ------------------------------------------------------------ obsah vpravo
    def _ukaz(self, hore=False): self._zozbieraj(lambda v, viac: self._vykresli(v, viac, hore))
    def _nadpis(self, v):
        dnes = datetime.date.today()
        if self.text: return tr("Hľadanie „{}“", self.text), tr("v projekte {}", self.projekt) if self.projekt else tr("vo všetkých dňoch"), False
        if self.relacia: z = next((t["zadanie"] for _d, t in reversed(v) if t["zadanie"]), ""); return tr("Jedna práca"), z, True
        if self.projekt and not self.den: return self.projekt, tr("Všetko, čo sa v projekte robilo"), True
        if not self.den: return tr("Denník"), "", False
        d = datetime.date.fromisoformat(self.den); n, m = prehlady.nazov_dna(d, dnes), prehlady.datum(d, dnes); return n, prehlady.TYZDEN[d.weekday()] + ("" if n == m else f" {m}"), False
    def _vykresli(self, v, viac, hore):
        kde = self.rolka.get_vadjustment().get_value(); vyprazdni(self.telo); nadpis, popis, zrusit = self._nadpis(v)
        if not v and not self.text and not self.d.dni(): self.telo.append(self._prazdne("yuto-dennik-symbolic", tr("Zatiaľ prázdny"), tr("Keď Claudovi niečo zadáš, nájdeš tu, čo pri tom urobil, aké príkazy spustil a ako to dopadlo. Denník ostáva len v tomto počítači."))); return
        self.telo.append(rad(12, stlpec(2, napis(nadpis, "y-nadpis"), napis(popis, "y-text", zalom=True, lines=2) if popis else None, hexpand=True), ikonove("window-close-symbolic", tr("Späť na dnešok"), self._zrus) if zrusit else None, margin_bottom=18))
        if self.den and not self.text:
            p = list(dict.fromkeys(t["projekt"] for t in self._tahy(self.den) if t["projekt"]))
            if len(p) > 1 or self.projekt:
                r = trieda(Adw.WrapBox(child_spacing=6, line_spacing=6, margin_bottom=16), "y-cipy"); prvy = None
                for x in ["", *p]:
                    b = trieda(Gtk.ToggleButton(label=x or tr("Všetko"), active=x == self.projekt, group=prvy), "y-cip"); prvy = prvy or b; b.connect("toggled", lambda b, x=x: b.get_active() and (setattr(self, "projekt", x), self._ukaz(True))); r.append(b)
                self.telo.append(r)
        if not v: self.telo.append(self._prazdne("edit-find-symbolic", tr("Nič sa nenašlo"), tr("Skús iné slovo. Hľadá sa v zadaniach, príkazoch aj v názvoch súborov."), (tr("Hľadať všade"), lambda: self._projekt("")) if self.projekt or self.relacia else None) if self.text else self._prazdne("yuto-dennik-symbolic", tr("Tu nič nie je"), "")); return
        den = None
        for d, t in v:
            if d != den and (not self.den or self.text): x = datetime.date.fromisoformat(d); self.telo.append(napis(prehlady.nazov_dna(x, datetime.date.today()), "y-cas", margin_top=0 if den is None else 14, margin_bottom=8))
            den = d; self.telo.append(self._samo(t) if t["samo"] else self._tah(d, t))
        if viac: self.telo.append(tlacidlo(tr("Ukázať staršie"), self._dalsie, "y-tlacidlo", halign=CENTER, margin_top=14))
        GLib.idle_add(lambda: self.rolka.get_vadjustment().set_value(0 if hore else kde) and False)
    def _dalsie(self): self.kolko += NARAZ; self._ukaz()
    def _prazdne(self, symbol, nadpis, text, akcia=None): return stlpec(10, ikona(symbol, 40, "y-popis"), napis(nadpis, "y-nadpis", "mensi", xalign=.5), napis(text, "y-text", zalom=True, xalign=.5, justify=Gtk.Justification.CENTER, max_width_chars=52) if text else None, tlacidlo(akcia[0], akcia[1], "y-tlacidlo", halign=CENTER, margin_top=10) if akcia else None, valign=CENTER, vexpand=True)
    def _samo(self, t):
        x = t["samo"]; v = x["vysledok"]; popis = tr("Nepovolil si to") if v == "zamietnute" else x["detail"]
        return trieda(rad(12, ikona({"ok": _SAMO[x["druh"]], "zamietnute": "action-unavailable-symbolic"}.get(v, "dialog-warning-symbolic"), 16, "y-znak", {"ok": "", "zamietnute": "nie"}.get(v, "zle"), valign=START, margin_top=2), stlpec(2, napis(x["text"], "y-tucne", zalom=True), napis(popis, "y-popis", zalom=True) if popis else None, hexpand=True), napis(prehlady.hodiny(x["cas"]), "y-popis", valign=START, margin_top=1)), "y-samo")
    def _tah(self, den, t):
        k = (den, t["cas"], t["relacia"]); kon = t["koniec"]; zle = bool(kon) and kon["vysledok"] != "ok"
        vrch = rad(12, okno.Listky(20, "ty"), napis(t["zadanie"] or tr("Pokračovanie práce"), "y-tucne", zalom=True, lines=4, hexpand=True, valign=START)); vrch.get_first_child().set_valign(START)
        if t["projekt"] and not (self.projekt or self.relacia): b = tlacidlo(t["projekt"], lambda p=t["projekt"]: self._projekt(p), "y-cip", "maly", tip=tr("Ukázať celý projekt"), valign=START); vrch.append(b)
        if t["relacia"] and (z := prehlady.kde_bezala(self.dom, t["relacia"])): b = ikonove("yuto-on-symbolic", tr("Pokračovať v tejto práci"), lambda: self._pokracuj(t["relacia"], z), "mini"); b.set_valign(START); vrch.append(b)
        vrch.append(napis(prehlady.hodiny(t["cas"]), "y-popis", valign=START, margin_top=1)); karta = trieda(stlpec(10, vrch), "y-list")
        if kon or t["kroky"]:
            text = kon["text"] if kon else tr("Ešte na tom pracuje"); s = stlpec(0, napis(text, "" if kon and not zle else "y-text", zalom=True), napis(kon["detail"], "y-popis", zalom=True, lines=3, margin_top=4) if zle and kon["detail"] and kon["detail"] != text else None, hexpand=True); karta.append(rad(12, okno.Listky(20, "claude" if not zle else "stoji"), s)); karta.get_last_child().get_first_child().set_valign(START)
            if t["sumar"]:
                kroky = trieda(stlpec(9, *(self._krok(x) for x in t["kroky"]), margin_top=6), "y-kroky"); o = Gtk.Revealer(child=kroky, reveal_child=k in self.rozbalene, transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, transition_duration=180); sipka = ikona("pan-down-symbolic" if k in self.rozbalene else "pan-end-symbolic", 14)
                def prepni():
                    a = not o.get_reveal_child(); o.set_reveal_child(a); sipka.set_from_icon_name("pan-down-symbolic" if a else "pan-end-symbolic"); (self.rozbalene.add if a else self.rozbalene.discard)(k); b.update_state([Gtk.AccessibleState.EXPANDED], [a])
                b = tlacidlo(rad(6, sipka, napis(t["sumar"])), prepni, "flat", "y-sumar", halign=START, margin_top=3); s.append(b); s.append(o)
        return karta
    def _krok(self, x):
        v, detail = x["vysledok"], x["detail"]; subor = x["druh"] == "subor"; dom = str(self.dom)
        if subor: detail = "~" + detail[len(dom):] if detail.startswith(dom + "/") else detail
        r = rad(10, ikona(_KROK[x["druh"]] if v == "ok" else "dialog-warning-symbolic" if v == "chyba" else "action-unavailable-symbolic", 14, "y-znak", {"ok": "", "chyba": "zle"}.get(v, "nie"), valign=START, margin_top=3),
            stlpec(1, napis(x["text"], zalom=True), napis(detail, "y-mono", "y-popis", zalom=True, lines=6, selectable=True, focusable=False) if detail and detail != x["text"] else None, napis(tr("Nepodarilo sa") if v == "chyba" else tr("Nepovolil si to"), "y-popis", "zle" if v == "chyba" else "") if v != "ok" else None, hexpand=True))
        if subor and os.path.exists(x["detail"]): b = ikonove("folder-symbolic", tr("Ukázať v Súboroch"), lambda: self._subor(x["detail"]), "mini"); b.set_valign(START); r.append(b)
        return r
    # ------------------------------------------------------------ akcie
    def _subor(self, cesta): Gio.bus_get_sync(Gio.BusType.SESSION, None).call("org.freedesktop.FileManager1", "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1", "ShowItems", GLib.Variant("(ass)", ([Gio.File.new_for_path(cesta).get_uri()], "")), None, 0, -1, None, None)
    def _pokracuj(self, relacia, kde):
        if any(x["id"] == relacia for x in self.praca.stav.get("prace", [])): self.praca.volaj("Otvor", "(s)", (relacia,)); return
        subprocess.Popen(["/usr/bin/yuto-terminal", f"--working-directory={kde}", "-e", "claude", "--resume", relacia], stdin=subprocess.DEVNULL, start_new_session=True)
    def _zmaz(self, dni):
        for d in dni: (self.d.k / f"{d}.jsonl").unlink(missing_ok=True)
        self.den = ""; self._zrus()
    def _vymaz_den(self): d = self.den; okno.otazka(self, tr("Vymazať tento deň?"), tr("Záznamy zmiznú natrvalo. Súbory ani projekty sa nezmenia."), tr("Vymazať deň"), lambda: self._zmaz([d]), True, tr("Nechať"))
    def _vymaz_vsetko(self): okno.otazka(self, tr("Vymazať celý denník?"), tr("Zmiznú záznamy zo všetkých dní, vrátiť sa nedajú. Súbory ani projekty sa nezmenia."), tr("Vymazať všetko"), lambda: self._zmaz(self.d.dni()), True, tr("Nechať"))

def main():
    GLib.set_prgname("os.yuto.Dennik"); GLib.set_application_name(tr("Denník")); return okno.Aplikacia("os.yuto.Dennik", Okno).run(sys.argv)
