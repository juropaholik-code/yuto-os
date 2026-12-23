"""Štart systému (Plymouth) a logá: semienko, tvoj list, druhý list, spolu."""
import math
import subprocess
import tempfile
import cairo
import gi
gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from pathlib import Path
from farby import DEN, NOC
from tvary import LEAF_L, LEAF_R, LEAF_O

TU = Path(__file__).resolve().parent
POZADIE = "#1B1422"
_pismo = {}
def text(t, vyska, vaha=500, medzera=0.0):
    """text ako kresba: (cesta, šírka); vyska = veľkosť písma"""
    if vaha not in _pismo: _pismo[vaha] = instantiateVariableFont(TTFont(TU / "pismo/PlayfairDisplay[wght].ttf"), {"wght": vaha})
    f = _pismo[vaha]; gs, cm, u = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm; k = vyska / u; x = 0; o = ""
    for z in t:
        n = cm[ord(z)]; pen = SVGPathPen(gs); gs[n].draw(pen)
        o += f'<path transform="translate({x:.2f} 0) scale({k:.5f} {-k:.5f})" d="{pen.getCommands()}"/>'; x += gs[n].width * k + medzera
    return o, x - medzera
ease = lambda t: 0 if t <= 0 else 1 if t >= 1 else 1 - (1 - t) ** 3
def pruzne(t):
    if t <= 0: return 0
    if t >= 1: return 1
    return 1 + 1.7 * (t - 1) ** 3 + .7 * (t - 1) ** 2 if t > 0 else 0
def vyhonok(t, sway=0.0, f=NOC):
    """t 0..1 je rast, sway je jemné kývanie v stupňoch"""
    l, r, o = pruzne((t - .10) / .36), pruzne((t - .40) / .36), ease((t - .74) / .2); s = ease(t / .12)
    list_ = lambda d, k, u, c: f'<path d="{d}" fill="{c}" transform="rotate({u:.2f} 50 96) translate(50 96) scale({max(k, .001):.4f}) translate(-50 -96)"/>' if k > 0 else ""
    x = f'<ellipse cx="50" cy="93.4" rx="{5.6 * s:.2f}" ry="{3.8 * s:.2f}" fill="{f["och"]}" opacity="{1 - ease((t - .3) / .3):.2f}"/>' if t < .6 else ""
    x += list_(LEAF_L, l, 26 * (1 - l) - sway, f["you"]) + list_(LEAF_R, r, -26 * (1 - r) + sway, f["ai"])
    if o > 0: x += f'<path d="{LEAF_O}" fill="{f["both"]}" opacity="{o:.2f}"/>'
    return x
