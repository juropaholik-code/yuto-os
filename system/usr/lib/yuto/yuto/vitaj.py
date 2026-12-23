"""Vitaj: prvé kroky v systéme. Účet pre Clauda, vzhľad a prvý projekt; otvoriť sa dá kedykoľvek znova."""
import os
import sys
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1"); gi.require_version("Vte", "3.91")
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GioUnix, GLib, Graphene, Gsk, Gtk, Vte
from . import fedora, okno, prehlady
from .jazyk import preklad
from .okno import CENTER, END, FARBY, START, ikona, ikonove, napis, rad, stlpec, tlacidlo, trieda, vyprazdni
from .projekty import SYSTEM
from .terminal import OBAL, ukonci, zafarbi

tr = preklad("vitaj")

ZNAK = Path.home() / ".config/yuto/vitaj-hotovo"; TAPETY = Path("/usr/share/backgrounds/yuto")
KROKY = (tr("Ty"), "Claude Code", tr("Vzhľad"), tr("Prvý projekt"))      # po výmene Fedory je namiesto prvého „Z Fedory“, účet tam prišiel hotový

class Rastlina(Gtk.Widget):
    """kopec s dvoma listami: ľavý si ty, pravý dorastie, keď sa prihlási Claude"""
    __gtype_name__ = "YutoRastlina"
    def __init__(self): super().__init__(hexpand=True, vexpand=True, accessible_role=Gtk.AccessibleRole.PRESENTATION); self.rast, self.anim = 0.0, None
    def vyrast(self, hned=False):
        if self.anim or self.rast: return
        def krok(v): self.rast = v; self.queue_draw()
        if hned: return krok(1.0)
        self.anim = Adw.TimedAnimation(widget=self, value_from=0, value_to=1, duration=1100, easing=Adw.Easing.EASE_OUT_BACK, target=Adw.CallbackAnimationTarget.new(krok)); self.anim.play()
    def do_snapshot(self, s):
        w, h = self.get_width(), self.get_height(); P = Graphene.Point; c = lambda m: okno.farba(m, True); W = Gsk.FillRule.WINDING
        s.save(); s.translate(P().init(w * 52.5 / 330, h - 237)); s.scale(2.3, 2.3); bledy = Gdk.RGBA(); bledy.parse("rgba(255,253,249,.14)"); s.append_fill(okno._R, W, bledy); s.append_fill(okno._L, W, c("you"))
        if self.rast > 0:
            def pravy(f): s.save(); s.translate(P().init(50, 96)); s.scale(self.rast, self.rast); s.translate(P().init(-50, -96)); s.append_fill(okno._R, W, c(f)); s.restore()
            pravy("ai"); s.push_fill(okno._L, W); pravy("both"); s.pop()
        s.restore(); k = Gdk.RGBA(); k.parse("#2E1045"); s.append_fill(Gsk.Path.parse(f"M0 {h - 35}C{w * .3} {h - 66} {w * .61} {h - 66} {w} {h - 28}V{h}H0Z"), W, k)

