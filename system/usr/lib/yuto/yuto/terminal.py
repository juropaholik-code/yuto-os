"""Terminál YUTO OS: karty, v každej shell alebo Claude Code. Štítok v hlavičke hovorí, kto je v karte na ťahu."""
import json
import os
import signal
import sys
import uuid
from pathlib import Path
import gi
gi.require_version("Adw", "1"); gi.require_version("Vte", "3.91")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Vte
from . import VERZIA, okno, rozkaz, texty
from .okno import CENTER, FARBY, hlavicka, ikona, ikonove, napis, rad, stlpec, tlacidlo, trieda
from .jazyk import preklad
from .projekty import Projekty

tr = preklad("terminal")

OBAL = os.environ.get("YUTO_CLAUDE_OBAL", "/usr/libexec/yuto/bin/claude")
ODKAZ = r"""(?:https?://|mailto:)[^\s"'<>`\x00-\x1f]*[^\s"'<>`\x00-\x1f.,;:!?)\]}]"""
_BEZ = ("YUTO_KARTA", "INVOCATION_ID", "JOURNAL_STREAM", "SYSTEMD_EXEC_PID", "MANAGERPID", "MANAGERPIDFDID", "GIO_LAUNCHED_DESKTOP_FILE", "GIO_LAUNCHED_DESKTOP_FILE_PID", "DESKTOP_STARTUP_ID", "XDG_ACTIVATION_TOKEN", "COLUMNS", "LINES", "WINDOWID", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT")
_IKONY = {"claude": "yuto-on-symbolic", "ty": "yuto-ty-symbolic", "hotovo": "check-symbolic", "zlyhalo": "dialog-warning-symbolic", "stoji": "media-playback-pause-symbolic"}
PCRE_MULTILINE, PCRE_CASELESS = 0x400, 0x8

def zafarbi(vte):
    t = FARBY["terminal"]["noc" if okno.noc() else "den"]
    def c(x): r = Gdk.RGBA(); r.parse(x); return r
    vte.set_colors(c(t["fg"]), c(t["bg"]), [c(x) for x in t["paleta"]]); vte.set_color_cursor(c(t["kurzor"])); vte.set_color_cursor_foreground(c(t["bg"])); vte.set_color_highlight(c(t["vyber"])); vte.set_color_highlight_foreground(c(t["fg"]))

def ukonci(v, pid):
    """program v popredí aj shell dostanú SIGHUP, ako keď zmizne ozajstné okno. Samo zahodenie widgetu nestačí: kým ho niekto drží, terminál žije a v ňom beží všetko ďalej."""
    if pid <= 1: return
    try: popredie = os.tcgetpgrp(v.get_pty().get_fd())
    except (OSError, AttributeError): popredie = 0
    for posli, komu in ((os.killpg, popredie), (os.kill, pid)):
        try: komu > 1 and posli(komu, signal.SIGHUP)
        except OSError: pass

class Karta(Gtk.Box):
    __gtype_name__ = "YutoKarta"
    def __init__(self, win, r):
        super().__init__(orientation=Gtk.Orientation.VERTICAL); self.win, self.cwd, self.argv, self.drz = win, r.cwd, list(r.argv), r.drz
        self.id, self.bg, self.pid, self.skoncil, self.titul, self.stitok, self.odkaz, self.strana = uuid.uuid4().hex, rozkaz.pripojena(r.argv), 0, False, r.titulok, None, "", None
        v = self.vte = Vte.Terminal(hexpand=True, vexpand=True, scrollback_lines=50000, allow_hyperlink=True, pointer_autohide=True, enable_fallback_scrolling=True, scroll_unit_is_pixels=True, scroll_on_keystroke=True, scroll_on_output=False, bold_is_bright=False)
        v.set_cell_height_scale(1.22); v.set_word_char_exceptions("-#%&+,./=?@\\_~:"); v.search_set_wrap_around(True); v.set_font_scale(win.mierka)
        t = v.match_add_regex(Vte.Regex.new_for_match(ODKAZ, -1, PCRE_MULTILINE), 0); v.match_set_cursor_name(t, "pointer")
        v.connect("child-exited", self._koniec); v.connect("termprop-changed", self._vlastnost); v.connect("bell", lambda *_: win.zvonec(self)); v.connect("setup-context-menu", self._ponuka)
        k = Gtk.GestureClick(button=1, propagation_phase=Gtk.PropagationPhase.CAPTURE); k.connect("pressed", self._klik); v.add_controller(k)
        self.kde = None; k = Gtk.GestureClick(button=3, propagation_phase=Gtk.PropagationPhase.CAPTURE); k.connect("pressed", lambda _g, _n, x, y: setattr(self, "kde", (x, y))); v.add_controller(k)
        d = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY); d.connect("drop", self._pustene); v.add_controller(d)
        k = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE); k.connect("key-pressed", self._klaves); v.add_controller(k)
        self.append(Gtk.ScrolledWindow(child=v, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)); self.spodok = None; self.farby(); self.pismo(); self.spusti()
    # ------------------------------------------------------------ vzhľad
    def farby(self): zafarbi(self.vte)
    def pismo(self):
        from gi.repository import Pango
        self.vte.set_font(Pango.FontDescription.from_string(self.win.app.rozhranie.get_string("monospace-font-name")))
    # ------------------------------------------------------------ beh
    def spusti(self):
        self.skoncil = False
        if self.spodok: self.remove(self.spodok); self.spodok = None
        if not os.path.isdir(self.cwd): self.cwd = str(Path.home())
        argv = list(self.argv) or [Vte.get_user_shell() or "/bin/bash"]
        if argv[0] == "claude": argv[0] = OBAL
        p = {k: v for k, v in os.environ.items() if k not in _BEZ} | {"YUTO_KARTA": self.id, "COLORTERM": "truecolor", "TERM_PROGRAM": "yuto-terminal", "TERM_PROGRAM_VERSION": VERZIA, "PWD": self.cwd}
        def po(_v, pid, chyba, *_):
            if chyba: self.skoncil = True; self._pata(texty.bezpecny(chyba.message, 200), False)
            elif self.skoncil: ukonci(self.vte, pid)      # kartu zavreli skôr, než sa program stihol spustiť
            else: self.pid = pid
        self.vte.spawn_async(Vte.PtyFlags.DEFAULT, self.cwd, argv, [f"{k}={v}" for k, v in p.items()], GLib.SpawnFlags.SEARCH_PATH_FROM_ENVP, None, None, -1, None, po)
    def zahod(self): pid, self.pid, self.skoncil = self.pid, 0, True; ukonci(self.vte, pid)
    def _koniec(self, _v, stav):
        if self.skoncil: return                    # karta sa už zatvára
        self.skoncil = True; self.pid = 0
        try: kod = os.waitstatus_to_exitcode(stav)
        except ValueError: kod = 1
        if self.drz or (self.argv and kod not in (0, 130, -1, -15)): self._pata(tr("Skončilo sa to v poriadku.") if kod == 0 else tr("Skončilo sa to s kódom {}.", kod), True)
        elif self.argv and not self.bg: GLib.timeout_add(1200, lambda: self.win.zatvor(self) and False)
        else: self.win.zatvor(self)
    def _pata(self, text, znova):
        self.spodok = rad(8, napis(text, hexpand=True), tlacidlo(tr("Spustiť znova"), self.spusti, "y-tlacidlo", "maly") if znova else None, tlacidlo(tr("Zavrieť"), lambda: self.win.zatvor(self), "y-tlacidlo", "maly"), triedy="y-koniec"); self.append(self.spodok)
    def bezi(self):
        """meno programu, o ktorý by človek zavretím prišiel; prázdne, keď sa zavrieť smie"""
        if self.skoncil or not self.pid or self.bg: return ""
        g, meno = self.vpredu()
        try:
            if not g or (not self.argv and g == os.getpgid(self.pid)): return ""
        except OSError: return ""
        return "Claude" if self.stitok and self.stitok[0] in ("claude", "ty", "stoji") else meno
    def vpredu(self):
        """(skupina, meno) programu, ktorý v karte práve číta klávesnicu"""
        try: g = os.tcgetpgrp(self.vte.get_pty().get_fd()); return g, Path(f"/proc/{g}/comm").read_text().strip()
        except (OSError, AttributeError): return 0, ""
    # ------------------------------------------------------------ klávesnica a schránka
    def _klaves(self, _k, klaves, _kod, stav):
        meno, M = Gdk.keyval_name(klaves), Gdk.ModifierType
        if meno not in ("Return", "KP_Enter"): return False          # každé písmeno by inak čítalo /proc
        b = rozkaz.novy_riadok(meno, {n for n, m in (("shift", M.SHIFT_MASK), ("ctrl", M.CONTROL_MASK), ("alt", M.ALT_MASK), ("super", M.SUPER_MASK)) if stav & m}, self.vpredu()[1])
        if b: self.vte.feed_child(b)
        return bool(b)
    def vloz(self):
        if rozkaz.len_obrazok(self.get_clipboard().get_formats().get_mime_types(), self.vpredu()[1]): self.vte.feed_child(b"\x16")
        else: self.vte.paste_clipboard()
    def _vlastnost(self, v, meno):
        if meno == "vte.cwd":
            u = v.get_current_directory_uri()
            if u: self.cwd = rozkaz.priecinok(u, self.cwd)
        elif meno == "xterm.title": t = v.get_termprop_string("xterm.title"); self.titul = texty.bezpecny((t[0] if isinstance(t, (tuple, list)) else t) or "", 120)
        else: return
        self.win.obnov(self)
    # ------------------------------------------------------------ myš
    def _na(self, x, y): return self.vte.check_hyperlink_at(x, y) or (self.vte.check_match_at(x, y) or ("",))[0] or ""
    def _klik(self, g, _n, x, y):
        if g.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            u = self._na(x, y)
            if rozkaz.smie(u): g.set_state(Gtk.EventSequenceState.CLAIMED); self.win.otvor_odkaz(u)
    def _ponuka(self, _v, ctx):
        if ctx is None: return          # ponuka sa zatvára
        # volanie metód ctx z Pythonu zhodí VTE, miesto kliknutia preto drží vlastné gesto
        u = self._na(*self.kde) if self.kde else ""; self.kde = None; self.odkaz = u if rozkaz.smie(u) else ""
        m = Gio.Menu()
        if self.odkaz: s = Gio.Menu(); s.append(tr("Otvoriť odkaz"), "win.odkaz"); s.append(tr("Kopírovať odkaz"), "win.kopiruj-odkaz"); m.append_section(None, s)
        s = Gio.Menu(); s.append(tr("Kopírovať"), "win.kopiruj"); s.append(tr("Vložiť"), "win.vloz"); s.append(tr("Vybrať všetko"), "win.vsetko"); m.append_section(None, s)
        s = Gio.Menu(); s.append(tr("Nová karta tu"), "win.nova"); s.append(tr("Spustiť Claude tu"), "win.claude"); s.append(tr("Otvoriť priečinok"), "win.priecinok"); m.append_section(None, s)
        self.win.akcia["kopiruj"].set_enabled(self.vte.get_has_selection()); self.vte.set_context_menu_model(m)
    def _pustene(self, _d, zoznam, _x, _y):
        c = [f.get_path() for f in zoznam.get_files() if f.get_path()]
        if c: self.vte.paste_text(rozkaz.uvodzovky(c)); self.vte.grab_focus()
        return bool(c)

