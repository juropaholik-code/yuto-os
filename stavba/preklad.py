#!/usr/bin/python3
"""Doplní slovenčinu, ktorá Fedore chýba.

Každý súbor preklad/MENO.po patrí do katalógu /usr/share/locale/sk/LC_MESSAGES/MENO.mo. Pridá sa len veta, ktorá tam ešte
nie je: keď ju Fedora preloží sama, platí jej preklad. Zjavné chyby v ňom opravujú súbory v priečinku opravy.

Žiadosti o heslo majú text v pravidlách /usr/share/polkit-1/actions a slovenčina patrí rovno k nim: z preklad/polkit.po,
alebo z katalógu, na ktorý sa pravidlo odvoláva. Polkit v ňom totiž hľadá skôr, než si nastaví jazyk, a nenájde nič.

  preklad.py PRIEČINOK [KOREŇ]
"""
import functools, gettext, re, struct, sys
from pathlib import Path
from xml.sax.saxutils import escape, unescape

SK = "usr/share/locale/sk/LC_MESSAGES"
HLAVICKA = "Content-Type: text/plain; charset=UTF-8\nLanguage: sk\nPlural-Forms: nplurals=3; plural=(n==1) ? 0 : (n>=2 && n<=4) ? 1 : 2;\n"

def nacitaj_po(text):
    """zoznam (kľúč, preklady); kľúč je taký ako v .mo: kontext, veta a prípadne množné číslo"""
    von = []; e = {}; pole = None
    def koniec():
        if "msgid" in e and any(e.get(f"msgstr{i}") for i in ("", "[0]")):
            k = (e["msgctxt"] + "\4" if "msgctxt" in e else "") + e["msgid"]
            if "msgid_plural" in e: von.append((k + "\0" + e["msgid_plural"], [e.get(f"msgstr[{i}]", "") for i in range(3)]))
            else: von.append((k, [e["msgstr"]]))
        e.clear()
    for r in text.split("\n") + ['msgid ""']:
        r = r.strip()
        m = re.match(r'(msgctxt|msgid_plural|msgid|msgstr(?:\[\d\])?)\s+"(.*)"$', r)
        if m:
            if m[1] == "msgctxt" or m[1] == "msgid" and pole != "msgctxt": koniec()
            pole = m[1]; e[pole] = odskoc(m[2])
        elif r.startswith('"') and pole: e[pole] += odskoc(r[1:-1])
    return [(k, v) for k, v in von if k]

def odskoc(s): return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m[1], m[1]), s)

def nacitaj_mo(b):
    z = "<" if b[:4] == b"\xde\x12\x04\x95" else ">"; _, _, n, o, t = struct.unpack(z + "5I", b[:20]); r = {}
    for i in range(n):
        d, p = struct.unpack_from(z + "2I", b, o + 8 * i); e, q = struct.unpack_from(z + "2I", b, t + 8 * i); r[b[p:p + d]] = b[q:q + e]
    return r

def zapis_mo(kat):
    k = sorted(kat); n = len(k); p = 28 + 16 * n; a, c, telo = [], [], b""
    for zoz, texty in ((a, k), (c, [kat[x] for x in k])):
        for t in texty: zoz.append(struct.pack("<2I", len(t), p + len(telo))); telo += t + b"\0"
    return struct.pack("<7I", 0x950412DE, 0, n, 28, 28 + 8 * n, 0, 28 + 16 * n) + b"".join(a + c) + telo

def poradie(hlavicka):
    """na ktorom mieste má katalóg tvar pre jeden, dva až štyri a viac kusov; prekladatelia ho zapisujú rôzne"""
    m = re.search(r"plural=(.+?);", hlavicka); f = gettext.c2py(m[1]) if m else (lambda n: 0 if n == 1 else 1 if 2 <= n <= 4 else 2)
    return [f(1), f(2), f(5)]

def dopln(kat, vety, prepis=False):
    """pridá do katalógu vety, ktoré v ňom nie sú, pri oprave aj namiesto tých, ktoré tam sú; vráti počet zmien"""
    kat.setdefault(b"", HLAVICKA.encode()); je = {k.split(b"\0")[0] for k in kat}; n = 0; por = poradie(kat[b""].decode())
    for k, v in vety:
        kluc = k.encode()
        if kluc.split(b"\0")[0] in je and not prepis: continue
        if len(v) > 1:
            t = [""] * 3
            for i, x in zip(por, v): t[i] = x
            v = t
        n += kat.get(kluc) != (nove := "\0".join(v).encode()); kat[kluc] = nove
    return n

def pravidla(xml, vety, katalog=lambda meno: {}):
    """k žiadostiam o heslo bez slovenčiny pridá slovenskú; vráti nový text a počet"""
    vety = dict(vety); n = 0
    def akcia(m):
        nonlocal n
        a = m[0]
        if re.search(r"""<message[^>]*xml:lang=["']sk["']""", a): return a
        def sprava(s):
            nonlocal n
            v = unescape(re.sub(r"\s+", " ", s[3]).strip(), {"&apos;": "'", "&quot;": '"'}); d = re.search(r"""gettext-domain=["'](.+?)["']""", s[2])
            t = vety[v][0] if v in vety else katalog(d[1]).get(v) if d else None
            if not t: return s[0]
            n += 1; return f'{s[0]}{s[1]}<message xml:lang="sk">{escape(t)}</message>'
        return re.sub(r"(\n?[ \t]*)<message((?![^>]*xml:lang)[^>]*)>(.*?)</message>", sprava, a, count=1, flags=re.S)
    return re.sub(r"<action .*?</action>", akcia, xml, flags=re.S), n

def main(argv):
    odkial, koren = Path(argv[1]), Path(argv[2] if len(argv) > 2 else "/"); spolu = hesla = 0
    for f in sorted(odkial.glob("*.po")) + sorted(odkial.glob("opravy/*.po")):
        vety = nacitaj_po(f.read_text(encoding="utf-8")); assert vety, f"{f.name}: žiadne preklady"
        if f.stem == "polkit": continue
        c = koren / SK / (f.stem + ".mo"); kat = nacitaj_mo(c.read_bytes()) if c.exists() else {}
        n = dopln(kat, vety, f.parent.name == "opravy"); spolu += n
        if n: c.parent.mkdir(parents=True, exist_ok=True); c.write_bytes(zapis_mo(kat))
    @functools.cache
    def katalog(meno):
        c = koren / SK / (meno + ".mo"); return {k.decode(): v.decode() for k, v in nacitaj_mo(c.read_bytes()).items()} if c.exists() else {}
    vety = nacitaj_po((odkial / "polkit.po").read_text(encoding="utf-8"))
    for p in sorted((koren / "usr/share/polkit-1/actions").glob("*.policy")):
        x, n = pravidla(p.read_text(encoding="utf-8"), vety, katalog); hesla += n
        if n: p.write_text(x, encoding="utf-8")
    print(f"doplnená slovenčina: viet {spolu}, v žiadostiach o heslo {hesla}")

if __name__ == "__main__": main(sys.argv)