class Okno(Adw.ApplicationWindow):
    __gtype_name__ = "YutoVitajOkno"
    def __init__(self, app):
        super().__init__(application=app, title=tr("Vitaj"), default_width=950, default_height=590, resizable=False, icon_name="os.yuto.Vitaj"); trieda(self, "y-vitaj")
        self.krok, self.len_ucet, self.vte, self.pid, self.rezim, self.odlozene, self.potom, self.zadane = 1, False, None, 0, "uvod", None, 4, False; s = fedora.stav(); self.fedora = s if s and GLib.get_user_name() in s["ludia"] else None; self.rozhranie, self.pozadie = Gio.Settings(schema_id="org.gnome.desktop.interface"), Gio.Settings(schema_id="org.gnome.desktop.background")
        self.rastlina = Rastlina(); self.kroky = stlpec(18, margin_top=40, margin_start=34, margin_end=20); vlavo = Gtk.Overlay(child=trieda(self.rastlina, "y-panel"), width_request=330, hexpand=False); vlavo.add_overlay(self.kroky)
        self.strany = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=240, hexpand=True, hhomogeneous=True, vhomogeneous=True); o = Gtk.Overlay(child=rad(0, vlavo, self.strany)); z = ikonove("window-close-symbolic", tr("Zavrieť"), self.close); z.set_halign(END); z.set_valign(START); z.set_margin_top(18); z.set_margin_end(18); o.add_overlay(z)
        self.set_content(Gtk.WindowHandle(child=o)); self.praca = okno.Praca(self._stav); self.connect("close-request", self._zatvara)
        self.siet = Gio.NetworkMonitor.get_default(); self.siet.connect("network-changed", self._siet)
    def prepni(self, argv):
        if "--ucet" in argv and self.get_mapped():      # prihlásenie si vypýtala práca, ktorú zadalo práve toto okno
            if self.krok != 1: self._chod(1)
            return
        if self.rezim != "prihlasuje": self.len_ucet = "--ucet" in argv; self._chod(0 if self.fedora and not self.len_ucet and not ZNAK.exists() else 1)
    def _zatvara(self, *_):
        self._ukonci(); ZNAK.parent.mkdir(parents=True, exist_ok=True); ZNAK.touch(); return False
    def _stav(self, s):
        """účet sa mohol prihlásiť aj inde, napríklad v Termináli"""
        if s.get("ucet") and not self.rastlina.rast: self._prihlaseny()
    # ------------------------------------------------------------ kroky a strany
    def _kroky(self):
        vyprazdni(self.kroky)
        if self.len_ucet: return
        for i, n in enumerate((tr("Z Fedory"), *KROKY[1:]) if self.fedora else KROKY):
            hotovy = i < self.krok and (i != 1 or self.rastlina.rast > 0); teraz = i == self.krok
            kruh = trieda(Adw.Bin(child=ikona("check-symbolic", 14) if hotovy else napis(str(i + 1), xalign=.5), valign=CENTER), "y-kruh", "hotovy" if hotovy else "teraz" if teraz else ""); r = rad(12, kruh, trieda(napis(n), "y-tucne" if teraz else ""))
            b = tlacidlo(r, lambda i=i: self._chod(i), "flat", "y-krok"); ide = i > 0 or bool(self.fedora); b.set_can_target(ide); b.set_focusable(ide); b.update_state([Gtk.AccessibleState.SELECTED], [teraz]); self.kroky.append(b)
    def _chod(self, i): self.krok = i; self._kroky(); self._ukaz({0: self._z_fedory, 1: self._ucet, 2: self._vzhlad, 3: self._projekt, 4: self._koniec}[i]())
    def _ukaz(self, w):
        self.strany.add_child(w); self.strany.set_visible_child(w); d = self.strany.get_first_child()
        while d:                                   # predošlá strana sa po prelínaní zahodí
            n = d.get_next_sibling()
            if d is not w: GLib.timeout_add(300, lambda d=d: (d.get_parent() is self.strany and self.strany.remove(d)) and False)
            d = n
    def _strana(self, nadpis, text, *telo, tlacidla=(), hlavne=None):
        w = trieda(stlpec(0, napis(nadpis, "y-nadpis", "velky", zalom=True), napis(text, "y-uvod", zalom=True, max_width_chars=46, margin_top=14) if text else None, *telo, rad(10, *tlacidla, valign=END, vexpand=True)), "y-vitaj-strana")
        if hlavne: self.set_default_widget(hlavne); GLib.idle_add(lambda: (hlavne.get_mapped() and hlavne.grab_focus()) and False)
        return w
    @staticmethod
    def _bod(symbol, nadpis, text, *koniec): return rad(14, trieda(Adw.Bin(child=ikona(symbol, 18), valign=CENTER), "y-dlazdica"), stlpec(1, napis(nadpis, "y-tucne"), napis(text, "y-text", zalom=True), hexpand=True, valign=CENTER), *koniec)
    def _hlavne(self, text, akcia): return tlacidlo(text, akcia, "y-tlacidlo", "velke", "hlavne")
    def _dalej(self): self.close() if self.len_ucet else self._chod(self.krok + 1)
    # ------------------------------------------------------------ 1. keď YUTO OS nahradil Fedoru
    def _z_fedory(self):
        uvod, programy, ostatne = prehlady.z_fedory(self.fedora); b = self._hlavne(tr("Ďalej"), self._dalej); uloha = (prehlady.ULOHA_PROGRAMY, SYSTEM); n = tlacidlo(tr("Zadané") if self.zadane else tr("Navrhnúť"), lambda: navrhni(), "y-tlacidlo", "maly", valign=CENTER, sensitive=not self.zadane)
        def navrhni(): n.set_sensitive(False); self.praca.volaj("Zadaj", "(ssas)", (*uloha, []), "(ss)", zadane)
        def zadane(v, ch):
            if v and v[0] in ("ok", "dovera"): self.zadane = True; n.set_label(tr("Zadané"))
            elif v and v[0] == "ucet": self.rezim, self.odlozene, self.potom, self.zadane = "uvod", uloha, 2, True; self._chod(1)
            else: n.set_sensitive(True); okno.sprava(self, tr("Zadanie sa nepodarilo odovzdať"), ch or (v and v[1]) or tr("Skús to ešte raz."))
        return self._strana(tr("Všetko tvoje je tu"), uvod, stlpec(16, *([self._bod(*programy, n)] if programy else []), *(self._bod(*x) for x in ostatne), margin_top=28), tlacidla=(b,), hlavne=b)
    # ------------------------------------------------------------ 2. Claude Code
    def _ucet(self):
        body = stlpec(16, self._bod("security-high-symbolic", tr("Do systému nesiahne bez tvojho hesla"), tr("O práva správcu žiada zakaždým zvlášť")), self._bod("media-playback-pause-symbolic", tr("Kedykoľvek ho zastavíš"), tr("Super Esc zmrazí všetko, čo robí")), self._bod("yuto-ty-symbolic", tr("Vždy vieš, kto je na ťahu"), tr("V hornej lište svieti jeho list alebo tvoj")), margin_top=28)
        if self.praca.stav.get("ucet") or self.rezim == "prihlaseny":
            self.rastlina.vyrast(True); self._kroky(); b = self._hlavne(tr("Hotovo") if self.len_ucet else tr("Ďalej"), self._dalej); return self._strana(tr("Claude je pripravený"), tr("Si prihlásený vlastným účtom. Odteraz mu stačí povedať, čo treba."), body, tlacidla=(b,), hlavne=b)
        if self.rezim == "prihlasuje": return self._prihlasovanie()
        self.rezim = "uvod"; b = self._hlavne(tr("Prihlásiť sa"), self._prihlas); return self._strana(tr("Druhý list je pre Claude"), ("" if not self.odlozene else tr("Zadanie počká. ") if self.potom == 2 else tr("Projekt je založený a zadanie počká. ")) + tr("Prihlás sa vlastným účtom. Otvorí sa stránka Anthropicu, tam to potvrdíš a vrátiš sa sem. YUTO\u00a0OS tvoje heslo nevidí."), body, tlacidla=(b, tlacidlo(tr("Neskôr"), self._dalej, "y-tlacidlo", "velke")), hlavne=b)
    def _prihlas(self):
        je = self.siet.get_network_available(); self.rezim = "prihlasuje" if je else "bez-siete"; self._ukaz(self._prihlasovanie() if je else self._bez_siete())
    def _bez_siete(self):
        """prehliadač by ukázal len chybu; takto sa človek pripojí a prihlásenie sa pohne samo"""
        wifi = any(Path("/sys/class/net").glob("*/phy80211")); b = self._hlavne(tr("Vybrať Wi‑Fi") if wifi else tr("Nastavenie siete"), lambda: GioUnix.DesktopAppInfo.new(f"gnome-{'wifi' if wifi else 'network'}-panel.desktop").launch([], self.get_display().get_app_launch_context()))
        return self._strana(tr("Najprv treba internet"), tr("Claude pracuje cez internet, bez neho sa nedá prihlásiť. Vyber svoju Wi‑Fi a táto stránka sa pohne ďalej sama.") if wifi else tr("Claude pracuje cez internet, bez neho sa nedá prihlásiť. Zapoj sieťový kábel a táto stránka sa pohne ďalej sama."), tlacidla=(b, tlacidlo(tr("Neskôr"), self._dalej, "y-tlacidlo", "velke")), hlavne=b)
    def _siet(self, _m, je):
        def skus(): self.krok == 1 and self.rezim == "bez-siete" and self.siet.get_network_available() and self._prihlas(); return False
        if je: GLib.timeout_add(1500, skus)        # adresa je skôr než prvá stránka
    def _prihlasovanie(self):
        """prihlasuje sa nezmenený Claude Code; YUTO OS mu len požičia okno a stránku, na ktorú odkáže"""
        self.pid = 0; v = self.vte = Vte.Terminal(hexpand=True, vexpand=True, scrollback_lines=500, allow_hyperlink=True, scroll_on_keystroke=True); farby = lambda *_: (zafarbi(v), v.set_color_background(okno.farba("chrome"))); farby(); v.set_font_scale(.9); v.set_cell_height_scale(1.15); m = Adw.StyleManager.get_default(); i = m.connect("notify::dark", farby); v.connect("unrealize", lambda *_: m.disconnect(i)); self.adresa = ""
        k = Gtk.ShortcutController(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        for x in ("<Control><Shift>v", "<Control>v", "<Shift>Insert"): k.add_shortcut(Gtk.Shortcut(trigger=Gtk.ShortcutTrigger.parse_string(x), action=Gtk.CallbackAction.new(lambda *_: v.paste_clipboard() or True)))
        v.add_controller(k); znova = tlacidlo(tr("Otvoriť stránku znova"), lambda: Gtk.UriLauncher(uri=self.adresa).launch(self, None, None), "y-tlacidlo", sensitive=False); vloz = tlacidlo(tr("Vložiť kód"), lambda: (v.paste_clipboard(), v.grab_focus()), "y-tlacidlo")
        def zmena(*_):
            if not self.adresa: self.adresa = prehlady.adresa(v.get_text_format(Vte.Format.TEXT) or ""); znova.set_sensitive(bool(self.adresa))
        def koniec(_v, stav):
            if self.vte is not v: return
            text = prehlady.chvost(v.get_text_format(Vte.Format.TEXT) or "", 4).strip(); self.vte = None; self.praca.volaj("Ucet", "()", (), "(b)", lambda r, _ch: self._prihlaseny() if r and r[0] else self._neuspech(text))
        def spustene(_v, pid, chyba, *_):
            if self.vte is not v: ukonci(v, pid)       # medzitým to človek zrušil
            elif chyba: self._neuspech(chyba.message)
            else: self.pid = pid
        v.connect("contents-changed", zmena); v.connect("child-exited", koniec); p = {k: h for k, h in os.environ.items() if k not in ("INVOCATION_ID", "JOURNAL_STREAM")} | {"COLORTERM": "truecolor", "TERM_PROGRAM": "yuto-vitaj"}
        v.spawn_async(Vte.PtyFlags.DEFAULT, str(Path.home()), [OBAL, "auth", "login"], [f"{a}={b}" for a, b in p.items()], GLib.SpawnFlags.SEARCH_PATH_FROM_ENVP, None, None, -1, None, spustene); GLib.idle_add(lambda: v.grab_focus() and False)
        return self._strana(tr("Potvrď to v prehliadači"), tr("Otvorila sa stránka Anthropicu. Keď to tam potvrdíš, táto stránka sa sama pohne ďalej. Ak dostaneš kód, vlož ho sem."), trieda(Adw.Bin(child=v, margin_top=22, margin_bottom=22, height_request=172, overflow=Gtk.Overflow.HIDDEN), "y-zaznam", "y-prihlasenie"), tlacidla=(vloz, znova, tlacidlo(tr("Zrušiť"), self._zrus, "y-tlacidlo")))
    def _ukonci(self): v, self.vte = self.vte, None; v and ukonci(v, self.pid)
    def _zrus(self): self._ukonci(); self.rezim = "uvod"; self._chod(1)
    def _neuspech(self, text):
        self.rezim = "uvod"; b = self._hlavne(tr("Skúsiť znova"), self._prihlas); self._ukaz(self._strana(tr("Prihlásenie sa nedokončilo"), tr("Nič sa nestalo, môžeš to skúsiť znova alebo sa k tomu vrátiť neskôr."), trieda(napis(text, "y-mono", "y-zaznam", "y-zaznam-text", zalom=True, margin_top=22, selectable=True, focusable=False)) if text else None, tlacidla=(b, tlacidlo(tr("Neskôr"), self._dalej, "y-tlacidlo", "velke")), hlavne=b))
    def _prihlaseny(self):
        self._ukonci()                             # účet mohol pribudnúť aj inde, kým tu prihlasovanie čakalo
        self.vte = None; self.rezim = "prihlaseny"; okno.plocha("Zvuk", "(s)", ("vitaj",)); self.rastlina.vyrast()
        if self.odlozene: z, self.odlozene = self.odlozene, None; self.praca.volaj("Zadaj", "(ssas)", (*z, []), "(ss)", lambda v, ch: self._chod(self.potom) if v and v[0] in ("ok", "dovera") else okno.sprava(self, tr("Zadanie sa nepodarilo odovzdať"), ch or (v and v[1]) or tr("Skús ho zadať cez Super a medzerník.")))
        if self.krok == 1: self._chod(1)
        else: self._kroky()
    # ------------------------------------------------------------ 3. Vzhľad
    def _obraz(self, subor, sirka, vyska):
        p = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True, width_request=sirka, height_request=vyska, overflow=Gtk.Overflow.HIDDEN)
        try: p.set_paintable(Gdk.Texture.new_for_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(subor), sirka * 2, vyska * 2 + 60, True)))
        except GLib.Error: pass
        return Adw.Clamp(child=trieda(p, "y-nahlad"), maximum_size=sirka, tightening_threshold=sirka)
    def _vyber(self, polozky, teraz, akcia):
        """rad obrázkov, z ktorých platí jeden: (hodnota, názov, obrázok)"""
        r, prvy = rad(18, halign=START), None
        for h, nazov, obraz in polozky: b = trieda(Gtk.ToggleButton(child=stlpec(8, obraz, napis(nazov, xalign=.5)), active=h == teraz, group=prvy), "flat", "y-obrazok"); prvy = prvy or b; b.update_property([Gtk.AccessibleProperty.LABEL], [nazov]); b.connect("toggled", lambda b, h=h: b.get_active() and akcia(h)); r.append(b)
        return r
    def _vzhlad(self):
        noc = okno.noc(); tapeta = next((t for t in ("krajina", "vzor") if t in self.pozadie.get_string("picture-uri")), "kopec"); b = self._hlavne(tr("Ďalej"), self._dalej)
        def rezim(h): self.rozhranie.set_string("color-scheme", "prefer-dark" if h else "default")
        def pozadie(t): self.pozadie.set_string("picture-uri", f"file://{TAPETY}/{t}-den.png"); self.pozadie.set_string("picture-uri-dark", f"file://{TAPETY}/{t}-noc.png"); GLib.timeout_add(150, lambda: self._chod(2) and False)
        return self._strana(tr("Deň alebo noc"), tr("Prepnúť sa dá kedykoľvek, slnkom alebo mesiacom v hornej lište."), stlpec(18, self._vyber([(False, tr("Deň"), self._obraz(TAPETY / f"{tapeta}-den.png", 200, 112)), (True, tr("Noc"), self._obraz(TAPETY / f"{tapeta}-noc.png", 200, 112))], noc, rezim),
            self._vyber([(t, n, self._obraz(TAPETY / f"{t}-{'noc' if noc else 'den'}.png", 100, 58)) for t, n in (("kopec", tr("Kopec")), ("krajina", tr("Krajina")), ("vzor", tr("Vzor")))], tapeta, pozadie), margin_top=22), tlacidla=(b,), hlavne=b)
    # ------------------------------------------------------------ 4. Prvý projekt
    def _projekt(self):
        nazov = Gtk.Entry(placeholder_text=tr("napríklad Web obchod"), max_length=60, activates_default=True); uloha = Gtk.Entry(placeholder_text=tr("napríklad: Založ jednoduchú stránku s ponukou"), activates_default=True); chyba = napis("", "y-popis", "zle", zalom=True, visible=False); b = self._hlavne(tr("Založiť projekt"), lambda: zaloz()); b.set_sensitive(False)
        nazov.connect("changed", lambda e: b.set_sensitive(bool(e.get_text().strip())))
        for e in (nazov, uloha): trieda(e, "y-pole")
        def zle(t): chyba.set_text(t); chyba.set_visible(True); b.set_sensitive(True)
        def zadane(v, ch):
            if v and v[0] in ("ok", "dovera"): self._chod(4)
            elif v and v[0] == "ucet": self.rezim, self.odlozene, self.potom = "uvod", (uloha.get_text().strip(), nazov.get_text().strip()), 4; self._chod(1)
            else: zle(ch or (v and v[1]) or tr("Zadanie sa nepodarilo odovzdať."))
        def zalozene(v, ch):
            if ch or v[0]: return zle(ch or v[0])
            t = uloha.get_text().strip(); n = nazov.get_text().strip()
            if t: self.praca.volaj("Zadaj", "(ssas)", (t, n, []), "(ss)", zadane)
            else: self._chod(4)
        def zaloz(): b.set_sensitive(False); chyba.set_visible(False); self.praca.volaj("NovyProjekt", "(s)", (nazov.get_text().strip(),), "(s)", zalozene)
        def pole(n, e): l = napis(n, "y-tucne"); l.set_mnemonic_widget(e); return stlpec(7, l, e)
        GLib.timeout_add(260, lambda: (nazov.get_mapped() and nazov.grab_focus()) and False)
        w = self._strana(tr("Prvý projekt"), tr("Projekt je priečinok s vlastnou plochou. Claude v ňom vidí súbory a pamätá si, na čom ste robili."), stlpec(18, pole(tr("Ako sa bude volať"), nazov), pole(tr("Čo v ňom má Claude urobiť ako prvé (nepovinné)"), uloha), chyba, margin_top=26), tlacidla=(b, tlacidlo(tr("Neskôr"), lambda: self._chod(4), "y-tlacidlo", "velke"))); self.set_default_widget(b); return w
    # ------------------------------------------------------------ koniec
    def _koniec(self):
        k = lambda *t: rad(5, *(napis(x, "y-klaves") for x in t), valign=CENTER); b = self._hlavne(tr("Začať"), self.close)
        return self._strana(tr("Môžeš začať"), tr("Tri skratky stačia na všetko. Super je kláves s logom Windows, na Macu Command."), stlpec(16, self._bod("yuto-zadanie-symbolic", tr("Povedz, čo treba"), tr("Veta stačí, práca začne na pozadí"), k("Super", tr("medzerník"))), self._bod("media-playback-pause-symbolic", tr("Zastav všetko"), tr("Claude zamrzne tam, kde práve je"), k("Super", "Esc")), self._bod("yuto-symbolic", tr("Pozri, kto je na ťahu"), tr("Čo beží, čo čaká na teba a čo je hotové"), k("Super", "T")), margin_top=28), tlacidla=(b,), hlavne=b)

def nazivo():
    """systém spustený z inštalačného média"""
    try: return "rd.live.image" in Path("/proc/cmdline").read_text()
    except OSError: return False
def main():
    if "--prvykrat" in sys.argv and (ZNAK.exists() or nazivo()): return 0
    GLib.set_prgname("os.yuto.Vitaj"); GLib.set_application_name(tr("Vitaj")); return okno.Aplikacia("os.yuto.Vitaj", Okno).run(sys.argv)