class Okno(Adw.ApplicationWindow):
    __gtype_name__ = "YutoOknoTerminalu"
    def __init__(self, app):
        super().__init__(application=app, title=tr("Terminál"), default_width=880, default_height=610, width_request=380, height_request=240, icon_name="os.yuto.Terminal"); trieda(self, "y-terminal"); self.app, self.mierka, self.smie_zavriet = app, app.mierka, False
        h, self.nazov, self.popis = hlavicka("os.yuto.Terminal", tr("Terminál"))
        self.listky = okno.Listky(17); self.symbol = ikona("check-symbolic", 14); self.text = napis(""); self.stitok = tlacidlo(rad(6, self.listky, self.symbol, self.text), lambda: okno.plocha("UkazTah"), "y-stitok", tip=tr("Ukázať, čo Claude robí"), valign=CENTER, visible=False)
        m = Gio.Menu(); s = Gio.Menu(); s.append(tr("Nová karta"), "win.nova"); s.append(tr("Nové okno"), "app.okno"); s.append(tr("Spustiť Claude v novej karte"), "win.claude"); m.append_section(None, s)
        s = Gio.Menu(); s.append(tr("Hľadať"), "win.hladaj"); s.append(tr("Väčšie písmo"), "win.vacsie"); s.append(tr("Menšie písmo"), "win.mensie"); s.append(tr("Pôvodná veľkosť"), "win.normalne"); m.append_section(None, s)
        s = Gio.Menu(); s.append(tr("Klávesové skratky"), "win.skratky"); m.append_section(None, s)
        menu = trieda(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=m, valign=CENTER, tooltip_text=tr("Ponuka")), "flat", "y-ikonove-menu"); menu.connect("notify::active", lambda b, _p: b.get_active() or GLib.idle_add(self.spat)); h.pack_end(menu); h.pack_end(ikonove("list-add-symbolic", tr("Nová karta (Ctrl Shift T)"), lambda: self.nova())); h.pack_end(self.stitok)
        self.karty = Adw.TabView(shortcuts=Adw.TabViewShortcuts.CONTROL_TAB | Adw.TabViewShortcuts.CONTROL_SHIFT_TAB | Adw.TabViewShortcuts.CONTROL_PAGE_UP | Adw.TabViewShortcuts.CONTROL_PAGE_DOWN | Adw.TabViewShortcuts.ALT_DIGITS | Adw.TabViewShortcuts.ALT_ZERO)
        self.karty.connect("close-page", self._zatvaranie); self.karty.connect("notify::selected-page", lambda *_: self._vybrana()); self.karty.connect("create-window", lambda *_: self._nove_pre_kartu()); self.karty.connect("page-attached", self._pripojena); self.karty.connect("page-detached", self._odpojena)
        self.hladanie = Gtk.SearchEntry(hexpand=True, placeholder_text=tr("Hľadať v termináli")); self.pas = Gtk.Revealer(child=rad(6, self.hladanie, ikonove("go-up-symbolic", tr("Predošlý výskyt"), lambda: self._najdi(-1)), ikonove("go-down-symbolic", tr("Ďalší výskyt"), lambda: self._najdi(1)), ikonove("window-close-symbolic", tr("Zavrieť hľadanie"), lambda: self.hladaj(False)), triedy="y-hladanie"))
        self.hladanie.connect("search-changed", lambda *_: self._vyraz()); self.hladanie.connect("activate", lambda *_: self._najdi(-1)); self.hladanie.connect("stop-search", lambda *_: self.hladaj(False)); self.hladanie.connect("next-match", lambda *_: self._najdi(1)); self.hladanie.connect("previous-match", lambda *_: self._najdi(-1))
        tv = Adw.ToolbarView(content=self.karty); tv.add_top_bar(h); tv.add_top_bar(Adw.TabBar(view=self.karty, autohide=True, expand_tabs=False)); tv.add_top_bar(self.pas); self.set_content(tv); self.connect("close-request", self._zavri_okno)
        self.akcia = {}
        for n, f in {"nova": lambda: self.nova(), "claude": lambda: self.nova(["claude"]), "zavri": lambda: self.karta() and self.karty.close_page(self.karta().strana), "kopiruj": self.kopiruj, "vloz": lambda: self.karta().vloz(), "vsetko": lambda: self.karta().vte.select_all(), "hladaj": lambda: self.hladaj(True),
                     "vacsie": lambda: self.zvacsi(1.1), "mensie": lambda: self.zvacsi(1 / 1.1), "normalne": lambda: self.zvacsi(0), "cela": lambda: self.unfullscreen() if self.is_fullscreen() else self.fullscreen(), "odkaz": lambda: self.otvor_odkaz(self.karta().odkaz), "kopiruj-odkaz": lambda: self.get_clipboard().set(self.karta().odkaz),
                     "priecinok": lambda: Gtk.FileLauncher.new(Gio.File.new_for_path(self.karta().cwd)).launch(self, None, None), "skratky": self.skratky}.items():
            a = self.akcia[n] = Gio.SimpleAction.new(n, None); a.connect("activate", lambda _a, _p, f=f: self.karta() and f() and None); self.add_action(a)
    # ------------------------------------------------------------ karty
    def karta(self): s = self.karty.get_selected_page(); return s.get_child() if s else None
    def vsetky(self): return [self.karty.get_nth_page(i).get_child() for i in range(self.karty.get_n_pages())]
    def nova(self, argv=(), cwd="", titulok="", drz=False):
        k = self.karta(); x = Karta(self, rozkaz.Rozkaz(cwd=cwd or (k.cwd if k else str(Path.home())), argv=list(argv), titulok=titulok, drz=drz)); s = self.karty.add_page(x, self.karty.get_selected_page()); x.strana = s; self.obnov(x); self.karty.set_selected_page(s); x.vte.grab_focus(); return x
    def spat(self):
        """po zavretí ponuky sa píše ďalej tam, kde predtým"""
        k = self.karta()
        if k and not self.get_visible_dialog(): (self.hladanie if self.pas.get_reveal_child() else k.vte).grab_focus()
        return False
    def _pripojena(self, _v, s, _i): k = s.get_child(); k.win, k.strana = self, s
    def _odpojena(self, *_):
        if not self.karty.get_n_pages(): self.smie_zavriet = True; self.close()
    def _nove_pre_kartu(self): w = Okno(self.app); w.present(); return w.karty
    def _vybrana(self):
        k = self.karta()
        if k: s = k.strana or self.karty.get_selected_page(); s.set_needs_attention(False); k.strana = s; self.obnov(k); self._vyraz(); k.vte.grab_focus()
    def obnov(self, k):
        if not k.strana: return
        n = self.app.projekty.nazov(k.cwd); c = rozkaz.skratena(k.cwd, str(Path.home())); t = k.titul if k.titul and "@" not in k.titul else n
        k.strana.set_title(t); k.strana.set_tooltip(GLib.markup_escape_text(c)); d = k.stitok[0] if k.stitok else ""; k.strana.set_icon(Gio.ThemedIcon.new(_IKONY[d]) if d else None)
        if k is not self.karta(): return
        self.nazov.set_label(n); self.popis.set_label(c if c != "~" else ""); self.popis.set_tooltip_text(k.cwd); self.set_title(f"{n}: {t}" if t != n else n)
        self.stitok.set_visible(bool(d))
        for x in _IKONY: (self.stitok.add_css_class if x == d else self.stitok.remove_css_class)(x)
        if d: self.text.set_label(k.stitok[1]); l = d in ("claude", "ty", "stoji"); self.listky.set_visible(l); self.symbol.set_visible(not l); self.symbol.set_from_icon_name(_IKONY[d]); l and self.listky.nastav(d)
    def stav(self, s):
        for k in self.vsetky():
            n = rozkaz.stitok(s, k.id, k.bg)
            if n != k.stitok:
                k.stitok = n
                if n and n[0] == "ty" and k is not self.karta(): k.strana.set_needs_attention(True)
                self.obnov(k)
    def zvonec(self, k):
        if k is not self.karta(): k.strana.set_needs_attention(True)
    # ------------------------------------------------------------ zatváranie
    def zatvor(self, k):
        if k.strana and k.get_parent(): k.skoncil = True; self.karty.close_page(k.strana)
    def _opytaj(self, co, viac, ano, nie=lambda: None):
        d = Adw.AlertDialog(heading=tr("Zavrieť aj s Claudom?") if co == "Claude" else tr("Zavrieť to?") if viac else tr("Zavrieť kartu?"), body=tr("Práca, ktorú má rozrobenú, sa preruší. Rozhovor ostane uložený a dá sa v ňom pokračovať príkazom claude --resume.") if co == "Claude" else tr("V termináli ešte beží {}. Zavretím sa ukončí.", co))
        d.add_response("nie", tr("Nechať otvorené")); d.add_response("ano", tr("Zavrieť")); d.set_response_appearance("ano", Adw.ResponseAppearance.DESTRUCTIVE); d.set_default_response("nie"); d.set_close_response("nie"); d.connect("response", lambda _d, r: ano() if r == "ano" else nie()); d.present(self)
    def _zatvaranie(self, v, s):
        k = s.get_child(); c = k.bezi()
        def ano(): k.zahod(); v.close_page_finish(s, True)
        if c: self._opytaj(c, False, ano, lambda: v.close_page_finish(s, False))
        else: ano()
        return Gdk.EVENT_STOP
    def _zavri_okno(self, *_):
        b = [] if self.smie_zavriet else [x for x in (k.bezi() for k in self.vsetky()) if x]
        if not b:
            for k in self.vsetky(): k.zahod()
            return False
        def ano(): self.smie_zavriet = True; self.close()
        self._opytaj("Claude" if "Claude" in b else ", ".join(dict.fromkeys(b)), len(b) > 1, ano); return True
    # ------------------------------------------------------------ hľadanie, písmo, odkazy
    def hladaj(self, ano):
        self.pas.set_reveal_child(ano); k = self.karta()
        if ano:
            if k.vte.get_has_selection():
                t = k.vte.get_text_selected(Vte.Format.TEXT) or ""
                if t and "\n" not in t.strip(): self.hladanie.set_text(t.strip())
            self.hladanie.grab_focus(); self._vyraz()
        else: k.vte.search_set_regex(None, 0); k.vte.unselect_all(); k.vte.grab_focus()
    def _vyraz(self):
        t = self.hladanie.get_text(); k = self.karta()
        if not k or not self.pas.get_reveal_child(): return
        k.vte.search_set_regex(Vte.Regex.new_for_search(GLib.Regex.escape_string(t, -1), -1, PCRE_MULTILINE | PCRE_CASELESS) if t else None, 0)
        if t: self._najdi(-1)
    def _najdi(self, smer): v = self.karta().vte; ok = v.search_find_previous() if smer < 0 else v.search_find_next(); (self.hladanie.remove_css_class if ok or not self.hladanie.get_text() else self.hladanie.add_css_class)("error")
    def zvacsi(self, o):
        self.mierka = self.app.mierka = max(.5, min(3, self.mierka * o)) if o else 1
        for k in self.vsetky(): k.vte.set_font_scale(self.mierka)
    def kopiruj(self):
        if self.karta().vte.get_has_selection(): self.karta().vte.copy_clipboard_format(Vte.Format.TEXT)
    def otvor_odkaz(self, u):
        if rozkaz.smie(u): Gtk.UriLauncher.new(u).launch(self, None, None)
    def skratky(self):
        d = Adw.ShortcutsDialog()
        for nadpis, r in ((tr("V Claude Code"), ((tr("Nový riadok bez odoslania"), "<Shift>Return"), (tr("Vložiť text alebo snímku"), "<Ctrl>v"))), (tr("Karty"), ((tr("Nová karta"), "<Ctrl><Shift>t"), (tr("Spustiť Claude v novej karte"), "<Ctrl><Shift>Return"), (tr("Nové okno"), "<Ctrl><Shift>n"), (tr("Zavrieť kartu"), "<Ctrl><Shift>w"), (tr("Ďalšia karta"), "<Ctrl>Tab"), (tr("Karta podľa čísla"), "<Alt>1"))), (tr("Text"), ((tr("Kopírovať"), "<Ctrl><Shift>c"), (tr("Vložiť"), "<Ctrl><Shift>v"), (tr("Hľadať"), "<Ctrl><Shift>f"), (tr("Väčšie písmo"), "<Ctrl>plus"), (tr("Menšie písmo"), "<Ctrl>minus"), (tr("Pôvodná veľkosť"), "<Ctrl>0"), (tr("Na celú obrazovku"), "F11")))):
            s = Adw.ShortcutsSection(title=nadpis)
            for t, a in r: s.add(Adw.ShortcutsItem(title=t, accelerator=a))
            d.add(s)
        d.present(self)