def png(vnutro, vb, w, h, cesta, bg=None):
    im = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); k = cairo.Context(im)
    if bg: r_, g_, b_ = (int(bg[i:i + 2], 16) / 255 for i in (1, 3, 5)); k.set_source_rgb(r_, g_, b_); k.paint()
    r = Rsvg.Rectangle(); r.x = r.y = 0; r.width, r.height = w, h
    Rsvg.Handle.new_from_data(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{vnutro}</svg>'.encode()).render_document(k, r); im.write_to_png(str(cesta))
RAST, KYV = 56, 64
def snimky(kam):
    kam.mkdir(parents=True, exist_ok=True)
    for i in range(RAST): png(vyhonok((i + 1) / RAST), "-8 -8 116 112", 348, 336, kam / f"rast-{i}.png")
    for i in range(KYV): png(vyhonok(1, 1.9 * math.sin(2 * math.pi * i / KYV)), "-8 -8 116 112", 348, 336, kam / f"kyv-{i}.png")
    d, w = text("YUTO OS", 40, 500, 9); png(f'<g fill="{NOC["ink"]}" transform="translate(4 40)">{d}</g>', f"0 0 {w + 8:.0f} 52", round((w + 8) * 2), 104, kam / "nazov.png")
    png(f'<rect x="1" y="1" width="318" height="50" rx="18" fill="{NOC["chrome"]}" stroke="{NOC["you"]}" stroke-width="2"/>', "0 0 320 52", 640, 104, kam / "pole.png")
    png(f'<circle cx="6" cy="6" r="5" fill="{NOC["you"]}"/>', "0 0 12 12", 24, 24, kam / "bodka.png")
    for meno, veta, farba in (("heslo", "Heslo k disku", NOC["ink"]), ("zle", "Toto heslo disk neotvorilo, skús ho znova", NOC["bad"]), ("caps", "Caps Lock je zapnutý", NOC["ink"]),
                              ("heslo-en", "Disk password", NOC["ink"]), ("zle-en", "This password did not unlock the disk, try again", NOC["bad"]), ("caps-en", "Caps Lock is on", NOC["ink"])): d, w = text(veta, 24, 500, .3); png(f'<g fill="{farba}" transform="translate(2 24)">{d}</g>', f"0 0 {w + 4:.0f} 34", round((w + 4) * 2), 68, kam / f"{meno}.png")
    png(f'<rect width="320" height="6" rx="3" fill="{NOC["btn"]}"/>', "0 0 320 6", 640, 12, kam / "pruh.png"); png(f'<rect width="320" height="6" rx="3" fill="{NOC["you"]}"/>', "0 0 320 6", 640, 12, kam / "pruh-plny.png")
    # druhá téma má tie isté obrázky a iné vety; pýta si ju parameter jadra plymouth.splash=yuto-en, lebo nastavený jazyk sa dá prečítať až po odomknutí disku
    for meno, popis, dalej in (("yuto", "Semienko, dva listy, spolu", ""), ("yuto-en", "A seed, two leaves, together", "\n[script-env-vars]\njazyk=-en\n")):
        c = kam.parent / meno / f"{meno}.plymouth"; c.parent.mkdir(exist_ok=True)
        c.write_text(f"[Plymouth Theme]\nName=YUTO OS\nDescription={popis}\nModuleName=script\n\n[script]\nImageDir=/usr/share/plymouth/themes/yuto\nScriptFile=/usr/share/plymouth/themes/yuto/yuto.script\n{dalej}")
    (kam / "yuto.script").write_text(SKRIPT.replace("@RAST@", str(RAST)).replace("@KYV@", str(KYV)))
SKRIPT = """// YUTO OS: semienko, tvoj list, druhý list, spolu
Window.SetBackgroundTopColor(0.106, 0.078, 0.133);
Window.SetBackgroundBottomColor(0.106, 0.078, 0.133);

if (!global.jazyk) global.jazyk = "";
rezim = Plymouth.GetMode();
opacne = 0;
if (rezim == "shutdown" || rezim == "reboot") opacne = 1;
aktualizuje = 0;
if (rezim == "updates" || rezim == "system-upgrade" || rezim == "firmware-upgrade") aktualizuje = 1;

obraz = Sprite(); obraz.SetZ(10);
nazov = Sprite(); nazov.SetZ(10); nazov.SetOpacity(opacne);
pole = Sprite(); pole.SetZ(20); pole.SetOpacity(0);
popis = Sprite(); popis.SetZ(20); popis.SetOpacity(0);
omyl = Sprite(); omyl.SetZ(20); omyl.SetOpacity(0);
caps = Sprite(); caps.SetZ(20); caps.SetOpacity(0);
otazka = Sprite(); otazka.SetZ(21);
sprava = Sprite(); sprava.SetZ(20);
pruh = Sprite(); pruh.SetZ(20);
pruh2 = Sprite(); pruh2.SetZ(21);

// Rozlíšenie sa počas štartu mení, keď sa obrazovky ujme ovládač grafiky. Vtedy sa všetko preráta znova.
global.v = 0; global.pocet = 0; global.znakov = 0; bodka[0] = 0;
global.pyta = 0; global.odoslane = 0; global.zle = 0; global.minula = "";
fun na_stred(co, sirka_obrazu, y) { co.SetX(x0 + sirka / 2 - sirka_obrazu / 2); co.SetY(y); }
fun rozloz() {
  global.sirka = Window.GetWidth(); global.vyska = Window.GetHeight(); global.x0 = Window.GetX(); global.y0 = Window.GetY();
  global.py = y0 + vyska * 0.72;
  // veľkosť podľa obrazovky, na 1080 riadkoch 216 bodov
  nova = Math.Int(vyska * 0.20); if (nova < 120) nova = 120;
  if (nova != v) {
    global.v = nova; global.s = Math.Int(v * 348 / 336);
    for (i = 0; i < @RAST@; i++) global.rast[i] = Image("rast-" + i + ".png").Scale(s, v);
    if (!opacne) for (i = 0; i < @KYV@; i++) global.kyv[i] = Image("kyv-" + i + ".png").Scale(s, v);
    n = Image("nazov.png"); nv = Math.Int(v * 0.20); global.ns = Math.Int(n.GetWidth() * nv / n.GetHeight()); nazov.SetImage(n.Scale(ns, nv));
    po = Image("pole.png"); nv = Math.Int(v * 0.25); if (nv < 40) nv = 40; global.pv = nv; global.ps = Math.Int(po.GetWidth() * pv / po.GetHeight()); pole.SetImage(po.Scale(ps, pv));
    he = Image("heslo" + jazyk + ".png"); global.hv = Math.Int(pv * 0.56); global.hs = Math.Int(he.GetWidth() * hv / he.GetHeight()); popis.SetImage(he.Scale(hs, hv));
    he = Image("zle" + jazyk + ".png"); global.os = Math.Int(he.GetWidth() * hv / he.GetHeight()); omyl.SetImage(he.Scale(os, hv));
    he = Image("caps" + jazyk + ".png"); global.cs = Math.Int(he.GetWidth() * hv / he.GetHeight()); caps.SetImage(he.Scale(cs, hv));
    global.bv = Math.Int(pv * 0.22); global.bod = Image("bodka.png").Scale(bv, bv);
    for (i = 0; i < pocet; i++) if (bodka[i]) bodka[i].SetImage(bod);
  }
  na_stred(obraz, s, y0 + vyska * 0.40 - v / 2);
  na_stred(nazov, ns, y0 + vyska * 0.40 + v / 2 + v * 0.16);
  na_stred(pole, ps, py); na_stred(popis, hs, py - hv * 1.5); na_stred(omyl, os, py - hv * 1.5); na_stred(caps, cs, py + pv + hv * 0.5);
  if (aktualizuje) {
    global.dr = Math.Int(sirka * 0.18); nova = Math.Int(dr * 12 / 640); if (nova < 5) nova = 5; global.dl = nova;
    pruh.SetImage(Image("pruh.png").Scale(dr, dl)); na_stred(pruh, dr, py); na_stred(pruh2, dr, py);
  }
}
rozloz();

krok = 0;
fun obnov() {
  if (Window.GetWidth() > 0 && (Window.GetWidth() != sirka || Window.GetHeight() != vyska)) { rozloz(); bodky(znakov); }
  krok++;
  if (pyta && Plymouth.GetCapslockState()) caps.SetOpacity(1); else caps.SetOpacity(0);
  f = Math.Int(krok / 2);
  if (opacne) {
    i = @RAST@ - 1 - f; if (i < 0) i = 0;
    obraz.SetImage(rast[i]);
    p = 1 - krok / 40; if (p < 0) p = 0; nazov.SetOpacity(p);
  } else if (f < @RAST@) {
    obraz.SetImage(rast[f]);
    p = (f - @RAST@ * 0.72) / (@RAST@ * 0.28); if (p < 0) p = 0; nazov.SetOpacity(p);
  } else {
    nazov.SetOpacity(1);
    k = f - @RAST@; k = k - @KYV@ * Math.Int(k / @KYV@);
    obraz.SetImage(kyv[k]);
  }
}
Plymouth.SetRefreshFunction(obnov);

// heslo k zašifrovanému disku
fun bodky(n) {
  global.znakov = n;
  max = Math.Int(ps / (bv * 1.7)) - 2; if (n > max) n = max;
  for (i = 0; i < n; i++) {
    if (!bodka[i]) { global.bodka[i] = Sprite(bod); bodka[i].SetZ(21); }
    bodka[i].SetX(x0 + sirka / 2 - (n * bv * 1.7) / 2 + i * bv * 1.7 + bv * 0.35); bodka[i].SetY(py + pv / 2 - bv / 2); bodka[i].SetOpacity(1);
  }
  for (i = n; i < global.pocet; i++) if (bodka[i]) bodka[i].SetOpacity(0);
  if (n > global.pocet) global.pocet = n;
}
// keď sa po odoslaní pýta znova na to isté, heslo nesedelo; veta ostane, kým človek nezačne písať
fun na_heslo(vyzva, n) {
  if (odoslane && vyzva == minula) global.zle = 1;
  if (n > 0) global.zle = 0;
  global.odoslane = 0; global.minula = vyzva; global.pyta = 1;
  pole.SetOpacity(1); popis.SetOpacity(1 - zle); omyl.SetOpacity(zle); bodky(n);
}
fun na_bezne() { if (pyta) global.odoslane = 1; global.pyta = 0; pole.SetOpacity(0); popis.SetOpacity(0); omyl.SetOpacity(0); bodky(0); otazka.SetOpacity(0); }
fun na_otazku(vyzva, odpoved) { pole.SetOpacity(1); t = Image.Text(vyzva + "  " + odpoved, 0.95, 0.93, 0.87); otazka.SetImage(t); na_stred(otazka, t.GetWidth(), py + pv / 2 - t.GetHeight() / 2); otazka.SetOpacity(1); }
Plymouth.SetDisplayPasswordFunction(na_heslo);
Plymouth.SetDisplayNormalFunction(na_bezne);
Plymouth.SetDisplayQuestionFunction(na_otazku);

// správy a priebeh dlhej práce
fun na_spravu(t) { m = Image.Text(t, 0.73, 0.69, 0.78); sprava.SetImage(m); na_stred(sprava, m.GetWidth(), y0 + vyska * 0.90); }
fun skry_spravu(t) { sprava.SetImage(Image.Text("", 0, 0, 0)); }
Plymouth.SetMessageFunction(na_spravu);
Plymouth.SetHideMessageFunction(skry_spravu);
if (aktualizuje) {
  plny = Image("pruh-plny.png");
  fun na_aktualizaciu(p) { w = Math.Int(dr * p / 100); if (w < 1) w = 1; pruh2.SetImage(plny.Scale(w, dl)); }
  Plymouth.SetSystemUpdateFunction(na_aktualizaciu);
}
"""

PONUKA = """# YUTO OS: @NADPIS@
desktop-color: "@POZADIE@"
title-text: ""
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"
+ image { left = 50%-75 top = 13% file = "znak.png" }
+ label { left = 0 top = 13%+166 width = 100% height = 50 align = "center" text = "@OTAZKA@" font = "@VELKE@" color = "@INK@" }
+ label { left = 0 top = 13%+222 width = 100% height = 30 align = "center" text = "@VETA@" font = "@MALE@" color = "@INK2@" }
+ boot_menu { left = 50%-270 top = 13%+290 width = 540 height = 13%+210 item_font = "@MALE@" selected_item_font = "@MALE@" item_color = "@INK2@" selected_item_color = "@ONYOU@" item_height = 24 item_padding = 12 item_spacing = 40 item_icon_space = 0 icon_width = 0 icon_height = 0 scrollbar = false item_pixmap_style = "okraj_*.png" selected_item_pixmap_style = "vyber_*.png" }
+ label { left = 0 top = 100%-92 width = 100% height = 26 align = "center" id = "__timeout__" text = "@CAS@" font = "@MALE@" color = "@INK2@" }
+ label { left = 0 top = 100%-58 width = 100% height = 26 align = "center" text = "@KLAVESY@" font = "@MALE@" color = "@INK2@" }
"""
# ktorú z nich GRUB ukáže, mu povie /usr/libexec/yuto/dobry-start premennou yuto_rec
VETY = {
    "": {"spolocne": {"NADPIS": "ponuka pri štarte počítača", "OTAZKA": "Čo spustiť?", "CAS": "Vybraný riadok sa spustí o %d s", "KLAVESY": "Šípky vyberajú, Enter spúšťa"},
         "ponuky": {"theme": "Prvá je najnovšia verzia, pod ňou je predošlá.", "ine": "Prvý je najnovší YUTO OS, pod ním sú staršie verzie a ostatné systémy.", "nabeh": "Naposledy sa systém nedostal až na plochu. Keby sa to opakovalo, vyber iný riadok."}},
    "-en": {"spolocne": {"NADPIS": "the menu shown when the computer starts", "OTAZKA": "What to start?", "CAS": "The selected line starts in %d s", "KLAVESY": "Arrows select, Enter starts"},
            "ponuky": {"theme": "The newest version comes first, the previous one is below it.", "ine": "The newest YUTO OS comes first, older versions and other systems are below it.", "nabeh": "Last time the system did not reach the desktop. If that happens again, choose another line."}},
}
def ponuka(kam):
    """vzhľad zavádzača GRUB: pozadie, znak, zaoblený výber a písmo vo formáte, ktorému rozumie"""
    kam.mkdir(parents=True, exist_ok=True); png(vyhonok(1), "-8 -8 116 112", 150, 145, kam / "znak.png")
    with tempfile.TemporaryDirectory() as d:
        im = Path(d) / "v.png"; png(f'<rect width="48" height="48" rx="16" fill="{NOC["you"]}"/>', "0 0 48 48", 48, 48, im); cely = cairo.ImageSurface.create_from_png(str(im))
        for (m, x, y) in (("nw", 0, 0), ("n", 1, 0), ("ne", 2, 0), ("w", 0, 1), ("c", 1, 1), ("e", 2, 1), ("sw", 0, 2), ("s", 1, 2), ("se", 2, 2)):
            c = cairo.ImageSurface(cairo.FORMAT_ARGB32, 16, 16); k = cairo.Context(c); k.set_source_surface(cely, -16 * x, -16 * y); k.paint(); c.write_to_png(str(kam / f"vyber_{m}.png"))
            cairo.ImageSurface(cairo.FORMAT_ARGB32, 16, 16).write_to_png(str(kam / f"okraj_{m}.png"))      # rovnaký priehľadný okraj, aby text pri výbere neposkočil
        mena = {}
        for m, vaha, v in (("velke", 500, 34), ("male", 500, 19)):
            f = instantiateVariableFont(TTFont(TU / "pismo/PlayfairDisplay[wght].ttf"), {"wght": vaha})
            for c in f["cmap"].tables: c.cmap.update({48 + i: f"{n}.lf" for i, n in enumerate("zero one two three four five six seven eight nine".split())})      # skákavé číslice vyzerajú v názve verzie ako písmená
            f.save(f"{d}/{m}.ttf"); subprocess.run(["grub2-mkfont", "-n", f"YUTO {m}", "-s", str(v), "-r", "0x20-0x17f,0x2010-0x2026", "-o", str(kam / f"{m}.pf2"), f"{d}/{m}.ttf"], check=True)
            b = (kam / f"{m}.pf2").read_bytes(); i = b.index(b"NAME") + 8; mena[m] = b[i:b.index(b"\0", i)].decode()
    t = PONUKA
    for a, b in {"POZADIE": POZADIE, "INK": NOC["ink"], "INK2": NOC["ink2"], "ONYOU": NOC["onyou"], "VELKE": mena["velke"], "MALE": mena["male"]}.items(): t = t.replace(f"@{a}@", b)
    for pripona, vety in VETY.items():
        s = t
        for a, b in vety["spolocne"].items(): s = s.replace(f"@{a}@", b)
        for n, veta in vety["ponuky"].items(): (kam / f"{n}{pripona}.txt").write_text(s.replace("@VETA@", veta))

def loga(kam):
    kam.mkdir(parents=True, exist_ok=True)
    listy = lambda f: f'<path d="{LEAF_L}" fill="{f["you"]}"/><path d="{LEAF_R}" fill="{f["ai"]}"/><path d="{LEAF_O}" fill="{f["both"]}" stroke="{f["both"]}" stroke-width=".7" stroke-linejoin="round"/>'
    hl = '<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" viewBox="{}">{}</svg>\n'
    out = {}
    for m, f in (("", DEN), ("-dark", NOC)):
        out[f"yuto-logo{m}"] = hl.format(128, 128, "-6 -6 112 112", listy(f))
        d, w = text("YUTO OS", 58, 500, 7); out[f"yuto-logo-text{m}"] = hl.format(round((w + 136) * 1.6), 192, f"0 -10 {w + 136:.0f} 120", f'<g>{listy(f)}</g><g fill="{f["ink"]}" transform="translate(124 71)">{d}</g>')
    for n, s in out.items(): (kam / f"{n}.svg").write_text(s)
    return out
