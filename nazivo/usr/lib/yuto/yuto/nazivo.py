"""Prvé okno na živom médiu: nainštalovať, alebo si systém najprv vyskúšať. Prepína aj jazyk a po výmene Fedory, ktorú niečo prerušilo, ju vie vrátiť."""
import contextlib
import json
import sys
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk
from . import okno
from .okno import CENTER, END, START, ikona, ikonove, napis, rad, stlpec, tlacidlo, trieda
from .jazyk import JAZYK, preklad
from .vitaj import Rastlina

tr = preklad("nazivo")

PRIPRAVENY = Path("/run/anaconda/backend_ready")
def bod(symbol, nadpis, popis): return rad(14, trieda(Adw.Bin(child=ikona(symbol, 18), valign=CENTER), "y-dlazdica"), stlpec(1, napis(nadpis, "y-tucne"), napis(popis, "y-text", zalom=True), hexpand=True, valign=CENTER))
# ponuka druhého jazyka hovorí tým druhým jazykom, inak by jej nerozumel ten, komu je určená
DRUHY = {"sk": ("en", "English", "YUTO OS in English", "The desktop starts again in English. It takes a few seconds and closes the windows you have open.", "Switch to English", "Not now", "The language didn’t change"),
         "en": ("sk", "Slovenčina", "YUTO OS po slovensky", "Plocha sa spustí znova po slovensky. Trvá to pár sekúnd a otvorené okná sa zavrú.", "Prepnúť do slovenčiny", "Teraz nie", "Jazyk sa nezmenil")}[JAZYK]
def spravca(potom, *argv):
    """disky aj jazyk systému mení správca; na živom médiu niet hesla, ktorým by sa to potvrdilo. potom(podarilo sa, text)"""
    try: p = Gio.Subprocess.new(["pkexec", *argv], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE)
    except GLib.Error as e: return potom(False, e.message)
    def hotovo(p, r): _ok, von, chyba = p.communicate_utf8_finish(r); potom(p.get_successful(), von if p.get_successful() else chyba.strip())
    p.communicate_utf8_async(None, None, hotovo)
def fedora(co, potom): spravca(potom, "/usr/libexec/yuto/fedora", co)