class Terminal(Adw.Application):
    def __init__(self): super().__init__(application_id="os.yuto.Terminal", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE); self.mierka = 1; self.projekty = Projekty()
    def do_startup(self):
        Adw.Application.do_startup(self); okno.vzhlad(); self.rozhranie = Gio.Settings.new("org.gnome.desktop.interface"); self.praca = okno.Praca(lambda s: [w.stav(s) for w in self.okna()])
        self.rozhranie.connect("changed::monospace-font-name", lambda *_: [k.pismo() for w in self.okna() for k in w.vsetky()]); Adw.StyleManager.get_default().connect("notify::dark", lambda *_: [k.farby() for w in self.okna() for k in w.vsetky()])
        a = Gio.SimpleAction.new("okno", None); a.connect("activate", lambda *_: self.otvor(rozkaz.Rozkaz(cwd=k.cwd if (w := self.get_active_window()) and (k := w.karta()) else str(Path.home())))); self.add_action(a)
        a = Gio.SimpleAction.new("ukaz-kartu", GLib.VariantType("s")); a.connect("activate", lambda _a, p: self.ukaz(lambda k: k.id == p.unpack())); self.add_action(a)
        for n, k in {"win.nova": ["<Ctrl><Shift>t"], "app.okno": ["<Ctrl><Shift>n"], "win.claude": ["<Ctrl><Shift>Return"], "win.zavri": ["<Ctrl><Shift>w"], "win.kopiruj": ["<Ctrl><Shift>c"], "win.vloz": ["<Ctrl><Shift>v"], "win.hladaj": ["<Ctrl><Shift>f"], "win.vacsie": ["<Ctrl>plus", "<Ctrl>equal", "<Ctrl>KP_Add"], "win.mensie": ["<Ctrl>minus", "<Ctrl>KP_Subtract"], "win.normalne": ["<Ctrl>0", "<Ctrl>KP_0"], "win.cela": ["F11"]}.items(): self.set_accels_for_action(n, k)
    def okna(self): return [w for w in self.get_windows() if isinstance(w, Okno)]
    def ukaz(self, ktora):
        for w in self.okna():
            for k in w.vsetky():
                if ktora(k) and not k.skoncil: w.karty.set_selected_page(k.strana); w.present(); return True
        return False
    def otvor(self, r):
        bg = rozkaz.pripojena(r.argv)
        if bg and self.ukaz(lambda k: k.bg == bg): return
        w = self.get_active_window() if r.karta and isinstance(self.get_active_window(), Okno) else Okno(self); w.nova(r.argv, r.cwd, r.titulok, r.drz); w.stav(self.praca.stav); w.present()
    def zaciatok(self, c="", odkial=""): return rozkaz.zaciatok(c, odkial, str(Path.home()), okno.projekt_plochy)
    def do_activate(self): self.otvor(rozkaz.Rozkaz(cwd=self.zaciatok()))
    def do_command_line(self, cl):
        a = cl.get_arguments()[1:]
        try: r = rozkaz.precitaj(json.loads(a[0]) if a else [])
        except ValueError as e: cl.printerr_literal(f"{e}\n"); return 2
        r.cwd = self.zaciatok(r.cwd, cl.get_cwd()); self.otvor(r); return 0

def main():
    a = sys.argv[1:]; GLib.set_prgname("os.yuto.Terminal"); GLib.set_application_name(tr("Terminál"))
    # argumenty idú ako jeden text, aby GLib nevyhodil „--“ pred zadaním pre Claude
    return Terminal().run([sys.argv[0], a[0] if a == ["--gapplication-service"] else json.dumps(a)])
