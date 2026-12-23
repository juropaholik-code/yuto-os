"""Návrat: časová os verzií systému. Pri každej povie, čo zmizne a čo ostane, a vráti systém jedným tlačidlom."""
import datetime
import json
import os
import sys
import time
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, Graphene, GLib, Gtk, Pango
from . import okno, prehlady, verzie
from .jazyk import JAZYK, preklad, prijate
from .okno import CENTER, END, START, hlavicka, ikona, napis, noc, rad, rolovanie, stlpec, tlacidlo, trieda, vyprazdni
from .projekty import SYSTEM

tr = preklad("navrat")

VERZIE = os.environ.get("YUTO_VERZIE", "/var/lib/yuto/verzie")
_KTO = {"claude": ("claude", "aiSoft"), "ty": ("ty", "youSoft"), "system": ("ticho", "up")}

class Bod(Gtk.Widget):
    """bod časovej osi: čiara a na nej dlaždica s lístkom toho, kto verziu urobil"""
    __gtype_name__ = "YutoBod"
    def __init__(self, autor, prvy, posledny):
        super().__init__(accessible_role=Gtk.AccessibleRole.PRESENTATION); self.autor, self.prvy, self.posledny, self.vybrany = autor, prvy, posledny, False
        s = Adw.StyleManager.get_default(); i = s.connect("notify::dark", lambda *_: self.queue_draw()); self.connect("destroy", lambda *_: s.disconnect(i))
    def do_measure(self, smer, _pre): v = 44 if smer == Gtk.Orientation.HORIZONTAL else 76; return v, v, -1, -1
    def do_snapshot(self, s):
        w, h, n = self.get_width(), self.get_height(), noc(); y = (h - 44) / 2; c = okno.farba("btn2" if self.vybrany or n else "line", n); r = lambda y0, y1: s.append_color(c, Graphene.Rect().init(w / 2 - 1.5, y0, 3, max(0, y1 - y0)))
        stav, plocha = _KTO.get(self.autor, ("spolu", None)); hrana = 0 if plocha or self.vybrany else 6
        if not self.prvy: r(0, y + hrana)
        if not self.posledny: r(y + 44 - hrana, h)
        if plocha or self.vybrany: okno.kresli_plochu(s, w / 2 - 22, y, 44, 44, 14, okno.farba("up" if self.vybrany else plocha, n))
        okno.kresli_listky(s, w / 2 - 12.5, y + 9, 25, stav, n)

