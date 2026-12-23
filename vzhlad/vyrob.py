#!/usr/bin/env python3
"""Vyrobí celý vzhľad YUTO OS do priečinka hotove/ (obsah sa kopíruje do koreňa obrazu)."""
import importlib.util
import json
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

TU = Path(__file__).resolve().parent
sys.path.insert(0, str(TU))
HOTOVE = TU / "hotove"
H = HOTOVE if "--temy" in sys.argv else TU / "hotove.nove"      # kreslí sa bokom, hotový vzhľad sa vymení až za celý nový
TREBA = {"cairo": "python3-cairo", "PIL": "python3-pillow", "numpy": "python3-numpy", "fontTools": "python3-fonttools"}
DATA = H / "usr/share"
TEMA = DATA / "icons/Yuto"

def ikony():
    import ikony as k
    n = 0
    def uloz(priecinok, meno, kresba, mena=""):
        nonlocal n
        d = TEMA / "scalable" / priecinok; d.mkdir(parents=True, exist_ok=True); prvy = None
        for m in [meno, *mena.split()]:
            c = d / f"{m}.svg"
            if c.exists() or c.is_symlink(): c.unlink()
            if prvy is None: c.write_text(k.svg(kresba)); prvy = c.name
            else: c.symlink_to(prvy)
            n += 1
    for kod, (nazov, kresba) in k.APP.items():
        m = k.MENA[kod].split(); uloz("apps", m[0], kresba, " ".join(m[1:]))
    for m, (_, kresba, mena) in k.miesta().items(): uloz("places", m, kresba, mena)
    for m, (kresba, mena) in k.typy().items(): uloz("mimetypes", m, kresba, mena)
    for m, (kresba, mena) in k.zariadenia().items(): uloz("status" if m.startswith(("dialog", "avatar", "image", "ready")) else "devices", m, kresba, mena)
    (DATA / "yuto").mkdir(parents=True, exist_ok=True)
    (DATA / "yuto/dlazdica.svg").write_text(k.svg(k.t.tile(k.c.paper, k.c.sand2)))
    return f"{n} farebných ikon"
def symboly():
    import symboly as y
    d = TEMA / "symbolic/vsetko"; d.mkdir(parents=True, exist_ok=True); n = 0; videne = {}
    for kod, (kresba, mena) in y.G.items():
        prvy = None
        for m in mena:
            assert m not in videne, f"symbol {m} je v {videne[m]} aj v {kod}"
            videne[m] = kod; c = d / f"{m}-symbolic.svg"
            if c.exists() or c.is_symlink(): c.unlink()
            if prvy is None: c.write_text(y.svg(kresba)); prvy = c.name
            else: c.symlink_to(prvy)
            n += 1
    return f"{n} symbolov z {len(y.G)} kresieb"
def kurzory():
    import kurzory as x
    return f"{x.zapis(TEMA / 'cursors')} kurzorov"
def tapeta(a):
    import tapety as t
    kod, rezim = a; d = DATA / "backgrounds/yuto"; d.mkdir(parents=True, exist_ok=True); t.png(t.TAPETY[kod][1](rezim), d / f"{kod}-{'den' if rezim == 'day' else 'noc'}.png"); return f"tapeta {kod} {rezim}"