class Okno(Adw.ApplicationWindow):
    __gtype_name__ = "YutoNazivoOkno"
    def __init__(self, app):
        super().__init__(application=app, title=tr("Inštalácia"), default_width=860, default_height=520, resizable=False, icon_name="os.yuto.Instalacia"); trieda(self, "y-vitaj")
        r = Rastlina(); r.vyrast(hned=True); vlavo = trieda(r, "y-panel"); vlavo.set_size_request(330, -1); vlavo.set_hexpand(False); self.strana = Adw.Bin(hexpand=True)
        o = Gtk.Overlay(child=rad(0, vlavo, self.strana)); z = ikonove("window-close-symbolic", tr("Zavrieť"), self.close); z.set_halign(END); z.set_valign(START); z.set_margin_top(18); z.set_margin_end(18); o.add_overlay(z)
        self.rec = tlacidlo(DRUHY[1], self._druhy_jazyk, "y-tlacidlo", "maly"); self.rec.set_halign(END); self.rec.set_valign(START); self.rec.set_margin_top(21); self.rec.set_margin_end(64); o.add_overlay(self.rec)
        self.set_content(Gtk.WindowHandle(child=o)); self.instalator = None; self.connect("close-request", self._zavri); self._uvod(); self.ano.set_sensitive(False); fedora("prerusene", self._zistene)
    def prepni(self, argv):
        if self.instalator: self._ukaz(tr("Inštalátor už beží"), tr("Jeho okno je otvorené na tejto ploche."), (), tlacidlo(tr("Rozumiem"), self.close, "y-tlacidlo", "velke", "hlavne"))
    def _zavri(self, _okno):
        """kým beží inštalátor, okno sa len skryje, aby vedelo, ako to dopadlo"""
        if self.instalator: self.set_visible(False)
        return bool(self.instalator)
    def _ukaz(self, nadpis, uvod, body, *tlacidla):
        self.rec.set_visible(False)
        self.strana.set_child(trieda(stlpec(0, napis(nadpis, "y-nadpis", "velky", zalom=True), napis(uvod, "y-uvod", zalom=True, max_width_chars=46, margin_top=14), stlpec(16, *body, margin_top=26), rad(10, *tlacidla, valign=END, vexpand=True)), "y-vitaj-strana"))
    def _uvod(self):
        self.ano = tlacidlo(tr("Nainštalovať"), self._instaluj, "y-tlacidlo", "velke", "hlavne")
        self._ukaz(tr("Toto je YUTO OS"), tr("Beží priamo z USB kľúča. Na počítači sa zatiaľ nič nezmenilo, takže si ho môžeš pokojne vyskúšať."),
                   (bod("drive-harddisk-symbolic", tr("Disk si vyberieš sám"), tr("Bez tvojho potvrdenia sa nič nevymaže")), bod("network-offline-symbolic", tr("Internet netreba"), tr("Všetko potrebné je na tomto kľúči"))), self.ano, tlacidlo(tr("Najprv vyskúšať"), self.close, "y-tlacidlo", "velke"))
        self.rec.set_visible(True)
    def _druhy_jazyk(self):
        """zmení sa celá plocha, nielen toto okno, preto sa človek prihlási znova"""
        kod, _meno, nadpis, popis, ano, nie, zle = DRUHY; b = tlacidlo(ano, lambda: prepni(), "y-tlacidlo", "velke", "hlavne")
        def prepni(): b.set_sensitive(False); spravca(lambda ok, text: None if ok else (b.set_sensitive(True), okno.sprava(self, zle, text)), "/usr/libexec/yuto/rec", kod, "hned")
        self._ukaz(nadpis, popis, (), b, tlacidlo(nie, self._uvod, "y-tlacidlo", "velke"))
    def _instaluj(self):
        self.ano.set_sensitive(False); self.ano.set_label(tr("Otváram inštalátor…")); self.kolo = 0
        try: self.instalator = Gio.Subprocess.new(["liveinst"], Gio.SubprocessFlags.NONE)
        except GLib.Error as e: self.ano.set_sensitive(True); self.ano.set_label(tr("Nainštalovať")); return okno.sprava(self, tr("Inštalátor sa nespustil"), e.message)
        self.instalator.wait_async(None, self._skoncil); GLib.timeout_add(500, self._caka)
    def _caka(self):
        self.kolo += 1
        if self.instalator and (PRIPRAVENY.exists() or self.kolo > 90): self.close()
        return bool(self.instalator) and self.get_visible()
    def _skoncil(self, p, r):
        """inštalátor sa zavrel; keď výmenu Fedory nedokončil, treba hneď ponúknuť cestu späť"""
        with contextlib.suppress(GLib.Error): p.wait_finish(r)
        self.instalator = None; self._uvod(); fedora("prerusene", self._po_instalatore)
    def _po_instalatore(self, ok, text):
        if self._zistene(ok, text): self.present()
        elif not self.get_visible(): self.close()
    # ------------------------------------------------------------ výmena, ktorú niečo prerušilo
    def _zistene(self, ok, text):
        self.ano.set_sensitive(True)
        try: najdene = json.loads(text) if ok else []
        except ValueError: najdene = []
        if najdene: self._prerusena(najdene[0]["vydanie"])
        return bool(najdene)
    def _prerusena(self, vydanie):
        b = tlacidlo(tr("Vrátiť Fedoru"), lambda: vrat(), "y-tlacidlo", "velke", "hlavne")
        def vrat(): b.set_sensitive(False); b.set_label(tr("Vraciam Fedoru…")); fedora("oprav", hotovo)
        def hotovo(ok, text):
            if ok: return self._ukaz(tr("Fedora je späť"), tr("Je presne taká ako pred výmenou. Reštartuj počítač, a keď zhasne, vytiahni USB kľúč."), (), tlacidlo(tr("Reštartovať"), okno.restartuj, "y-tlacidlo", "velke", "hlavne"), tlacidlo(tr("Zavrieť"), self.close, "y-tlacidlo", "velke"))
            b.set_sensitive(True); b.set_label(tr("Vrátiť Fedoru")); okno.sprava(self, tr("Fedoru sa nepodarilo vrátiť"), tr("{}\n\nSpusti počítač z USB kľúča ešte raz a skús to znova.", text).strip())
        self._ukaz(tr("Výmena Fedory sa nedokončila"), tr("Niečo ju prerušilo, preto počítač zatiaľ nemá čo spustiť. Fedora však ostala celá, stačí ju vrátiť na miesto."),
                   (bod("drive-harddisk-symbolic", vydanie, tr("Vráti sa aj so všetkým nastavením, trvá to asi minútu")), bod("folder-symbolic", tr("Tvoje súbory"), tr("Sú tam, kde boli, nič sa im nestalo"))), b, tlacidlo(tr("Teraz nie"), self.close, "y-tlacidlo", "velke"))

def main(): GLib.set_prgname("os.yuto.Instalacia"); GLib.set_application_name(tr("Inštalácia")); return okno.Aplikacia("os.yuto.Instalacia", Okno).run(sys.argv)
