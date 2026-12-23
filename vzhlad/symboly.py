"""Jednofarebné symboly YUTO OS.

Kreslia sa na mriežke 20 x 20 (kresba 1,5 až 18,5), hrúbka 2,1, guľaté konce.
Ťahy sa prevedú na plochy, lebo GNOME Shell aj GTK symbolom prefarbujú výplň.
"""
import re
import pathops
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from tvary import LEAF_L, LEAF_R, LEAF_O

W = 2.1
S = lambda d, w=W: ("s", d, w)
F = lambda d: ("f", d)
R = lambda x, y, w, h, r=0: ("f", _rect(x, y, w, h, r))
B = lambda x, y, w, h, r=2.8, s=W: ("s", _rect(x, y, w, h, r), s)
D = lambda x, y, r: ("f", _kruh(x, y, r))
O = lambda x, y, r, s=W: ("s", _kruh(x, y, r), s)
M = lambda *k: ("-", k)            # vyrezať
Z = lambda *k: ("dim", k)          # priesvitná časť
def T(m, *k): return ("t", m, k)
def X(*k): return T((-1, 0, 0, 1, 20, 0), *k)   # zrkadlo vľavo/vpravo
def Y(*k): return T((1, 0, 0, -1, 0, 20), *k)   # zrkadlo hore/dole
def K(s, x, y, *k): return T((s, 0, 0, s, x, y), *k)  # zmenšiť a posunúť

def _rect(x, y, w, h, r):
    if not r: return f"M{x} {y}H{x+w}V{y+h}H{x}Z"
    r = min(r, w / 2, h / 2)
    return (f"M{x+r} {y}H{x+w-r}A{r} {r} 0 0 1 {x+w} {y+r}V{y+h-r}A{r} {r} 0 0 1 {x+w-r} {y+h}"
            f"H{x+r}A{r} {r} 0 0 1 {x} {y+h-r}V{y+r}A{r} {r} 0 0 1 {x+r} {y}Z")
def _kruh(x, y, r): return f"M{x-r} {y}A{r} {r} 0 1 1 {x+r} {y}A{r} {r} 0 1 1 {x-r} {y}Z"

def _cesta(d, m=None):
    p = pathops.Path(); pen = p.getPen()
    parse_path(d, TransformPen(pen, m) if m else pen); return p
def _nasob(a, b):   # najprv b, potom a
    return (a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1], a[0]*b[2]+a[2]*b[3], a[1]*b[2]+a[3]*b[3],
            a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5])
I0 = (1, 0, 0, 1, 0, 0)