def tapety_zoznam():
    import tapety as t
    d = DATA / "gnome-background-properties"; d.mkdir(parents=True, exist_ok=True); b = "/usr/share/backgrounds/yuto"
    x = "".join(f'  <wallpaper deleted="false">\n    <name>{en}</name>\n    <name xml:lang="sk">{n}</name>\n    <filename>{b}/{k}-den.png</filename>\n    <filename-dark>{b}/{k}-noc.png</filename-dark>\n    <options>zoom</options>\n    <shade_type>solid</shade_type>\n    <pcolor>#F8E9D3</pcolor>\n    <scolor>#1B1425</scolor>\n  </wallpaper>\n' for k, (n, _, en) in t.TAPETY.items())
    (d / "yuto.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd">\n<wallpapers>\n{x}</wallpapers>\n'); return "zoznam tapiet"
def avatary():
    import avatary as a, tapety as t; k = DATA / "yuto/avatary"; k.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(a.AVATARY, 1): t.png(a.svg(f), k / f"{i:02d}-{f.__name__}.png", 512, 512)
    return f"{len(a.AVATARY)} obrázkov k účtu"
def start():
    import start as s
    s.snimky(DATA / "plymouth/themes/yuto"); s.ponuka(DATA / "yuto/start"); s.loga(DATA / "icons/hicolor/scalable/apps"); p = DATA / "pixmaps"; p.mkdir(parents=True, exist_ok=True)
    for c in (TEMA / f"scalable/places/{x}.svg" for x in ("start-here", "distributor-logo", "fedora-logo-icon")): c.parent.mkdir(parents=True, exist_ok=True); shutil.copy(DATA / "icons/hicolor/scalable/apps/yuto-logo.svg", c)
    # prvé nastavenie: kresba je pozadie hlavičky, aby ju vyplnila pri každej veľkosti okna; pôvodný obrázok nahradí prázdny
    import tapety as t; k = DATA / "yuto/start"; t.png(t.uvod(), k / "uvod.png", 2048, 902)
    (k / "uvod.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="845" viewBox="0 0 1920 845"><path d="M0 0H1920V845H0Z" fill="#fff" fill-opacity="0"/></svg>\n')
    (k / "uvod.css").write_text('.welcome-header-box { padding: 0; background: #F8E9D3 url("file:///usr/share/yuto/start/uvod.png") center 80% / cover no-repeat; }\n.welcome-status-page { padding: 30px; }\n')
    from farby import NOC
    s.png(s.vyhonok(1), "-8 -8 116 112", 116, 112, p / "yuto-logo.png")
    d, w = s.text("YUTO OS", 40, 500, 5); (p / "yuto-prihlasenie.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{round((w + 74) * .8)}" height="46" viewBox="0 0 {w + 74:.0f} 58"><g transform="scale(.56)">{s.vyhonok(1)}</g><g fill="{NOC["ink"]}" transform="translate(70 44)">{d}</g></svg>\n'); return "štart a logá"
def zvuky():
    import zvuky as z
    with tempfile.TemporaryDirectory() as t: return f"{z.zapis(DATA / 'sounds/Yuto', Path(t))} zvukov"
def temy():
    import farby as f
    def w(c, t): c = DATA / c; c.parent.mkdir(parents=True, exist_ok=True); c.write_text(t)
    w("yuto/gtk/gtk4.css", f.gtk4()); w("yuto/gtk/aplikacie.css", f.aplikacie((TU / "aplikacie.css").read_text()))
    for n, noc in (("Yuto", False), ("Yuto-noc", True)):
        w(f"themes/{n}/gtk-3.0/gtk.css", f.gtk3(noc)); w(f"themes/{n}/gtk-3.0/gtk-dark.css", f.gtk3(True)); w(f"themes/{n}/index.theme", f"[Desktop Entry]\nType=X-GNOME-Metatheme\nName={n}\nEncoding=UTF-8\n\n[X-GNOME-Metatheme]\nGtkTheme={n}\nIconTheme=Yuto\nCursorTheme=Yuto\n")
    for noc in (False, True): w(f"gtksourceview-5/styles/yuto{'-noc' if noc else ''}.xml", f.editor(noc))
    for noc in (False, True): w(f"yuto/claude/{'noc' if noc else 'den'}.json", f.claude(noc))
    w("yuto/farby.json", json.dumps({"den": f.DEN, "noc": f.NOC, "terminal": f.TERMINAL}, indent=1) + "\n")
    p = TU / "shell.css.in"
    if p.exists():
        for noc in (False, True): w(f"gnome-shell/extensions/yuto@yuto.os/stylesheet-{'dark' if noc else 'light'}.css", f.sablona(p.read_text(), noc))
    z = TU.parent / "nazivo/usr/share/cockpit/branding/yuto"; z.mkdir(parents=True, exist_ok=True); i = (TU / "instalator.css.in").read_text()      # inštalátor na živom médiu
    (z / "branding.css").write_text((TU / "instalator-spolocne.css").read_text() + f.sablona(i, False).replace("@koren@", ":root") + f.sablona(i, True).replace("@koren@", "html.pf-v6-theme-dark")); shutil.copy(DATA / "icons/hicolor/scalable/apps/yuto-logo.svg", z / "logo.svg")
    d = DATA / "fonts/yuto-playfair"; d.mkdir(parents=True, exist_ok=True)
    for x in (TU / "pismo").iterdir(): shutil.copy(x, d / x.name)
    return "témy a písmo"
def index():
    ctx = {"scalable/apps": "Applications", "scalable/places": "Places", "scalable/mimetypes": "MimeTypes", "scalable/devices": "Devices", "scalable/status": "Status", "symbolic/vsetko": "Actions"}
    ctx["png/apps"] = "Applications"          # sem yutod kreslí ikony cudzích programov (~/.local/share/icons/Yuto)
    t = "[Icon Theme]\nName=Yuto\nComment=Cut from paper\nComment[sk]=Vystrihnuté z papiera\nInherits=Adwaita,hicolor\nExample=folder\nDirectories=" + ",".join(ctx) + "\n"
    for d, c in ctx.items(): t += f"\n[{d}]\nContext={c}\nSize={16 if d.startswith('sym') else 128}\nMinSize=8\nMaxSize=1024\nType=Scalable\n"
    TEMA.mkdir(parents=True, exist_ok=True); (TEMA / "index.theme").write_text(t); (TEMA / "cursor.theme").write_text("[Icon Theme]\nName=Yuto\nInherits=Yuto\n")
    d = DATA / "icons/default"; d.mkdir(parents=True, exist_ok=True); (d / "index.theme").write_text("[Icon Theme]\nName=Default\nComment=Default cursor theme\nInherits=Yuto\n")
    (TEMA / "png/apps").mkdir(parents=True, exist_ok=True); (TEMA / "png/apps/.priecinok").touch(); return "opis témy"

if __name__ == "__main__":
    if "--temy" in sys.argv: print(temy()); sys.exit()
    chyba = [b for m, b in TREBA.items() if not importlib.util.find_spec(m)] + ([] if shutil.which("grub2-mkfont") else ["grub2-tools-extra"])
    pip = [] if importlib.util.find_spec("pathops") else ["skia-pathops"]          # vo Fedore nie je
    if chyba or pip: sys.exit(f"Na kreslenie chýba {', '.join(chyba + pip)}. Hotový vzhľad ostal, ako bol. Doplníš to takto:" + "".join(f"\n  {k} {' '.join(x)}" for k, x in (("sudo dnf install", chyba), ("pip install --user", pip)) if x))
    if H.exists(): shutil.rmtree(H)
    t0 = time.time()
    try:
      with ProcessPoolExecutor(8) as ex:
        praca = [ex.submit(f) for f in (ikony, symboly, kurzory, avatary, start, zvuky, index, tapety_zoznam)] + [ex.submit(tapeta, (k, r)) for k in ("kopec", "vzor", "krajina") for r in ("day", "night")]
        for p in praca: print(" ", p.result(), flush=True)
      print(" ", temy(), flush=True)          # až nakoniec, berie si nakreslené logo
    except BaseException: shutil.rmtree(H, ignore_errors=True); raise
    if HOTOVE.exists(): shutil.rmtree(HOTOVE)
    H.rename(HOTOVE)
    print(f"hotovo za {time.time() - t0:.1f} s, {sum(x.stat().st_size for x in HOTOVE.rglob('*') if x.is_file() and not x.is_symlink()) / 1e6:.1f} MB")