class Okno(Adw.ApplicationWindow):
    __gtype_name__ = "YutoNavratOkno"
    def __init__(self, app):
        super().__init__(application=app, title=tr("Návrat"), default_width=980, default_height=540, width_request=760, height_request=440, icon_name="os.yuto.Navrat")
        self.system = okno.System(self._postup); self.sklad = verzie.Sklad(VERZIE); self.praca = None; self.verzie, self.vybrana, self.cakanie, self.nova = [], 0, "", False; self.podiel = {}; self.hned = self.dohladu = False; self.lista = self.krok = self.zaznam = None
        h, _n, _p = hlavicka("os.yuto.Navrat", tr("Návrat"), tr("verzie systému"))
        self.zoznam = trieda(Gtk.ListBox(selection_mode=Gtk.SelectionMode.BROWSE), "y-os"); self.zoznam.connect("row-selected", self._vybral)
        self.obnov = tlacidlo(rad(10, ikona("view-refresh-symbolic"), napis(tr("Aktualizovať systém"))), self._aktualizuj, "y-tlacidlo", "y-dole", tip=tr("Stiahne čerstvú Fedoru a postaví z nej novú verziu vedľa tejto"))
        d = verzie.den_zakladu(); vek = napis(tr("Fedora z {}", prehlady.datum(d, datetime.date.today())), "y-popis", xalign=.5, margin_bottom=14) if d else None
        bok = trieda(stlpec(0, rolovanie(self.zoznam, vexpand=True), self.obnov, vek, width_request=350), "y-bok"); self.prava = Adw.Bin(hexpand=True); self.oznam = Adw.ToastOverlay(child=rad(0, bok, self.prava))
        t = Adw.ToolbarView(content=self.oznam); t.add_top_bar(h); self.set_content(t); self.nacitaj()
    def prepni(self, argv):
        v = okno.prepinac(argv, "verzia")
        if v and v.isdigit(): self.vybrana = int(v); self.dohladu = True; self._vyber(); self._ukaz()
        if "--aktualizuj" in argv: self.hned = True; self._hned()
    def _hned(self):
        """aktualizácia, o ktorú si človek povedal v paneli Na ťahu; počká, kým sa načítajú verzie"""
        if not self.hned or not self.verzie: return
        self.hned = False
        if self.obnov.get_sensitive(): self._aktualizuj()
    # ------------------------------------------------------------ údaje
    def nacitaj(self, vyber=0):
        def po(v, chyba):
            if v is None: self.prava.set_child(self._prazdne("dialog-warning-symbolic", tr("Verzie sa nedajú načítať"), chyba, (tr("Skúsiť znova"), self.nacitaj))); return
            self.verzie = [x | {"popis": prijate(x["popis"])} for x in json.loads(v[0])["verzie"]]; cisla = [x["verzia"] for x in self.verzie]
            if vyber: self.vybrana = vyber
            if self.vybrana not in cisla: self.vybrana = prehlady.vychodzia(self.verzie)
            self._zoznam(); self._ukaz(); self._hned()
        self.system.volaj("Verzie", navrat="(s)", hotovo=po)
    def daj(self, n): return next((x for x in self.verzie if x["verzia"] == n), None)
    def _teraz(self): return next((x["verzia"] for x in self.verzie if x["teraz"]), 0)
    def _postup(self, n, stav, podiel, text):
        if stav == "vracia":
            if self.cakanie: self.cakanie = text; self._ukaz()
            return
        text = prijate(text); self.podiel[n] = (podiel, text); x = self.daj(n)
        if stav != "stavia" or not x: self.nacitaj(n if self.nova and not x else 0); self.nova = self.nova and bool(x)
        elif n == self.vybrana and self.lista: self.lista.set_fraction(podiel); self.krok.set_text(text); self._dopln_zaznam(n)
    # ------------------------------------------------------------ ľavá strana
    def _zoznam(self):
        self.zoznam.handler_block_by_func(self._vybral); vyprazdni(self.zoznam); t = time.time()
        for i, x in enumerate(self.verzie):
            b = Bod("prva" if x["verzia"] == 1 else x["autor"], i == 0, i == len(self.verzie) - 1); s = prehlady.stitok(x)
            obsah = rad(14, b, stlpec(1, napis(x["popis"], "y-tucne", zalom=True, lines=2, ellipsize=Pango.EllipsizeMode.END), napis(prehlady.kedy(x["cas"], t), "y-popis"), hexpand=True, valign=CENTER), trieda(napis(s[0]), "y-stitok", s[1], "maly") if s else None); [d.set_valign(CENTER) for d in (obsah.get_last_child(),) if s]
            podklad = trieda(Gtk.Box(margin_top=4, margin_bottom=4), "y-vyber"); o = Gtk.Overlay(child=podklad); trieda(obsah, "y-bod"); o.add_overlay(obsah); o.set_measure_overlay(obsah, True)
            r = Gtk.ListBoxRow(child=o); r.verzia, r.bod = x["verzia"], b; r.update_property([Gtk.AccessibleProperty.LABEL], [f"{x['popis']}, {prehlady.kedy(x['cas'], t)}{', ' + s[0] if s else ''}"]); self.zoznam.append(r)
        self.zoznam.handler_unblock_by_func(self._vybral); self._vyber(); self._smie_obnovit()
    def _smie_obnovit(self): self.obnov.set_sensitive(not any(x["stav"] == "stavia" for x in self.verzie))
    def _riadky(self):
        r = self.zoznam.get_first_child()
        while r: yield r; r = r.get_next_sibling()
    def _vyber(self):
        for r in self._riadky():
            if r.verzia == self.vybrana: self.zoznam.select_row(r); self.dohladu and GLib.timeout_add(120, self._dohladu, r)
    def _dohladu(self, r):
        """verzia, na ktorú sa prišlo odkazom, môže byť pod okrajom zoznamu; posunie ho k nej až po rozložení"""
        if self.dohladu and r.get_mapped(): self.dohladu = False; r.grab_focus()
        return self.dohladu and r.get_root() is not None
    def _vybral(self, _z, r):
        for x in self._riadky():
            v = x is r
            if x.bod.vybrany != v: x.bod.vybrany = v; x.bod.queue_draw()
        if r and r.verzia != self.vybrana: self.vybrana = r.verzia; self._ukaz()
    # ------------------------------------------------------------ pravá strana
    def _prazdne(self, symbol, nadpis, text, akcia=None): return trieda(stlpec(10, ikona(symbol, 40, "y-popis"), napis(nadpis, "y-nadpis", "mensi", zalom=True, xalign=.5, justify=Gtk.Justification.CENTER), napis(text, "y-text", zalom=True, xalign=.5, justify=Gtk.Justification.CENTER), tlacidlo(akcia[0], akcia[1], "y-tlacidlo", halign=CENTER, margin_top=12) if akcia else None, valign=CENTER, vexpand=True), "y-obsah")
    @staticmethod
    def _veta(symbol, nadpis, text, druh=""): return rad(14, ikona(symbol, 18, "y-znak", *([druh] if druh else []), valign=START, margin_top=2), stlpec(3, napis(nadpis, "y-tucne"), napis(text, "y-text", zalom=True), hexpand=True))
    def _ukaz(self):
        x = self.daj(self.vybrana); self.lista = self.krok = self.zaznam = None
        if not self.verzie: return
        if not x: self.prava.set_child(self._prazdne("yuto-navrat-symbolic", tr("Zatiaľ jediná verzia"), tr("Keď sa systém zmení, pribudne tu ďalšia a medzi nimi sa dá prechádzať."))); return
        n, t = x["verzia"], self._teraz(); telo = stlpec(20, margin_top=26); dole = rad(12, valign=END, vexpand=True)
        if x["stav"] == "stavia":
            p, text = self.podiel.get(n, (0, tr("Pripravuje sa"))); self.lista = Gtk.ProgressBar(fraction=p); self.krok = napis(text, "y-popis", "y-mono"); self.zaznam = napis("", "y-mono", "y-zaznam-text", selectable=True, focusable=False, valign=END, vexpand=True)
            telo.append(napis(tr("Stavia sa bokom, bežiaci systém sa nemení. Môžeš pokojne pracovať ďalej."), "y-text", zalom=True)); telo.append(stlpec(8, self.lista, self.krok)); telo.append(trieda(self._zaznam_okno(120), "y-zaznam")); telo.set_vexpand(True); dole.set_vexpand(False); dole.set_margin_top(20)
            dole.append(tlacidlo(tr("Zrušiť stavbu"), lambda: okno.otazka(self, tr("Zrušiť stavbu novej verzie?"), tr("Systém ostane, ako je."), tr("Zrušiť stavbu"), lambda: self.system.volaj("Zrus"), True, tr("Nechať stavať")), "y-tlacidlo", "velke")); self._dopln_zaznam(n)
        elif x.get("zrusena"): telo.append(self._veta("action-unavailable-symbolic", tr("Stavbu si zrušil"), tr("Bežiaceho systému sa to netýka, ostal, ako bol. Recept v projekte Systém ostal upravený.")))
        elif x["stav"] == "zlyhala":
            telo.append(self._veta("dialog-warning-symbolic", tr("Táto verzia sa nepostavila"), prijate(x.get("chyba")) or tr("Podrobnosti sú v zázname."), "zle")); telo.append(self._veta("object-select-symbolic", tr("Nič sa nepokazilo"), tr("Bežiaceho systému sa to netýka, ostal, ako bol."), "dobre")); self.zaznam = napis("", "y-mono", "y-zaznam-text", selectable=True, focusable=False, valign=END, vexpand=True)
            telo.append(trieda(self._zaznam_okno(90), "y-zaznam")); telo.set_vexpand(True); dole.set_vexpand(False); dole.set_margin_top(20); self._dopln_zaznam(n)
            if x.get("chyba") == verzie.BEZ_SIETE: dole.append(tlacidlo(rad(10, ikona("view-refresh-symbolic"), napis(tr("Skúsiť znova"))), lambda: self._znova(x), "y-tlacidlo", "velke", "hlavne"))
            else: dole.append(tlacidlo(rad(10, ikona("yuto-on-symbolic"), napis(tr("Nechať Clauda opraviť"))), lambda: self._oprav(x), "y-tlacidlo", "velke", "hlavne"))
        elif x["teraz"]:
            vznik = prehlady.kedy(x["cas"], time.time())
            telo.append(self._veta("yuto-symbolic", tr("Túto verziu práve používaš"), tr("Vznikla {}", vznik[:1].lower() + vznik[1:]) if n != 1 else tr("Je s tebou od začiatku"))); telo.append(self._veta("yuto-zadanie-symbolic", tr("Chceš niečo zmeniť?"), tr("Povedz to Claudovi. Postaví novú verziu vedľa tejto a spustíš ju, keď budeš chcieť."))); dalsia = next((v for v in self.verzie if v["dalsia"]), None)
            if dalsia: telo.append(self._veta("system-reboot-symbolic", tr("Po reštarte ju vystrieda"), dalsia["popis"]))
            dole.append(tlacidlo(tr("Zmeniť systém…"), lambda: okno.plocha("UkazZadanieV", "(ss)", (SYSTEM, "")), "y-tlacidlo", "velke", "hlavne")); dole.append(tlacidlo(tr("Čo je v recepte"), lambda: self._rozdiely(None, n), "y-tlacidlo", "velke"))
        else:
            for s, nadpis, text in prehlady.co_sa_stane(self.verzie, n): telo.append(self._veta(s, nadpis, text, "dobre" if s == "object-select-symbolic" else ""))
            if x["dalsia"]: dole.append(tlacidlo(rad(10, ikona("system-reboot-symbolic"), napis(tr("Reštartovať"))), okno.restartuj, "y-tlacidlo", "velke", "hlavne")); dole.append(tlacidlo(tr("Ostať pri terajšej"), lambda: self._vrat(t), "y-tlacidlo", "velke")); popis = tr("Spustí sa po reštarte")
            elif x["da_sa"]: dole.append(tlacidlo(rad(10, ikona("yuto-navrat-symbolic"), napis(tr("Vrátiť systém sem") if n < t else tr("Prejsť na túto verziu"))), lambda: self._vrat(n), "y-tlacidlo", "velke", "hlavne")); dole.append(tlacidlo(tr("Ukázať rozdiely"), lambda: self._rozdiely(t, n), "y-tlacidlo", "velke")); popis = tr("Prejaví sa po reštarte")
            else: popis = tr("Táto verzia už na disku nie je, uvoľnila miesto novším")
            dole.append(napis(self.cakanie or popis, "y-popis", hexpand=True, xalign=1, zalom=True)); dole.set_sensitive(not self.cakanie)
        self.prava.set_child(rolovanie(trieda(stlpec(4, napis(prehlady.kedy(x["cas"], time.time()), "y-cas"), napis(x["popis"], "y-nadpis", zalom=True), telo, dole), "y-obsah"), propagate_natural_height=True))
    def _zaznam_okno(self, vyska):
        """záznam stavby sa drží na konci, tam je to najnovšie aj chyba"""
        r = rolovanie(self.zaznam, vexpand=True, min_content_height=vyska); v = r.get_vadjustment(); konci = [True]    # kto si odroluje vyššie, toho nový riadok nevyruší
        v.connect("value-changed", lambda _v: konci.__setitem__(0, v.get_value() >= v.get_upper() - v.get_page_size() - 8))
        v.connect("changed", lambda _v: GLib.idle_add(lambda: konci[0] and v.set_value(v.get_upper()) and False))    # až po rozložení, počas neho by sa posun stratil
        return r
    def _dopln_zaznam(self, n):
        if not self.zaznam: return
        try:
            with open(self.sklad.k / str(n) / "postav.log", "rb") as f: f.seek(0, 2); f.seek(max(0, f.tell() - 24000)); self.zaznam.set_text(prehlady.chvost(f.read().decode("utf-8", "replace"), 60))
        except OSError: self.zaznam.set_text("")
    # ------------------------------------------------------------ akcie
    def _sprav(self, metoda, typ, hodnoty, navrat, potom):
        self.cakanie = tr("Čaká na tvoje heslo…"); self._ukaz(); self.obnov.set_sensitive(False)
        def po(v, chyba):
            self.cakanie = ""; self._smie_obnovit()
            if not chyba: potom(v); return
            self._ukaz()
            if chyba in (prijate("Človek to nepovolil."), prijate("Žiadosť sa zrušila.")): self.oznam.add_toast(Adw.Toast(title=tr("Nič sa nezmenilo")))
            else: okno.sprava(self, tr("Nepodarilo sa to"), chyba)
        self.system.volaj(metoda, typ, hodnoty, navrat, po)
    def _vrat(self, n): self._sprav("Vrat", "(u)", (n,), None, lambda _v: self.nacitaj(n))
    def _aktualizuj(self): self._sprav("Obnov", None, (), "(u)", lambda v: self.nacitaj(v[0]))
    def _znova(self, x):
        """recept je v poriadku, chýbal len internet"""
        if x["autor"] == "system": return self._aktualizuj()
        def po(p, r):
            ch = p.communicate_utf8_finish(r)[2].strip(); self.nova = False
            if p.get_exit_status() not in (0, 3, 126) and not any(v["stav"] == "stavia" for v in self.verzie): okno.sprava(self, tr("Nepodarilo sa to"), ch[-300:])
        self.nova = True; Gio.Subprocess.new(["yuto", "postav", x["popis"]], Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_PIPE).communicate_utf8_async(None, None, po)
    def _oprav(self, x):
        text = tr("Nová verzia systému „{}“ sa nepostavila. Záznam stavby je v {}/{}/postav.log. Zisti príčinu, oprav recept v tomto priečinku a postav ho znova cez yuto postav.", x['popis'], self.sklad.k, x['verzia']); self.praca = self.praca or okno.Praca()
        self.praca.volaj("Zadaj", "(ssas)", (text, SYSTEM, []), "(ss)", lambda v, ch: self.oznam.add_toast(Adw.Toast(title=tr("Claude na tom pracuje, uvidíš ho v hornej lište"))) if v and v[0] == "ok" else okno.sprava(self, tr("Claude to zatiaľ nezačal"), ch or (v and v[1]) or tr("V novom okne treba ešte niečo potvrdiť.")))
    def _recept(self, n, druhy=None): return verzie.v_reci(verzie.precitaj(self.sklad.zdroj(n)), druhy or verzie.povodny(verzie.vzor_v(JAZYK)))
    def _rozdiely(self, z, n):
        """rozdiel receptov dvoch verzií, alebo celý recept jednej"""
        nove = self._recept(n, z and verzie.precitaj(self.sklad.zdroj(z)))
        r = verzie.zmeny(self._recept(z, nove), nove, tr("(binárny súbor)")) if z else [f"  {('' if c == 'Containerfile' else '[' + c + '] ')}{y}" for c, t in nove.items() for y in (t or tr("(binárny súbor)")).rstrip("\n").split("\n")]; b = trieda(stlpec(0), "y-recept")
        for x in r: b.append(trieda(napis(x, "y-mono", zalom=True), "pribudne" if x[0] == "+" else "zmizne" if x[0] == "-" else ""))
        if not r: b = self._prazdne("view-refresh-symbolic", tr("Recept je rovnaký"), tr("Líšia sa len verziami programov z Fedory."))
        t = Adw.ToolbarView(content=rolovanie(b, propagate_natural_height=True)); t.add_top_bar(trieda(Adw.HeaderBar(title_widget=Adw.WindowTitle(title=tr("Rozdiely") if z else tr("Recept systému"), subtitle=tr("Čo v recepte zmizne a čo pribudne") if z else self.daj(n)["popis"])), "y-lista")); Adw.Dialog(child=t, content_width=640, content_height=440).present(self)

def main():
    GLib.set_prgname("os.yuto.Navrat"); GLib.set_application_name(tr("Návrat")); return okno.Aplikacia("os.yuto.Navrat", Okno).run(sys.argv)
