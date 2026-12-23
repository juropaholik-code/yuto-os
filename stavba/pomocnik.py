#!/usr/bin/python3
"""Z pomocnik.md spraví stránky aplikácie Pomocník (formát Mallard) a dá im vzhľad systému.

  pomocnik.py JAZYK pomocnik.md PRIEČINOK [ŠABLÓNA.xsl farby.json]
"""
import json, re, sys
from pathlib import Path
from xml.sax.saxutils import escape

def veta(t):
    """riadkové značky: **okno**, `príkaz`, [Kláves]+[Kláves], [[stránka]], [[stránka|text]], [text](adresa)"""
    t = escape(t)
    t = re.sub(r"\[\[([\w-]+)\|([^\]]+)\]\]", r'<link xref="\1">\2</link>', t); t = re.sub(r"\[\[([\w-]+)\]\]", r'<link xref="\1"/>', t)
    t = re.sub(r"\[([^\]\[]+)\]\((https://[^)]+)\)", r'<link href="\2">\1</link>', t)
    t = re.sub(r"\[([^\]\[]+)\](?:\+\[([^\]\[]+)\])*", lambda m: (lambda k: f"<keyseq>{''.join(f'<key>{x}</key>' for x in k)}</keyseq>" if len(k) > 1 else f"<key>{k[0]}</key>")(re.findall(r"\[([^\]\[]+)\]", m[0])), t)
    return re.sub(r"`([^`]+)`", r"<cmd>\1</cmd>", re.sub(r"\*\*([^*]+)\*\*", r"<gui>\1</gui>", t))

def blok(r):
    if all(x.startswith("- ") for x in r): return "<list>" + "".join(f"<item><p>{veta(x[2:])}</p></item>" for x in r) + "</list>"
    if all(re.match(r"\d\. ", x) for x in r): return "<steps>" + "".join(f"<item><p>{veta(x[3:])}</p></item>" for x in r) + "</steps>"
    if all(x.startswith("|") for x in r): return '<table>' + "".join("<tr>" + "".join(f"<td><p>{veta(b.strip())}</p></td>" for b in x.strip("|").split("|")) + "</tr>" for x in r) + "</table>"
    return f"<p>{veta(' '.join(r))}</p>"

def stranky(text, jazyk="sk"):
    """{označenie: Mallard}"""
    von = {}
    for s in re.split(r"^# ", text, flags=re.M)[1:]:
        hlava, _, telo = s.partition("\n"); oz, _, nazov = hlava.partition(" · "); skupina = popis = ""; casti, r = [], []; oddiely = ""
        for x in telo.split("\n") + [""]:
            if x.startswith("@ "): skupina = x[2:].strip()
            elif x.startswith("> "): popis = x[2:].strip()
            elif x.startswith("== "): a, _, b = x[3:].partition(" · "); oddiely += f'<section id="{a}"><title>{escape(b)}</title></section>\n'
            elif x.strip(): r.append(x)
            elif r: casti.append(blok(r)); r = []
        # poradie stránok v zozname je také ako v súbore, nie podľa abecedy
        von[oz] = (f'<?xml version="1.0" encoding="utf-8"?>\n<page xmlns="http://projectmallard.org/1.0/" type="{"guide" if oz == "index" else "topic"}" id="{oz}" xml:lang="{jazyk}">\n<info>'
                   + (f'<link type="guide" xref="index#{skupina}"/>' if skupina else "") + f'<title type="sort">{len(von):02d}</title><desc>{veta(popis)}</desc></info>\n<title>{escape(nazov)}</title>\n' + "\n".join(casti) + "\n" + oddiely + "</page>\n")
    return von

def vzhlad(xsl, farby, css):
    """pridá štýl na koniec šablóny: čo je v nej naposledy, platí. Pomocník jej hovorí len farbu pozadia, z nej je jasné, či je deň"""
    if "YUTO OS" in xsl: return xsl
    text = lambda t: f"<xsl:text>{escape(t)}</xsl:text>"; sada = lambda f: text(":root { " + " ".join(f"--{k}: {v};" for k, v in f.items()) + " }\n")
    pridaj = f"""<xsl:choose><xsl:when test="translate(substring($color.bg, 2, 1), '01234567', '') = ''">{sada(farby["noc"])}</xsl:when><xsl:otherwise>{sada(farby["den"])}</xsl:otherwise></xsl:choose>{text(css)}"""
    von, n = re.subn(r'(<xsl:template name="html\.css\.custom">.*?)(</xsl:template>)', lambda m: m[1] + pridaj + "\n" + m[2], xsl, flags=re.S); assert n == 1, "šablóna Pomocníka sa zmenila"
    return von

if __name__ == "__main__":
    jazyk, zdroj, ciel, *sablona = sys.argv[1:]; ciel = Path(ciel); ciel.mkdir(parents=True, exist_ok=True); s = stranky(Path(zdroj).read_text(encoding="utf-8"), jazyk)
    for f in ciel.glob("*.page"): f.unlink()
    for k, v in s.items(): (ciel / f"{k}.page").write_text(v, encoding="utf-8")
    if sablona: x, farby = map(Path, sablona); x.write_text(vzhlad(x.read_text(encoding="utf-8"), json.loads(farby.read_text()), Path(__file__).with_suffix(".css").read_text(encoding="utf-8")), encoding="utf-8")
    print(f"pomocník: {len(s)} stránok ({jazyk})")