def _spoj(prvky, m=I0):
    """vráti (plná plocha, priesvitná plocha)"""
    plna, slaba = pathops.Path(), pathops.Path()
    for p in prvky:
        k = p[0]
        if k == "f": a = _cesta(p[1], m)
        elif k == "s":
            a = _cesta(p[1], m)
            a.stroke(p[2] * abs(m[0] * m[3] - m[1] * m[2]) ** .5, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
            a.convertConicsToQuads(.05)
        elif k == "t":
            a, b = _spoj(p[2], _nasob(m, p[1])); slaba = pathops.op(slaba, b, pathops.PathOp.UNION)
        elif k == "-":
            a, _ = _spoj(p[1], m)
            plna = pathops.op(plna, a, pathops.PathOp.DIFFERENCE); slaba = pathops.op(slaba, a, pathops.PathOp.DIFFERENCE); continue
        elif k == "dim":
            a, _ = _spoj(p[1], m); slaba = pathops.op(slaba, a, pathops.PathOp.UNION); continue
        plna = pathops.op(plna, a, pathops.PathOp.UNION)
    return plna, slaba

def _d(p):
    pen = SVGPathPen(None, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip(".")); p.draw(pen); return pen.getCommands()

def svg(g, farba="#241033"):
    plna, slaba = _spoj(g)
    slaba = pathops.op(slaba, plna, pathops.PathOp.DIFFERENCE)
    o = ""
    for p, x in ((slaba, ' opacity=".35"'), (plna, "")):
        d = _d(p)
        if d: o += f'<path{x} fill="{farba}" d="{d}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="1.5 1.5 17 17">{o}</svg>\n'

# ---------------------------------------------------------------- stavebné diely
SKRT = lambda: (M(S("M4.4 2.4L17.6 15.6", 2.4)), S("M3 3L17 17", 2))          # preškrtnutie
def nie(*g): return [*g, *SKRT()]
def odznak(g, *znak): return [*g, M(D(14.6, 14.6, 5.2)), *znak]                # vpravo dole
_vykr = [S("M14.6 11.4V14.2", 2), D(14.6, 17.1, 1.2)]
_x = [S("M12.6 12.6L16.6 16.6M16.6 12.6L12.6 16.6", 2)]
_ok = [S("M11.4 14.8L13.8 17L17.8 12.2", 2)]
_plusm = [S("M14.6 11.4V17.8M11.4 14.6H17.8", 2)]

lupa = [O(8.4, 8.4, 5.8), S("M12.8 12.8L17.2 17.2")]
wifi3, wifi2, wifi1 = S("M2.4 7.8a10.75 10.75 0 0 1 15.2 0"), S("M5.5 11.3a6.4 6.4 0 0 1 9 0"), D(10, 15.4, 2)
repro = F("M1.8 8.6Q1.8 7 3.4 7H5.2L8.4 4Q10.4 2.4 10.4 5V15Q10.4 17.6 8.4 16L5.2 13H3.4Q1.8 13 1.8 11.4Z")
vlna1, vlna2 = S("M13.2 7.4a3.9 3.9 0 0 1 0 5.2"), S("M15.6 4.6a7.8 7.8 0 0 1 0 10.8")
mikro = [R(6.8, 1.8, 6.4, 10.2, 3.2), S("M3.8 9.4a6.2 6.2 0 0 0 12.4 0M10 15.8V17.4")]
obal_b = [B(2.5, 5.4, 13.2, 9.2, 2.9), R(16.6, 8, 2, 4, 1)]
blesk = F("M10.6 2.2Q12 .9 11.6 2.8L10.4 7.8H13.4Q14.8 7.8 13.9 9.1L8.4 17.6Q7.2 19 7.6 17.2L8.8 12.2H5.8Q4.4 12.2 5.3 10.9Z")
def bateria(u, nab=False):
    g = [*obal_b]
    if u: g.append(R(4.6, 7.5, max(1.8, 9 * u), 5, 1.2))
    if nab: g += [M(T((.92, 0, 0, .92, .1, .8), blesk, ("s", blesk[1], 2.6))), T((.92, 0, 0, .92, .1, .8), blesk)]
    return g
priec = F("M1.8 5.6Q1.8 3.4 4 3.4H7.2Q8.1 3.4 8.8 4L10.2 5.2H16Q18.2 5.2 18.2 7.4V14.4Q18.2 16.6 16 16.6H4Q1.8 16.6 1.8 14.4Z")
subor = F("M4 4.2Q4 1.8 6.4 1.8H11.2V5.8Q11.2 8 13.4 8H16V15.8Q16 18.2 13.6 18.2H6.4Q4 18.2 4 15.8ZM13 2.2L15.8 6.2H13.8Q13 6.2 13 5.4Z")
oblak = F("M5.4 16.4A4.2 4.2 0 0 1 4.9 8.1A5.5 5.5 0 0 1 15.4 9.2A3.65 3.65 0 0 1 14.9 16.4Z")
oblakH = K(.92, .8, -1.6, oblak)
stit = F("M8.9 1.9Q10 1.5 11.1 1.9L16 3.7Q17 4.1 17 5.2V9.2C17 13.6 14.4 16.7 10.8 18.2Q10 18.5 9.2 18.2C5.6 16.7 3 13.6 3 9.2V5.2Q3 4.1 4 3.7Z")
zam = [R(3.6, 8.4, 12.8, 9.6, 2.8)]
slnko = [D(10, 10, 4.1), S("M10 2.4V3.2M10 16.8V17.6M2.4 10H3.2M16.8 10H17.6M4.6 4.6L5.2 5.2M14.8 14.8L15.4 15.4M15.4 4.6L14.8 5.2M5.2 14.8L4.6 15.4", 2)]
mesiac = F("M8.6 2.2Q9.6 2 9 3C6.4 7.6 9.4 13.4 15.6 13Q18 12.8 16.8 14.3A8 8 0 1 1 8.6 2.2Z")
monitor = [B(2.6, 3, 14.8, 10.4, 2.6), S("M10 13.6V16.8M6.4 17.2H13.6")]
ceruzka = F("M12.6 3.3Q14.1 1.8 15.6 3.3L16.7 4.4Q18.2 5.9 16.7 7.4L7.6 16.5Q7.1 17 6.3 17.2L3.4 17.8Q2 18 2.2 16.6L2.8 13.7Q3 12.9 3.5 12.4Z")
kosT = F("M4.2 7H15.8L15 16Q14.8 18.2 12.6 18.2H7.4Q5.2 18.2 5 16Z")
osobaT = [D(10, 6, 4), F("M2.8 16.4C2.8 12.8 5.8 11.2 10 11.2C14.2 11.2 17.2 12.8 17.2 16.4Q17.2 18.2 15.4 18.2H4.6Q2.8 18.2 2.8 16.4Z")]
trojuh = F("M8 3Q10 -.2 12 3L18 13.8Q19.6 17.2 16 17.2H4Q.4 17.2 2 13.8Z")
hv = "M8.9 2.5Q10 .7 11.1 2.5L12.9 6.5L17.2 7.1Q19 7.5 17.8 8.9L14.7 12L15.5 16.4Q15.6 18.3 13.9 17.6L10 15.5L6.1 17.6Q4.4 18.3 4.5 16.4L5.3 12L2.2 8.9Q1 7.5 2.8 7.1L7.1 6.5Z"
ozub = [*[T((c, s, -s, c, 10 - 10*c + 10*s, 10 - 10*s - 10*c), R(8.2, 1.6, 3.6, 5, 1.4)) for c, s in
          ((1, 0), (.7071, .7071), (0, 1), (-.7071, .7071), (-1, 0), (-.7071, -.7071), (0, -1), (.7071, -.7071))], D(10, 10, 6), M(D(10, 10, 2.7))]
zvon = F("M10 1.8C6 1.8 4.6 4.7 4.6 7.8C4.6 10.8 3.2 11.8 2.8 13.2Q2.5 14.8 4 14.8H16Q17.5 14.8 17.2 13.2C16.8 11.8 15.4 10.8 15.4 7.8C15.4 4.7 14 1.8 10 1.8ZM7.6 16a2.4 2.4 0 0 0 4.8 0Z")
kal = [B(2.8, 3.8, 14.4, 13.4, 3), R(2.4, 3.4, 15.2, 4.8, 2.2), S("M6.4 2.4V4M13.6 2.4V4")]
hodin = [O(10, 10, 7.2), S("M10 6V10.2L12.8 12")]
puzz = F("M4.8 5.2H7.2C6.4 2.8 8 1.8 9.4 1.8C10.8 1.8 12.4 2.8 11.6 5.2H13.6Q15.4 5.2 15.4 7V9C17.6 8.2 18.6 9.8 18.6 11.2C18.6 12.6 17.6 14.2 15.4 13.4V16.2Q15.4 18 13.6 18H4.8Q3 18 3 16.2V13.2C5.2 14 6.4 12.6 6.4 11.2C6.4 9.8 5.2 8.4 3 9.2V7Q3 5.2 4.8 5.2Z")
zemeg = [O(10, 10, 7.2), S("M3 10H17M10 2.8C13.6 6.6 13.6 13.4 10 17.2C6.4 13.4 6.4 6.6 10 2.8Z", 1.9)]
notebook = [B(3.6, 3.4, 12.8, 9, 2.2), S("M2.6 16.4H17.4")]
slucha = [S("M3.6 12.4V10A6.4 6.4 0 0 1 16.4 10V12.4"), R(2, 10.8, 4.4, 7, 2), R(13.6, 10.8, 4.4, 7, 2)]
film = [R(1.8, 3.4, 16.4, 13.2, 3), M(R(4, 5.6, 1.8, 1.8, .5), R(4, 9.1, 1.8, 1.8, .5), R(4, 12.6, 1.8, 1.8, .5), R(14.2, 5.6, 1.8, 1.8, .5), R(14.2, 9.1, 1.8, 1.8, .5), R(14.2, 12.6, 1.8, 1.8, .5))]
nota = [D(6, 15, 3), D(14.6, 13.4, 3), S("M8 14.8V5.6Q8 4.4 9.2 4.1L15.2 2.9Q16.6 2.6 16.6 4V13.2", 2)]
obraz = [B(2.6, 3.4, 14.8, 13.2, 3), D(7, 7.8, 1.6), S("M3.6 14.6L8.8 10L11.6 12.6L13.4 11L16.6 14")]
listok = F("M16.6 2.6Q17.8 2.4 17.6 3.6C17.4 11.6 13.6 16.6 7.6 16.2C6.4 16.1 5.6 15.7 5 15.1L3.8 17.2Q3 18.4 2 17.4Q1.6 16.8 2.2 16L3.8 13.2C2.6 7 7.4 3 16.6 2.6Z")
krabica = [F("M9 1.9Q10 1.4 11 1.9L16.6 4.6L10 7.8L3.4 4.6ZM2.4 6.1L9 9.3V18.2L3.2 15.4Q2.4 15 2.4 14.1ZM17.6 6.1L11 9.3V18.2L16.8 15.4Q17.6 15 17.6 14.1Z")]
plochaT = [B(2.6, 3.4, 14.8, 13.2, 3), S("M7 13.4H13")]
pinT = [F("M10 1.8C6.2 1.8 3.6 4.6 3.6 8.2C3.6 12 7 14.4 9 17.6Q10 19 11 17.6C13 14.4 16.4 12 16.4 8.2C16.4 4.6 13.8 1.8 10 1.8Z"), M(D(10, 8.2, 2.5))]
oko = [S("M2.6 10C4.4 6.5 7 4.8 10 4.8C13 4.8 15.6 6.5 17.4 10C15.6 13.5 13 15.2 10 15.2C7 15.2 4.4 13.5 2.6 10Z"), D(10, 10, 2.7)]
tlac = [R(5.2, 1.8, 9.6, 3.8, 1.2), R(1.8, 6.6, 16.4, 8, 2.4), M(R(4.2, 10.4, 11.6, 9, 1.6)), R(5.6, 11.8, 8.8, 6.4, 1.4)]
strom = [R(6.8, 1.8, 6.4, 5.4, 1.6), R(1.8, 12.8, 6, 5.4, 1.6), R(12.2, 12.8, 6, 5.4, 1.6), S("M10 7V10M4.8 13V11.6Q4.8 10 6.4 10H13.6Q15.2 10 15.2 11.6V13", 1.9)]
def stlpce(n): return [Z(*[R(1.8 + 4.3 * i, 14.6 - 3.6 * i, 3.4, 3.6 + 3.6 * i, 1.2) for i in range(n, 4)])] + [R(1.8 + 4.3 * i, 14.6 - 3.6 * i, 3.4, 3.6 + 3.6 * i, 1.2) for i in range(n)]
sipH = S("M10 17V3.6M4.6 8.8L10 3.4L15.4 8.8")
gamep = [F("M6 4.6H14C17 4.6 18.4 8 18.4 12.4C18.4 15 17.4 16.2 15.9 16.2C14 16.2 13.6 13.2 12 13.2H8C6.4 13.2 6 16.2 4.1 16.2C2.6 16.2 1.6 15 1.6 12.4C1.6 8 3 4.6 6 4.6Z"), M(S("M6.6 7.2V10.4M5 8.8H8.2", 1.6), D(12.6, 10, 1.1), D(14.6, 7.8, 1.1))]
paleta = [F("M10 1.8C5.4 1.8 1.8 5.4 1.8 10C1.8 14.6 5.4 18.2 9.6 18.2C11.4 18.2 12 17 11.6 15.6C11.2 14 12 12.8 13.8 12.8H15.6C17.4 12.8 18.2 11.4 18.2 9.6C18.2 5.2 14.6 1.8 10 1.8Z"), M(D(6, 9.6, 1.45), D(8.8, 5.8, 1.45), D(13.4, 6.4, 1.45))]
klav = [R(1.6, 4.4, 16.8, 11.2, 3), M(*[R(x, 7, 1.9, 1.9, .5) for x in (4.2, 7.2, 10.2, 13.2)], *[S("M6.6 12.4H13.4", 1.8)])]
fotak = [F("M1.8 7.4Q1.8 5 4.2 5H5.4L6.6 3.2Q7.2 2.4 8.2 2.4H11.8Q12.8 2.4 13.4 3.2L14.6 5H15.8Q18.2 5 18.2 7.4V14.2Q18.2 16.8 15.6 16.8H4.4Q1.8 16.8 1.8 14.2Z"), M(D(10, 10.6, 3.9)), D(10, 10.6, 2.1)]
diskT = [R(3.2, 1.6, 13.6, 16.8, 3), M(D(10, 8.1, 4.5)), D(10, 8.1, 1.6), M(S("M6.7 15.2H9.7", 1.7))]
telo_info = D(10, 10, 8.2)
bubl = F("M1.8 6.2Q1.8 2.6 5.4 2.6H14.6Q18.2 2.6 18.2 6.2V10.6Q18.2 14.2 14.6 14.2H9.6L6 17.4Q4.6 18.4 4.6 16.8V14.1Q1.8 13.6 1.8 10.6Z")
menovka = lambda *g: [subor, M(*g)]
kruhNap = [D(10, 10, 8.2)]

G = {}   # názov: (kresba, [štandardné mená])
def g(meno, kresba, mena): G[meno] = (list(kresba) if isinstance(kresba, (list, tuple)) and kresba and not isinstance(kresba[0], str) else [kresba], mena.split())

# ---------------------------------------------------------------- akcie
g("hladat", lupa, "edit-find system-search preferences-system-search folder-saved-search org.gnome.Settings-search")
g("priblizit", [*lupa, S("M8.4 6V10.8M6 8.4H10.8", 1.9)], "zoom-in")
g("oddialit", [*lupa, S("M6 8.4H10.8", 1.9)], "zoom-out")
g("povodna", [*lupa, S("M8.8 10.8V6L7.4 7", 1.9)], "zoom-original")
g("plus", S("M10 3.4V16.6M3.4 10H16.6"), "list-add value-increase tab-new appointment-new contact-new-small")
g("minus", S("M3.4 10H16.6"), "list-remove value-decrease")
g("zavriet", S("M5.2 5.2L14.8 14.8M14.8 5.2L5.2 14.8"), "window-close process-stop preview-close list-remove-all tab-close")
g("mensie", S("M4.4 13.6H15.6"), "window-minimize")
g("vacsie", B(4.2, 4.2, 11.6, 11.6, 2.8), "window-maximize")
g("obnov_okno", [B(3, 6.8, 10.2, 10.2, 2.6), S("M7 3H14Q17 3 17 6V13")], "window-restore")
g("nove_okno", [B(2.6, 3.4, 14.8, 13.2, 3), S("M10 7V13M7 10H13", 1.9)], "window-new")
g("menu", S("M3.2 5H16.8M3.2 10H16.8M3.2 15H16.8"), "open-menu format-justify-fill")
g("viac", [D(4, 10, 1.75), D(10, 10, 1.75), D(16, 10, 1.75)], "view-more-horizontal content-loading")
g("viac_v", [D(10, 4, 1.75), D(10, 10, 1.75), D(10, 16, 1.75)], "view-more")
g("hotovo", S("M3.6 10.8L8 15.2L16.4 5.4"), "object-select check emblem-ok emblem-default selection-mode ornament-check")
g("obnovit", [S("M15.7 6.6A6.9 6.9 0 1 0 16.9 10.9"), F("M18.2 3Q18.2 1.9 17.4 2.7L11.6 8.5Q10.8 9.3 12 9.3H16.8Q18.2 9.3 18.2 7.9Z")], "view-refresh system-reboot emblem-synchronizing mail-send-receive media-playlist-repeat-legacy org.gnome.Settings-system-update")
g("spat_krok", S("M7.4 3L3.2 7.2L7.4 11.4M3.6 7.2H11.6A4.8 4.8 0 0 1 11.6 16.8H7"), "edit-undo document-revert edit-undo-symbolic-ltr")
g("vpred_krok", X(S("M7.4 3L3.2 7.2L7.4 11.4M3.6 7.2H11.6A4.8 4.8 0 0 1 11.6 16.8H7")), "edit-redo go-jump")
g("kopirovat", [B(7.2, 7.2, 9.8, 9.8, 2.6), S("M4.4 12.8Q3 12.6 3 11V5.8Q3 3 5.8 3H11Q12.6 3 12.8 4.4")], "edit-copy")
g("vystrihnut", [O(5, 14.6, 2.5), O(15, 14.6, 2.5), S("M6.5 12.5L13.8 2.8M13.5 12.5L6.2 2.8")], "edit-cut")
g("vlozit", [B(3.6, 4.2, 12.8, 13, 2.8), R(6.4, 1.8, 7.2, 5, 1.9)], "edit-paste")
g("upravit", ceruzka, "document-edit text-editor accessories-text-editor org.gnome.TextEditor")
g("vymazat", [F("M7.2 3.6H15.2Q18.2 3.6 18.2 6.6V13.4Q18.2 16.4 15.2 16.4H7.2Q6 16.4 5.1 15.4L1.6 11.3Q.7 10 1.6 8.7L5.1 4.6Q6 3.6 7.2 3.6Z"), M(S("M9.2 7.6L14 12.4M14 7.6L9.2 12.4", 1.9))], "edit-clear edit-clear-all")
g("tlacit", tlac, "document-print printer printer-network preferences-devices-printer org.gnome.Settings-printers printer-printing")
g("tlaciaren_pozor", odznak(tlac, *_vykr), "printer-warning printer-error")
g("novy_dokument", [subor, M(S("M10 9.8V15.2M7.3 12.5H12.7", 1.9))], "document-new")
g("ulozit", S("M10 2.8V12.4M5.4 8L10 12.6L14.6 8M3.4 17H16.6"), "document-save folder-download emblem-downloads browser-download document-save-as")
g("otvorit", [F("M1.8 5.4Q1.8 3.2 4 3.2H7.2Q8.1 3.2 8.8 3.8L10.2 5H14.4Q16.6 5 16.6 7.2H6.4Q4.6 7.2 4 8.9L2.4 14Q1.8 13.6 1.8 12.4Z"), F("M6.8 8.8H17.2Q19 8.8 18.4 10.5L16.8 15.1Q16.2 16.8 14.4 16.8H4.6Q2.8 16.8 3.4 15.1L5 10.4Q5.5 8.8 6.8 8.8Z")], "document-open folder-open folder-visiting folder-drag-accept")
g("nedavne", hodin, "document-open-recent preferences-system-time clock org.gnome.clocks org.gnome.Settings-time emoji-recent")
g("vlastnosti", S("M3 6H7.4M13 6H17M3 14H7M12.6 14H17") if 0 else [S("M2.8 6H7M13.2 6H17.2M2.8 14H6.8M13 14H17.2"), O(10.1, 6, 2.6), O(9.9, 14, 2.6)], "document-properties preferences-system emblem-system-old preferences-other multimedia-volume-control-old org.gnome.Settings-system")
g("odoslat", F("M3 3.6Q1.8 1.4 4.2 2.1L17.4 8.5Q19.4 10 17.4 11.5L4.2 17.9Q1.8 18.6 3 16.4L6 11.2H10.6Q12 10 10.6 8.8H6Z"), "document-send mail-send")
g("zdielat", [D(15.2, 4.4, 2.8), D(4.6, 10, 2.8), D(15.2, 15.6, 2.8), S("M4.6 10L15.2 4.4M4.6 10L15.2 15.6", 1.9)], "send-to preferences-system-sharing emblem-shared folder-publicshare org.gnome.Settings-sharing")
g("odkaz", S("M8.4 11.6A3.5 3.5 0 0 0 13.4 11.6L16.1 8.9A3.5 3.5 0 0 0 11.1 3.9L10 5M11.6 8.4A3.5 3.5 0 0 0 6.6 8.4L3.9 11.1A3.5 3.5 0 0 0 8.9 16.1L10 15"), "insert-link emblem-symbolic-link")
g("cela", S("M3.4 7.4V5.8Q3.4 3.4 5.8 3.4H7.4M12.6 3.4H14.2Q16.6 3.4 16.6 5.8V7.4M16.6 12.6V14.2Q16.6 16.6 14.2 16.6H12.6M7.4 16.6H5.8Q3.4 16.6 3.4 14.2V12.6"), "view-fullscreen zoom-fit-best shell-focus-desktop")
g("cela_spat", S("M7.4 3V5Q7.4 7.4 5 7.4H3M17 7.4H15Q12.6 7.4 12.6 5V3M12.6 17V15Q12.6 12.6 15 12.6H17M3 12.6H5Q7.4 12.6 7.4 15V17"), "view-restore")
g("mriezka", [R(2.4, 2.4, 6.6, 6.6, 2.1), R(11, 2.4, 6.6, 6.6, 2.1), R(2.4, 11, 6.6, 6.6, 2.1), R(11, 11, 6.6, 6.6, 2.1)], "view-app-grid view-grid preferences-desktop-apps applications-all org.gnome.Settings-applications shell-focus-app-grid focus-legacy-systray")
g("zoznam", [*[R(2.2, y, 4, 4, 1.4) for y in (2.4, 8, 13.6)], S("M9.4 4.4H16.8M9.4 10H16.8M9.4 15.6H16.8")], "view-list")
g("odrazky", [*[D(3.6, y, 1.7) for y in (4.6, 10, 15.4)], S("M8.4 4.6H16.8M8.4 10H16.8M8.4 15.4H16.8")], "view-list-bullet view-list-ordered")
g("triedit_dole", S("M3 4.8H17M5.8 10H14.2M8.6 15.2H11.4"), "view-sort-descending")
g("triedit_hore", Y(S("M3 4.8H17M5.8 10H14.2M8.6 15.2H11.4")), "view-sort-ascending")
g("pripnut", [F("M7.4 2H12.6Q13.6 2 13.5 3L13 7.6L15.4 9.8Q16 10.4 16 11.2Q16 12.4 14.8 12.4H5.2Q4 12.4 4 11.2Q4 10.4 4.6 9.8L7 7.6L6.5 3Q6.4 2 7.4 2Z"), S("M10 12V17.2", 2)], "view-pin")
g("vidno", oko, "view-reveal preferences-system-privacy org.gnome.Settings-privacy")
g("nevidno", nie(*oko), "view-conceal")
g("bocnica", [B(2.6, 3.4, 14.8, 13.2, 3), S("M8 3.6V16.4")], "sidebar-show")
g("bocnica_p", X(B(2.6, 3.4, 14.8, 13.2, 3), S("M8 3.6V16.4")), "sidebar-show-right")
g("hviezda", F(hv), "starred star-new emblem-favorite user-bookmarks bookmark-new")
g("hviezda_nic", S("M10 2.9L12.3 7.5L17.3 8.1L13.7 11.7L14.5 16.7L10 14.4L5.5 16.7L6.3 11.7L2.7 8.1L7.7 7.5Z", 1.9), "non-starred")
g("hviezda_pol", [S("M10 2.9L12.3 7.5L17.3 8.1L13.7 11.7L14.5 16.7L10 14.4L5.5 16.7L6.3 11.7L2.7 8.1L7.7 7.5Z", 1.9), F("M10 2.9V14.4L5.5 16.7L6.3 11.7L2.7 8.1L7.7 7.5Z")], "semi-starred")
g("sponka", S("M14.8 8.6L9 14.4A2.3 2.3 0 0 1 5.7 11.1L11.7 5.1A3.7 3.7 0 0 1 16.9 10.3L10.3 16.9", 1.9) if 0 else S("M15.4 9.4L9.7 15.1A3.7 3.7 0 0 1 4.5 9.9L10.9 3.5A2.4 2.4 0 0 1 14.3 6.9L8.2 13A1 1 0 0 1 6.8 11.6L12 6.4", 1.8), "mail-attachment")
g("obalka", [R(1.8, 3.6, 16.4, 12.8, 3), M(S("M4.4 7L8.8 10.4Q10 11.3 11.2 10.4L15.6 7", 1.9))], "mail-unread mail-message-new emblem-mail")
g("obalka_otv", [S("M2.8 8.2L8.8 3.8Q10 3 11.2 3.8L17.2 8.2V14Q17.2 16.8 14.4 16.8H5.6Q2.8 16.8 2.8 14Z"), S("M3.4 8.8L8.8 12.2Q10 12.9 11.2 12.2L16.6 8.8")], "mail-read")
g("odpovedat", S("M7.6 4L3.2 8.4L7.6 12.8M3.6 8.4H11Q16.8 8.4 16.8 15.6"), "mail-reply-sender mail-replied")
g("poslat_dalej", X(S("M7.6 4L3.2 8.4L7.6 12.8M3.6 8.4H11Q16.8 8.4 16.8 15.6")), "mail-forward")
g("bublina", bubl, "chat-message-new message-indicator user-available-chat")
g("volat", F("M4.6 2.4Q6 1.4 7 2.8L8.8 5.4Q9.6 6.7 8.4 7.8L7.3 8.8Q8.6 11.3 11.2 12.7L12.2 11.6Q13.3 10.4 14.6 11.2L17.2 13Q18.6 14 17.6 15.4Q15.4 18.6 11.6 17.2C7 15.4 4.6 13 2.8 8.4Q1.4 4.6 4.6 2.4Z"), "call-start call-incoming call-outgoing")
g("zlozit", F("M2.2 13.4Q1 12.4 2 11.1Q5 7.4 10 7.4Q15 7.4 18 11.1Q19 12.4 17.8 13.4L16.4 14.4Q15.2 15.2 14.3 14L13.2 12.6Q12.8 11.9 13 11.1Q10 10 7 11.1Q7.2 11.9 6.8 12.6L5.7 14Q4.8 15.2 3.6 14.4Z"), "call-stop call-missed")
g("otocit_p", [S("M16.2 11.4A6.4 6.4 0 1 1 12 5.2"), F("M11.6 1.6L16.4 5.4L11.6 9.2Z")], "object-rotate-right")
g("otocit_l", X(S("M16.2 11.4A6.4 6.4 0 1 1 12 5.2"), F("M11.6 1.6L16.4 5.4L11.6 9.2Z")), "object-rotate-left")
g("zrkadlo_h", [S("M10 2.6V17.4", 1.6), F("M8 5.2V14.8L2 14.8ZM12 5.2V14.8L18 14.8Z")], "object-flip-horizontal")
g("zrkadlo_v", T((0, 1, 1, 0, 0, 0), S("M10 2.6V17.4", 1.6), F("M8 5.2V14.8L2 14.8ZM12 5.2V14.8L18 14.8Z")), "object-flip-vertical")
g("vlozit_obr", [*obraz[:0], B(2.6, 3.4, 14.8, 13.2, 3), D(7, 7.8, 1.6), S("M3.6 14.6L8.8 10L11.6 12.6L13.4 11L16.6 14")], "insert-image image-x-generic folder-pictures preferences-desktop-wallpaper org.gnome.Settings-background org.gnome.Loupe image-loading")
g("text_tucne", S("M5.6 3.4H10.8A3.2 3.2 0 0 1 10.8 9.8H5.6ZM5.6 9.8H11.8A3.4 3.4 0 0 1 11.8 16.6H5.6Z", 2.4), "format-text-bold")
g("text_kurziva", S("M8.4 3.4H14.4M5.6 16.6H11.6M11.6 3.4L8.4 16.6"), "format-text-italic")
g("text_podciar", S("M5.4 2.8V8.4A4.6 4.6 0 0 0 14.6 8.4V2.8M4.4 17.2H15.6"), "format-text-underline")
g("pismo", F("M8.6 3.2H11.4L17 16.8H13.9L12.8 13.8H7.2L6.1 16.8H3ZM8.2 11.2H11.8L10 6.4Z"), "font-x-generic font-select preferences-desktop-font insert-text org.gnome.font-viewer")
# ---------------------------------------------------------------- prehrávanie
troj = F("M4.8 4.6Q4.8 2 7 3.3L16 8.6Q18 10 16 11.4L7 16.7Q4.8 18 4.8 15.4Z")
g("hraj", troj, "media-playback-start")
g("pauza", [R(4, 2.8, 4.6, 14.4, 2), R(11.4, 2.8, 4.6, 14.4, 2)], "media-playback-pause")
g("stop", R(3.4, 3.4, 13.2, 13.2, 3.2), "media-playback-stop")
g("nahravaj", D(10, 10, 6.8), "media-record")
dals = [F("M2.6 5.2Q2.6 2.8 4.6 4L12.2 8.7Q14 10 12.2 11.3L4.6 16Q2.6 17.2 2.6 14.8Z"), R(14.4, 3.2, 3, 13.6, 1.5)]
g("dalsia", dals, "media-skip-forward"); g("predosla", X(*dals), "media-skip-backward")
dva = [F("M1.8 5.8Q1.8 3.6 3.6 4.8L9.4 9Q10.6 10 9.4 11L3.6 15.2Q1.8 16.4 1.8 14.2Z"), F("M10.2 5.8Q10.2 3.6 12 4.8L17.8 9Q19 10 17.8 11L12 15.2Q10.2 16.4 10.2 14.2Z")]
g("vpred2", dva, "media-seek-forward"); g("vzad2", X(*dva), "media-seek-backward")
g("vysun", [F("M8.4 3.2Q10 1.4 11.6 3.2L16.8 9.4Q18.2 11.6 15.6 11.6H4.4Q1.8 11.6 3.2 9.4Z"), R(2.6, 14, 14.8, 3.2, 1.6)], "media-eject")
g("zamiesat", S("M2.6 5.2H4.6Q6.8 5.2 8 7L12 13Q13.2 14.8 15.4 14.8H17M2.6 14.8H4.6Q6.8 14.8 8 13M12 7Q13.2 5.2 15.4 5.2H17M14.8 2.8L17.2 5.2L14.8 7.6M14.8 12.4L17.2 14.8L14.8 17.2", 1.9), "media-playlist-shuffle")
opak = S("M3.6 9V8.2Q3.6 5 6.8 5H16M13.4 2.4L16.2 5L13.4 7.6M16.4 11V11.8Q16.4 15 13.2 15H4M6.6 12.4L3.8 15L6.6 17.6", 1.9)
g("opakuj", opak, "media-playlist-repeat"); g("opakuj1", [opak, S("M10.4 11.6V8.4L9.4 9", 1.7)], "media-playlist-repeat-song")
g("postupne", S("M3 5H17M3 10H17M3 15H17M14.4 12.4L17 15L14.4 17.6", 1.9), "media-playlist-consecutive")
g("titulky", [R(1.8, 3.4, 16.4, 13.2, 3), M(S("M5 9.4H9M12 9.4H15M5 13H7M10 13H15", 1.8))], "media-view-subtitles")
# ---------------------------------------------------------------- smery
vl = S("M12.8 3.6L6.4 10L12.8 16.4"); g("vlavo", vl, "go-previous carousel-arrow-previous"); g("vpravo", X(vl), "go-next carousel-arrow-next")
hr = S("M3.6 13L10 6.6L16.4 13"); g("hore", hr, "go-up"); g("dole", Y(hr), "go-down")
ph = S("M5.4 12.2L10 7.6L14.6 12.2"); g("pan_hore", ph, "pan-up group-collapse"); g("pan_dole", Y(ph), "pan-down notification-expand")
pv = S("M7.8 5.4L12.4 10L7.8 14.6"); g("pan_vpravo", pv, "pan-end"); g("pan_vlavo", X(pv), "pan-start")
g("navrch", [S("M10 17V6.8M4.8 11.6L10 6.4L15.2 11.6M3.6 2.8H16.4")], "go-top"); g("naspodok", Y(S("M10 17V6.8M4.8 11.6L10 6.4L15.2 11.6M3.6 2.8H16.4")), "go-bottom")
g("na_zaciatok", S("M15.4 4L9.4 10L15.4 16M4.6 4V16"), "go-first"); g("na_koniec", X(S("M15.4 4L9.4 10L15.4 16M4.6 4V16")), "go-last")
g("domov", [F("M8.6 2.4Q10 1.2 11.4 2.4L17.2 7.6Q18 8.3 18 9.4V15.4Q18 18 15.4 18H12.6V13.4Q12.6 11.8 10 11.8Q7.4 11.8 7.4 13.4V18H4.6Q2 18 2 15.4V9.4Q2 8.3 2.8 7.6Z")], "go-home user-home")
# ---------------------------------------------------------------- systém
g("vypnut", S("M10 2.6V9.4M5.4 4.9a6.9 6.9 0 1 0 9.2 0"), "system-shutdown")
g("odhlasit", S("M8 3.2H6Q3.2 3.2 3.2 6V14Q3.2 16.8 6 16.8H8M8.6 10H16.8M13 6L17 10L13 14"), "system-log-out application-exit")
g("prepnut", [K(.78, -.6, .6, *osobaT), S("M14 4H17.8M15.8 1.9L18 4L15.8 6.1", 1.9)], "system-switch-user")
g("zamok", [*zam, S("M6.4 8.6V6.4a3.6 3.6 0 0 1 7.2 0V8.6")], "system-lock-screen changes-prevent channel-secure emblem-readonly rotation-locked network-wireless-encrypted preferences-desktop-screensaver")
g("odomknute", [*zam, S("M6.4 8.6V6a3.6 3.6 0 0 1 6.9-1.4")], "changes-allow channel-insecure rotation-allowed")
g("kluc", [D(6.4, 10, 4.6), M(D(5.6, 10, 1.6)), S("M10 10H17M13.4 10V13.4M16.8 10V13"),], "dialog-password auth-smartcard org.gnome.Settings-passwords network-vpn-key")
g("stit", stit, "security-high security-medium org.gnome.Settings-device-security"); g("stit_ok", [stit, M(S("M6.8 10L9.2 12.4L13.4 7.6", 2))], "security-high-ok")
g("stit_pozor", [stit, M(S("M10 6V10.4", 2.1), D(10, 13.6, 1.3))], "security-low")
g("vpn", [stit, M(D(10, 8.4, 2), S("M10 9V12.6", 1.9))], "network-vpn"); g("vpn_nie", nie(stit), "network-vpn-disabled network-vpn-disconnected"); g("vpn_caka", [Z(stit)], "network-vpn-acquiring network-vpn-no-route")
g("osoba", osobaT, "avatar-default user-info contact-new user-available auth-face-old")
g("osoby", [K(.8, -1, 2.6, *osobaT), M(K(.8, 5, 2.6, D(10, 6, 5.6), F("M.6 16.4C.6 12 4.8 9.4 10 9.4C15 9.4 19 12 19 16.4V20H.6Z"))), K(.8, 5, 2.6, *osobaT)] if 0 else [D(7, 6.4, 3.5), F("M1.4 15.6C1.4 12.4 3.8 11 7 11C10.2 11 12.6 12.4 12.6 15.6Q12.6 17.2 11 17.2H3Q1.4 17.2 1.4 15.6Z"), F("M12.2 9.7A3.5 3.5 0 1 0 12.2 3.1Q13.2 4.6 13.2 6.4Q13.2 8.2 12.2 9.7ZM14.4 17.2H16.9Q18.5 17.2 18.5 15.6C18.5 12.7 16.6 11.2 13.4 11Q15 12.8 15 15.6Q15 16.6 14.4 17.2Z")], "system-users preferences-system-parental-controls emoji-people org.gnome.Settings-users x-office-address-book")
g("info", [telo_info, M(D(10, 6, 1.4), S("M10 9.6V14", 2.2))], "dialog-information help-about preferences-system-details org.gnome.Settings-about")
g("otaznik", [telo_info, M(S("M7.5 7.8Q7.6 5.4 10 5.4Q12.5 5.4 12.5 7.6Q12.5 9 11 9.9Q10 10.5 10 11.4", 2), D(10, 14.4, 1.3))], "dialog-question system-help help-browser help-contents help-faq org.gnome.Yelp")
g("vystraha", [trojuh, M(S("M10 6.4V10.4", 2.2), D(10, 13.8, 1.35))], "dialog-warning software-update-urgent emblem-important task-past-due weather-severe-alert mail-mark-important")
g("chyba", [telo_info, M(S("M10 5.6V10.6", 2.2), D(10, 14.1, 1.35))], "dialog-error computer-fail network-error")
g("nedostupne", [O(10, 10, 7.2), S("M5 5L15 15")], "action-unavailable emblem-unreadable microphone-blocked")
g("nastavenia", ozub, "emblem-system applications-system cog-wheel system-run application-x-sharedlib org.gnome.Settings preferences-system-devices application-x-firmware")
g("zvoncek", zvon, "preferences-system-notifications alarm appointment-soon org.gnome.Settings-notifications"); g("zvoncek_nie", nie(zvon), "notifications-disabled no-notifications")
g("aktualizacia", [O(10, 10, 7.2), S("M10 13.8V6.6M6.8 9.6L10 6.4L13.2 9.6", 2)], "software-update-available")
g("instalovat", krabica, "system-software-install package-x-generic org.gnome.Software")
g("schranka_app", puzz, "application-x-addon org.gnome.Extensions extensions")
g("poloha", pinT, "mark-location find-location location-services-active"); g("poloha_nie", nie(*pinT), "location-services-disabled")
g("obrazovka_zdiel", [*monitor, S("M10 10.8V6M7.8 7.8L10 5.6L12.2 7.8", 1.8)], "screen-shared preferences-desktop-remote-desktop org.gnome.Settings-remote-desktop display-projector")
g("srdce", F("M10 17.6C4.6 13.8 1.8 11 1.8 7.4C1.8 4.6 3.9 2.6 6.3 2.6C7.9 2.6 9.2 3.4 10 4.8C10.8 3.4 12.1 2.6 13.7 2.6C16.1 2.6 18.2 4.6 18.2 7.4C18.2 11 15.4 13.8 10 17.6Z"), "emote-love org.gnome.Settings-wellbeing emblem-love")
g("logo", K(.17, 1.5, 1.4, F(LEAF_L), F(LEAF_R)), "start-here yuto yuto-logo distributor-logo")
g("ty", K(.17, 1.5, 1.4, Z(F(LEAF_R)), F(LEAF_L)), "yuto-ty"); g("on", K(.17, 1.5, 1.4, Z(F(LEAF_L)), F(LEAF_R)), "yuto-on")
# ---------------------------------------------------------------- zariadenia
g("klavesnica", klav, "input-keyboard preferences-desktop-keyboard preferences-desktop-keyboard-shortcuts org.gnome.Settings-keyboard")
g("mys", [B(5.2, 2.6, 9.6, 14.8, 4.8), S("M10 6V8.4")], "input-mouse org.gnome.Settings-mouse")
g("touchpad", [B(2.6, 3.4, 14.8, 13.2, 3), S("M3 12.2H17M10 12.4V16.4", 1.8)], "input-touchpad"); g("touchpad_nie", nie(B(2.6, 3.4, 14.8, 13.2, 3), S("M3 12.2H17M10 12.4V16.4", 1.8)), "touchpad-disabled touch-disabled")
g("tablet_pero", [B(2.6, 5, 14.8, 11.6, 3), S("M6 13L14.6 4.2", 2)], "input-tablet org.gnome.Settings-wacom")
g("ovladac", gamep, "input-gaming applications-games")
g("sluchadla", slucha, "audio-headphones"); g("suprava", [*slucha, S("M15.8 17.4Q15.4 18 12 18", 1.6)], "audio-headset")
g("reproduktor", [R(4, 1.8, 12, 16.4, 3.2), M(D(10, 12.2, 3.6), D(10, 5.4, 1.4)), D(10, 12.2, 1.7)], "audio-speakers audio-card")
g("mikrofon", mikro, "audio-input-microphone microphone-sensitivity-high org.gnome.SoundRecorder"); g("mikrofon_nie", nie(*mikro), "microphone-disabled microphone-sensitivity-muted microphone-hardware-disabled")
g("mikrofon_malo", [Z(R(6.8, 1.8, 6.4, 10.2, 3.2)), T(I0, R(6.8, 8, 6.4, 4, 2)), mikro[1]], "microphone-sensitivity-low"); g("mikrofon_stred", [Z(R(6.8, 1.8, 6.4, 10.2, 3.2)), R(6.8, 5.2, 6.4, 6.8, 2.6), mikro[1]], "microphone-sensitivity-medium")
g("webkamera", [O(10, 8.2, 5.6), D(10, 8.2, 2.3), S("M5.8 17.4H14.2")], "camera-web"); g("kamera_nie", nie(O(10, 8.2, 5.6), D(10, 8.2, 2.3), S("M5.8 17.4H14.2")), "camera-disabled camera-hardware-disabled")
g("fotoaparat", fotak, "camera-photo org.gnome.Snapshot applets-screenshooter screenshooter camera-switch"); g("kamera", [R(1.6, 4.4, 11.6, 11.2, 3), F("M14.4 8.4L17 6.4Q18.6 5.4 18.6 7.2V12.8Q18.6 14.6 17 13.6L14.4 11.6Z")], "camera-video")
g("skener", [S("M3 9.6L15.6 3.6"), R(1.8, 10.4, 16.4, 6.6, 2.2), M(S("M5 13.7H11", 1.7))], "scanner org.gnome.SimpleScan simple-scan")
g("mobil", [B(5, 2.6, 10, 14.8, 2.8), S("M8.8 14H11.2", 1.8)], "phone phone-apple-iphone pda multimedia-player"); g("tablet", [B(3.4, 2.6, 13.2, 14.8, 2.8), S("M8.6 14.2H11.4", 1.8)], "tablet ebook-reader")
g("pocitac", monitor, "computer video-display video-single-display preferences-desktop-display tv org.gnome.Settings-display shell-display-external-only"); g("notebook", notebook, "computer-laptop shell-display-built-in-only")
g("obrazovky", [B(2.6, 2.8, 9.6, 7.2, 2.2), M(R(6.4, 7, 13, 10.6, 3)), B(8, 8.6, 9.4, 7.4, 2.2)], "video-joined-displays shell-display-extend-all"); g("zrkadlenie", [B(2.6, 2.8, 10.4, 7.8, 2.2), S("M6.8 13.6V14.4Q6.8 17.2 9.6 17.2H14.6Q17.4 17.2 17.4 14.4V10.4Q17.4 7.8 15.6 7.6")], "shell-display-mirror view-mirror")
g("disk", diskT, "drive-harddisk drive-harddisk-system drive-multidisk drive-harddisk-solidstate drive-harddisk-usb drive-harddisk-ieee1394 org.gnome.DiskUtility")
g("usb", [R(4, 7.4, 12, 10.8, 3), B(6.6, 2.8, 6.8, 6, 1.4)], "drive-removable-media media-removable media-zip"); g("opticke", [O(10, 10, 7.2), O(10, 10, 1.9, 1.8)], "drive-optical media-optical media-optical-cd media-optical-dvd media-optical-bd media-optical-cd-audio")
g("karta_sd", [F("M4 4.4Q4 1.8 6.6 1.8H11.4Q12.4 1.8 13.2 2.6L15.2 4.6Q16 5.4 16 6.4V15.6Q16 18.2 13.4 18.2H6.6Q4 18.2 4 15.6Z"), M(S("M7.2 4.8V6.6M10 4.8V6.6M12.8 5.6V6.6", 1.5))], "media-flash media-floppy auth-sim")
g("kablova", strom, "network-wired network-workgroup preferences-system-network org.gnome.Settings-network network-transmit-receive"); g("kablova_nie", nie(*strom), "network-wired-disconnected network-offline"); g("kablova_caka", [Z(*strom)], "network-wired-acquiring network-idle"); g("kablova_bez", odznak(strom, *_vykr), "network-wired-no-route network-no-route")
g("server", [R(1.8, 2.8, 16.4, 6.4, 2.2), R(1.8, 10.8, 16.4, 6.4, 2.2), M(D(5.2, 6, 1.2), D(5.2, 14, 1.2), S("M10.6 6H14.8M10.6 14H14.8", 1.6))], "network-server folder-remote")
g("bluetooth", S("M5.2 6.2L14.8 13.8L10 18V2L14.8 6.2L5.2 13.8", 1.9), "bluetooth bluetooth-active org.gnome.Settings-bluetooth"); g("bluetooth_nie", nie(S("M5.2 6.2L14.8 13.8L10 18V2L14.8 6.2L5.2 13.8", 1.9)), "bluetooth-disabled bluetooth-disconnected bluetooth-hardware-disabled"); g("bluetooth_caka", [Z(S("M5.2 6.2L14.8 13.8L10 18V2L14.8 6.2L5.2 13.8", 1.9))], "bluetooth-acquiring")
g("blesk", blesk, "thunderbolt ac-adapter org.gnome.Settings-thunderbolt")
# ---------------------------------------------------------------- stav
g("wifi", [wifi3, wifi2, wifi1], "network-wireless network-wireless-signal-excellent network-wireless-connected org.gnome.Settings-wifi"); g("wifi_dobre", [Z(wifi3), wifi2, wifi1], "network-wireless-signal-good network-wireless-signal-ok")
g("wifi_slabe", [Z(wifi3, wifi2), wifi1], "network-wireless-signal-weak"); g("wifi_nic", [Z(wifi3, wifi2, wifi1)], "network-wireless-signal-none network-wireless-acquiring")
g("wifi_nie", nie(wifi3, wifi2, wifi1), "network-wireless-offline network-wireless-disabled network-wireless-hardware-disabled"); g("wifi_bez", odznak([wifi3, wifi2, wifi1], *_vykr), "network-wireless-no-route")
g("hotspot", [D(10, 9, 2.2), S("M6.7 12.3a4.7 4.7 0 0 1 0-6.6M13.3 5.7a4.7 4.7 0 0 1 0 6.6M4 15a8.5 8.5 0 0 1 0-12M16 3a8.5 8.5 0 0 1 0 12M10 11V17.4", 1.9)], "network-wireless-hotspot")
for n, m in ((0, "none"), (1, "weak"), (2, "ok"), (3, "good"), (4, "excellent")): g(f"mobil_{n}", stlpce(n), f"network-cellular-signal-{m}" + (" network-cellular network-cellular-connected org.gnome.Settings-mobile-network" if n == 4 else ""))
g("mobil_nie", nie(*stlpce(4)), "network-cellular-disabled network-cellular-offline network-cellular-hardware-disabled")
lietadlo = F("M10 1.4Q11.7 1.4 11.7 4V7.2L17.8 11.2Q18.4 11.6 18.4 12.4V13Q18.4 14 17.4 13.7L11.7 12V15.1L13.6 16.4Q14.1 16.8 14.1 17.4Q14.1 18.6 13 18.3L10 17.4L7 18.3Q5.9 18.6 5.9 17.4Q5.9 16.8 6.4 16.4L8.3 15.1V12L2.6 13.7Q1.6 14 1.6 13V12.4Q1.6 11.6 2.2 11.2L8.3 7.2V4Q8.3 1.4 10 1.4Z")
g("lietadlo", lietadlo, "airplane-mode"); g("lietadlo_nie", nie(lietadlo), "airplane-mode-disabled")
g("hlasno", [repro, vlna1, vlna2], "audio-volume-high multimedia-volume-control org.gnome.Settings-sound"); g("stredne", [repro, vlna1, Z(vlna2)], "audio-volume-medium"); g("ticho", [repro, Z(vlna1, vlna2)], "audio-volume-low")
g("nemo", [repro, S("M13.6 7.8L18 12.2M18 7.8L13.6 12.2", 2)], "audio-volume-muted"); g("prilis", [repro, vlna1, vlna2], "audio-volume-overamplified")
for i in range(0, 101, 10):
    g(f"bat_{i}", bateria(i / 100), f"battery-level-{i}" + {100: " battery-full battery battery-full-charged", 60: " battery-good", 20: " battery-low", 0: " battery-empty", 10: " battery-caution"}.get(i, ""))
    g(f"bat_{i}_n", bateria(i / 100, True), f"battery-level-{i}-charging battery-level-{i}-plugged-in" + {100: " battery-level-100-charged battery-full-charging", 60: " battery-good-charging", 20: " battery-low-charging", 0: " battery-empty-charging", 10: " battery-caution-charging"}.get(i, ""))
g("bat_nie", nie(*obal_b), "battery-missing"); g("bat_akcia", bateria(1), "battery-action uninterruptible-power-supply org.gnome.Settings-power gnome-power-manager")
g("jas", [O(10, 10, 3.6), S("M10 2.6V3M10 17V17.4M2.6 10H3M17 10H17.4M4.8 4.8L5.1 5.1M14.9 14.9L15.2 15.2M15.2 4.8L14.9 5.1M5.1 14.9L4.8 15.2", 2)], "display-brightness"); g("jas_klav", [*[S("M10 3V4.4M4.6 5.4L5.6 6.4M15.4 5.4L14.4 6.4", 1.9)], F("M5.6 12A4.4 4.4 0 0 1 14.4 12Z"), S("M3 16.4H17")], "keyboard-brightness")
g("den", slnko, "weather-clear daytime-sunrise yuto-den"); g("noc", mesiac, "weather-clear-night daytime-sunset yuto-noc"); g("nocne", [mesiac], "night-light"); g("nocne_nie", nie(mesiac), "night-light-disabled")
g("polkruh", [O(10, 10, 7.2), F("M10 2.8A7.2 7.2 0 0 1 10 17.2Z")], "dark-mode preferences-desktop-appearance org.gnome.Settings-appearance weather-half")
g("vykon", [S("M3.4 14.6A7.6 7.6 0 1 1 16.6 14.6"), S("M10 11L13.6 7.4"), D(10, 11.2, 2)], "power-profile-performance org.gnome.SystemMonitor utilities-system-monitor"); g("vyvazene", [S("M3.4 14.6A7.6 7.6 0 1 1 16.6 14.6"), S("M10 11V6.4"), D(10, 11.2, 2)], "power-profile-balanced"); g("uspora", listok, "power-profile-power-saver")
g("bodka", D(10, 10, 4), "ornament-dot-checked user-status-pending")
g("obrazok_chyba", nie(*obraz), "image-missing"); g("koliesko", hodin, "task-due appointment-missed")
g("oblak", K(1, 0, -1.4, oblak), "weather-overcast org.gnome.Settings-online-accounts"); g("oblak_den", [K(.66, 6.4, -.6, *slnko), M(K(.86, -.2, 2.8, oblak, S(oblak[1], 3))), K(.86, -.2, 2.8, oblak)], "weather-few-clouds"); g("oblak_noc", [K(.6, 7.4, 0, mesiac), M(K(.86, -.2, 2.8, oblak, S(oblak[1], 3))), K(.86, -.2, 2.8, oblak)], "weather-few-clouds-night")
g("dazd", [oblakH, S("M6.4 15.4L5.6 17.6M10.4 15.4L9.6 17.6M14.4 15.4L13.6 17.6", 1.9)], "weather-showers"); g("prehanky", [oblakH, S("M7.8 15.4L7 17.6M12.8 15.4L12 17.6", 1.9)], "weather-showers-scattered"); g("sneh", [oblakH, D(5.8, 16.6, 1.3), D(10, 17.2, 1.3), D(14.2, 16.6, 1.3)], "weather-snow")
g("burka", [oblakH, M(K(.62, 4, 7.4, blesk, S(blesk[1], 3))), K(.62, 4, 7.4, blesk)], "weather-storm"); g("hmla", S("M4 5H16M2.6 10H12M15 10H17.4M5 15H16"), "weather-fog"); g("vietor", S("M2.6 8H12.4A2.5 2.5 0 1 0 10 5M2.6 12H15.2A2.4 2.4 0 1 1 12.8 14.6"), "weather-windy weather-tornado")
# ---------------------------------------------------------------- miesta
fold = lambda *k: [priec, M(*k)]
g("priecinok", priec, "folder inode-directory system-file-manager org.gnome.Nautilus org.gnome.Files"); g("pr_dok", menovka(S("M7 11.4H13M7 14.6H11", 1.7)), "folder-documents x-office-document text-x-generic org.gnome.Papers document-print-preview")
g("pr_hudba", nota, "folder-music audio-x-generic org.gnome.Decibels"); g("pr_video", [*film, M(F("M8.2 7.4Q8.2 6.6 9 7L12.4 9.4Q13 10 12.4 10.6L9 13Q8.2 13.4 8.2 12.6Z"))], "folder-videos video-x-generic applications-multimedia org.gnome.Showtime")
g("pr_sablony", [B(3, 3, 14, 14, 3), S("M3.4 8H16.6M8.6 8.2V16.6", 1.9)], "folder-templates view-paged"); g("pr_projekty", fold(K(.09, 5.6, 6.2, F(LEAF_L), F(LEAF_R))), "folder-projects yuto-projekt")
g("pr_novy", fold(S("M10 8.2V13.8M7.2 11H12.8", 1.9)), "folder-new"); g("plocha", plochaT, "user-desktop"); g("kos", [kosT, S("M3 4.8H17M7.6 4.4V3.6Q7.6 2.6 8.6 2.6H11.4Q12.4 2.6 12.4 3.6V4.4", 1.9)], "user-trash edit-delete"); g("kos_plny", [kosT, S("M3 4.8H17M7.6 4.4V3.6Q7.6 2.6 8.6 2.6H11.4Q12.4 2.6 12.4 3.6V4.4", 1.9), M(S("M8 10V14.6M12 10V14.6", 1.6))], "user-trash-full")
# ---------------------------------------------------------------- kategórie, typy, nastavenia
g("terminal", [B(2.6, 3.4, 14.8, 13.2, 3), S("M6 7.6L8.6 10L6 12.4M10.8 12.8H13.8", 1.9)], "utilities-terminal application-x-executable text-x-script os.yuto.Terminal org.gnome.Ptyxis"); g("glob", zemeg, "web-browser preferences-desktop-locale emoji-flags org.gnome.Settings-region text-html applications-internet goa-panel")
g("paleta", paleta, "applications-graphics preferences-color color-select org.gnome.Settings-color x-office-drawing"); g("banka", [S("M7.2 2.8H12.8M8.4 3V7.6L4 14.4Q2.8 17.2 5.8 17.2H14.2Q17.2 17.2 16 14.4L11.6 7.6V3"), F("M6.4 12.6H13.6L15.6 15.6Q15.8 17 14.2 17H5.8Q4.2 17 4.4 15.6Z")], "applications-science"); g("kluc_m", [F("M17.4 5.6Q18.6 9 16.2 11.2Q13.8 13.4 10.8 12.2L6.4 16.8Q4.8 18.4 3.2 16.8Q1.6 15.2 3.2 13.6L7.8 9.2Q6.6 6.2 8.8 3.8Q11 1.4 14.4 2.6L11.6 5.6L12 8L14.4 8.4Z")], "applications-engineering applications-utilities preferences-system-old")
g("pristupnost", [D(10, 3.8, 2.2), S("M3.4 7.4Q10 9.4 16.6 7.4M10 8.6V11.8M10 11.6L6.8 17.2M10 11.6L13.2 17.2", 2)], "preferences-desktop-accessibility org.gnome.Settings-accessibility"); g("okna", [B(2.6, 2.6, 9.6, 8.4, 2.2), M(R(6, 6.4, 14, 14, 3)), B(7.8, 8.4, 9.6, 9, 2.2)], "preferences-desktop-multitasking focus-windows shell-focus-windows org.gnome.Settings-multitasking view-dual")
g("kalendar", kal, "x-office-calendar org.gnome.Calendar office-calendar"); g("kalk", [R(3.4, 1.8, 13.2, 16.4, 3), M(R(5.8, 4.2, 8.4, 3.4, 1), *[D(x, y, 1.1) for x in (7, 10, 13) for y in (11, 14.6)])], "accessories-calculator org.gnome.Calculator"); g("certifikat", [D(10, 7.4, 5.6), M(D(10, 7.4, 2.2)), F("M6.4 12.6L5.2 18.4L10 16.2L14.8 18.4L13.6 12.6Q10 14.6 6.4 12.6Z")], "application-certificate"); g("tabulka", [B(2.6, 3.4, 14.8, 13.2, 3), S("M3 8H17M3 12.2H17M8 3.6V16.4", 1.8)], "x-office-spreadsheet"); g("prezentacia", [B(2.6, 3, 14.8, 10.2, 2.4), S("M7 17.4L10 13.6L13 17.4", 1.9), S("M6.4 10V9M10 10V6.6M13.6 10V7.8", 1.8)], "x-office-presentation"); g("rss", [D(5, 15, 2), S("M3.4 9A7.6 7.6 0 0 1 11 16.6M3.4 3.6A13 13 0 0 1 16.4 16.6")], "application-rss+xml")
g("znaky", [O(10, 10, 7.2), D(7.4, 8.4, 1.2), D(12.6, 8.4, 1.2), S("M6.8 12.2Q10 15 13.2 12.2", 1.8)], "accessories-character-map face-smile emoji-body org.gnome.Characters"); g("kniha", [S("M10 5.2Q7.6 3.4 3 3.6V15Q7.6 14.8 10 16.6Q12.4 14.8 17 15V3.6Q12.4 3.4 10 5.2Z", 1.9), S("M10 5.6V16", 1.9)], "accessories-dictionary view-continuous")
g("dennik", [R(3.4, 1.8, 13.2, 16.4, 3), M(S("M7.4 6H13M7.4 9.6H13", 1.7))], "yuto-dennik"); g("navrat", [S("M4.3 6.6A6.9 6.9 0 1 1 3.1 10.9"), F("M1.8 3Q1.8 1.9 2.6 2.7L8.4 8.5Q9.2 9.3 8 9.3H3.2Q1.8 9.3 1.8 7.9Z")], "yuto-navrat"); g("zadanie", [bubl, M(S("M6 6.6V10.2", 1.9), S("M9.2 6.8H14M9.2 10H12.4", 1.7))], "yuto-zadanie"); g("projekt_plus", S("M10 3.4V16.6M3.4 10H16.6"), "yuto-novy")

KDE = {"actions": "edit zoom list window go media document mail view object format insert system-shutdown system-reboot system-lock system-log system-switch system-run system-search process send call tab star non semi open content chat contact appointment value bookmark folder-new application-exit selection color font mark find help-about".split()}
if __name__ == "__main__":
    import sys; print(len(G), "kresieb,", sum(len(v[1]) for v in G.values()), "mien")
