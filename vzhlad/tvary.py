# YUTO OS: spoločná knižnica tvarov (farby, logo, dlaždica, ikony, priečinky, súbory, kurzory)
import math, re, itertools
C=dict(pur="#440075",pur2="#6A2FA8",lil="#B795F2",lil2="#E1D3F8",ink="#241033",clay="#CB6540",clay2="#A34A29",peach="#F6CDB8",
 paper="#FFFBF3",sand="#E9DEC9",sand2="#CFBF9F",moss="#6D8B4B",moss2="#4C6633",leaf="#BDD09A",och="#EDB54C",och2="#C98B2B",
 sky="#8DBEDD",sky2="#4D84AC",sky3="#D2E6F1",rose="#DB7F90",rose2="#A6485F",grey="#8C839D",grey2="#6B627C")
uid=itertools.count(1)

# ---------- logo ----------
LEAF_L="M54 96H46Q43 96 43 93C43 76 27 68 17 48C10 34 7.4 21 7.6 10.4Q7.7 7.6 10.4 8.2C32 13.4 57 41 57 74V93Q57 96 54 96Z"
LEAF_R="M46 96H54Q57 96 57 93C57 76 73 68 83 48C90 34 92.6 21 92.4 10.4Q92.3 7.6 89.6 8.2C68 13.4 43 41 43 74V93Q43 96 46 96Z"
def _split(p,t):
    a=[p]; 
    while len(a[-1])>1: a.append([((1-t)*x0+t*x1,(1-t)*y0+t*y1) for (x0,y0),(x1,y1) in zip(a[-1],a[-1][1:])])
    return [l[0] for l in a],[l[-1] for l in a][::-1]
def _core():
    p=[(10.4,8.2),(32,13.4),(57,41),(57,74)]
    lo,hi=0,1
    for _ in range(60):
        m=(lo+hi)/2; x=_split(p,m)[0][-1][0]
        lo,hi=(m,hi) if x<50 else (lo,m)
    s=_split(p,lo)[1]; f=lambda q:"%.2f %.2f"%q; mi=lambda q:(100-q[0],q[1])
    return f"M{f(s[0])}C{f(s[1])} {f(s[2])} {f(s[3])}V93Q57 96 54 96H46Q43 96 43 93V74C{f(mi(s[2]))} {f(mi(s[1]))} {f(s[0])}Z"
LEAF_O=_core()
def logo(s,you=C["pur"],ai=C["clay"],both=C["ink"],extra=""):
    return f'<svg width="{s}" height="{s}" viewBox="0 0 100 100" aria-hidden="true" style="display: block; flex: none{extra}"><path d="{LEAF_L}" fill="{you}"/><path d="{LEAF_R}" fill="{ai}"/><path d="{LEAF_O}" fill="{both}" stroke="{both}" stroke-width=".7" stroke-linejoin="round"/></svg>'
def logo_mono(s,col,bg):
    return f'<svg width="{s}" height="{s}" viewBox="0 0 100 100" aria-hidden="true" style="display: block; flex: none"><path d="{LEAF_L}" fill="{col}"/><path d="{LEAF_R}" fill="{col}" stroke="{bg}" stroke-width="8"/><path d="{LEAF_R}" fill="{col}"/></svg>'

# ---------- squircle (superelipsa, spojita krivost) ----------
def squircle(cx,cy,a,b=None,n=5.0):
    b=b or a; k=2**(-1/n)
    best=None
    def pt(h1,h2,t):
        P=[(1,0),(1,h1),(k+h2,k-h2),(k,k)];u=1-t
        return tuple(u**3*P[0][i]+3*u*u*t*P[1][i]+3*u*t*t*P[2][i]+t**3*P[3][i] for i in(0,1))
    for i in range(30,90):
        for j in range(1,40):
            h1,h2=i/100,j/200
            e=sum(abs(abs(x)**n+abs(y)**n-1) for x,y in (pt(h1,h2,t/8) for t in range(1,8)))
            if best is None or e<best[0]: best=(e,h1,h2)
    _,h1,h2=best
    seq=[(1,0),(1,h1),(k+h2,k-h2),(k,k),(k-h2,k+h2),(h1,1),(0,1)]
    quad=[lambda p:p,lambda p:(-p[1],p[0]),lambda p:(-p[0],-p[1]),lambda p:(p[1],-p[0])]
    f=lambda p:"%.1f %.1f"%(cx+a*p[0],cy+b*p[1])
    d="M"+f((1,0))
    for q in quad:
        s=[q(p) for p in seq]; d+="C"+" ".join(f(p) for p in s[1:4])+"C"+" ".join(f(p) for p in s[4:7])
    return d+"Z"
SQ=squircle(64,62,54); SQE=squircle(64,66,54)
def dark(h,k=.78):
    r,g,b=(int(h[i:i+2],16) for i in(1,3,5)); return "#%02X%02X%02X"%tuple(int(v*k) for v in(r,g,b))
def tile(col,edge=None): return f'<path d="{SQE}" fill="{edge or dark(col)}"/><path d="{SQ}" fill="{col}"/>'
def clipped(inner):
    i=f"q{next(uid)}"; return f'<clipPath id="{i}"><path d="{SQ}"/></clipPath><g clip-path="url(#{i})">{inner}</g>'
def p(d,f): return f'<path d="{d}" fill="{f}"/>'
def st(d,c,w,cap="round"): return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="{cap}" stroke-linejoin="round"/>'
def ci(x,y,r,f): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}"/>'
def re_(x,y,w,h,r,f): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}"/>'
def lf(x,y,l,w,rot,f):
    "listok: spicka hore, stred v (x,y), dlzka l, sirka w"
    a=l/2; return f'<path transform="translate({x} {y}) rotate({rot})" d="M0 {-a:.1f}C{w*.72:.1f} {-a*.52:.1f} {w*.62:.1f} {a*.5:.1f} 0 {a:.1f}C{-w*.62:.1f} {a*.5:.1f} {-w*.72:.1f} {-a*.52:.1f} 0 {-a:.1f}Z" fill="{f}"/>'
c=type("K",(),C)
def icons():
    I={}
    # --- vlastne aplikacie YUTO OS (jedine s hlinou) ---
    I["zadanie"]=("Zadanie",tile(c.clay)+p("M32 48Q32 34 46 34H82Q96 34 96 48V68Q96 82 82 82H62C58 90 50 95 40 96C44 91 45 87 45 82Q32 81 32 68Z",c.paper)+re_(46,48,5,20,2.5,c.clay)+re_(58,49,26,6,3,c.peach)+re_(58,61,18,6,3,c.peach))
    I["natahu"]=("Na ťahu",tile(c.paper,c.sand2)+p("M61 26C40 27 26 44 28 64C29 78 38 89 50 94C44 82 45 71 51 62C57 53 64 43 61 26Z",c.pur)+p("M67 98C88 97 102 80 100 60C99 46 90 35 78 30C84 42 83 53 77 62C71 71 64 81 67 98Z",c.clay))
    I["dennik"]=("Denník",tile(c.clay)+re_(36,30,58,68,9,c.clay2)+re_(40,28,56,66,8,c.paper)+re_(40,28,11,66,5,c.peach)+re_(59,44,27,5,2.5,c.sand2)+re_(59,56,27,5,2.5,c.sand2)+re_(59,68,17,5,2.5,c.sand2)+p("M78 28H90V54L84 48L78 54Z",c.pur))
    I["navrat"]=("Návrat",tile(c.pur)+st("M43 47A28 28 0 1 1 36 66",c.paper,9)+p("M29 36L52 38.5L36.5 56Z",c.paper)+lf(64,63,28,15,38,c.lil))
    I["vitaj"]=("Vitaj",tile(c.lil2,"#BBA6DE")+clipped(ci(64,72,25,c.och)+p("M0 84C30 66 52 74 70 84C88 94 108 88 128 78V130H0Z",c.pur)+p("M0 98C34 86 60 94 128 100V130H0Z",c.ink))+lf(64,30,17,9,0,c.och2)+lf(36,42,15,8,-48,c.och2)+lf(92,42,15,8,48,c.och2))
    # --- systemove ---
    I["subory"]=("Súbory",tile(c.lil)+p("M31 44Q31 36 39 36H53Q56 36 58.5 38.5L63 43H89Q97 43 97 51V80Q97 88 89 88H39Q31 88 31 80Z",c.pur)+p("M29.5 59Q29 53 35 53H93Q99 53 98.5 59L96 83Q95.4 89 89 89H39Q32.6 89 32 83Z",c.paper))
    I["terminal"]=("Terminál",tile(c.ink,"#12061C")+st("M39 44L57 61L39 78",c.paper,10)+p("M66 82C68 72 78 68 93 70C91 80 81 85 66 82Z",c.clay))
    I["internet"]=("Internet",tile(c.sky2)+ci(64,62,35,c.paper)+p("M64 27C82 40 82 84 64 97C46 84 46 40 64 27Z",c.sky)+re_(28,49,72,5,0,c.sky2)+re_(28,70,72,5,0,c.sky2))
    I["nastavenia"]=("Nastavenia",tile("#D3C8E2","#A294BB")+"".join(re_(32,y,64,7,3.5,c.grey)+ci(x,y+3.5,11,f) for y,x,f in((37,78,c.pur),(58.5,47,c.ink),(80,70,c.pur))))
    I["softver"]=("Softvér",tile(c.moss)+st("M49 50V43A15 15 0 0 1 79 43V50",c.leaf,7)+p("M36 53Q36.4 48 41.5 48H86.5Q91.6 48 92 53L95 86Q95.6 94 88 94H40Q32.4 94 33 86Z",c.paper)+lf(64,71,30,17,32,c.moss))
    I["monitor"]=("Monitor systému",tile(c.ink,"#12061C")+"".join(re_(x,92-h,12,h,6,f) for x,h,f in((32,30,c.lil),(50,48,c.lil),(68,38,c.lil),(86,62,c.och))))
    I["disky"]=("Disky",tile(c.grey)+ci(64,62,36,c.paper)+ci(64,62,24,c.lil2)+ci(64,62,8,c.grey)+st("M92 88L74 72",c.ink,8))
    I["hesla"]=("Heslá",tile(c.och)+p("M66 44A19 19 0 1 0 66 68L70 68L76 74L82 68L88 74L99 62L93 51H70Z",c.paper)+ci(45,56,6.5,c.och2))
    I["rozsirenia"]=("Rozšírenia",tile(c.moss2)+p("M36 47Q36 42 41 42H54C50 34 55 27 62 27C69 27 74 34 70 42H83Q88 42 88 47V59C96 55 103 60 103 67C103 74 96 79 88 75V89Q88 94 83 94H41Q36 94 36 89V75C44 79 50 74 50 67C50 60 44 55 36 59Z",c.leaf))
    I["virtual"]=("Virtuálne stroje",tile(c.sky2)+re_(30,33,68,48,8,c.paper)+re_(37,40,54,34,4,c.ink)+re_(44,48,28,20,4,c.lil)+p("M54 81H74L78 93H50Z",c.sky3))
    I["kontajnery"]=("Kontajnery",tile(c.sky)+re_(32,66,30,26,6,c.ink)+re_(66,66,30,26,6,c.pur)+re_(49,34,30,28,6,c.paper)+"".join(re_(x,y,3.5,h,1.7,f) for x,y,h,f in((56,41,14,c.sky2),(62.3,41,14,c.sky2),(68.6,41,14,c.sky2),(39,72.5,13,c.grey),(45.3,72.5,13,c.grey),(51.6,72.5,13,c.grey),(73,72.5,13,c.lil),(79.3,72.5,13,c.lil),(85.6,72.5,13,c.lil))))
    I["pomoc"]=("Pomocník",tile(c.lil)+ci(64,62,36,c.paper)+"".join(f'<path transform="rotate({a} 64 62)" d="M54.7 27.2A36 36 0 0 1 73.3 27.2L68.1 46.5A16 16 0 0 0 59.9 46.5Z" fill="{c.pur}"/>' for a in(45,135,225,315))+ci(64,62,15,c.lil))
    # --- praca ---
    I["editor"]=("Textový editor",tile(c.paper,c.sand2)+re_(32,38,42,6,3,c.sand2)+re_(32,53,30,6,3,c.sand2)+re_(32,68,22,6,3,c.sand2)+f'<g transform="rotate(42 74 66)">{re_(67,27,14,52,2,c.pur)}{p("M67 33V31Q67 25 74 25Q81 25 81 31V33Z",c.lil)}{p("M67 79H81L74 94Z",c.och)}{p("M71.7 89L74 94L76.3 89Z",c.ink)}</g>')
    I["kalendar"]=("Kalendár",tile(c.paper,c.sand2)+clipped(re_(0,0,128,38,0,c.pur))+re_(42,20,7,12,3.5,c.lil)+re_(79,20,7,12,3.5,c.lil)+"".join(ci(38+17.3*i,54+17*j,5.4,c.pur if (i,j)==(2,1) else c.sand2) for j in range(3) for i in range(4))+ci(72.6,71,9.5,c.pur))
    I["kalkulacka"]=("Kalkulačka",tile(c.och)+st("M36 46H56M46 36V56M74 46H94",c.paper,8)+st("M39 73L53 87M53 73L39 87",c.ink,8)+st("M74 75H94M74 87H94",c.ink,8))
    I["hodiny"]=("Hodiny",tile(c.pur)+ci(64,62,36,c.paper)+st("M64 62V40",c.ink,7)+st("M64 62L79 71",c.ink,7)+ci(64,62,5.5,c.och))
    I["dokumenty"]=("Dokumenty",tile(c.rose2)+p("M38 34Q38 28 44 28H74L92 46V90Q92 96 86 96H44Q38 96 38 90Z",c.paper)+p("M74 28L92 46H80Q74 46 74 40Z",c.rose)+re_(48,56,34,5.5,2.7,c.sand2)+re_(48,68,34,5.5,2.7,c.sand2)+re_(48,80,20,5.5,2.7,c.sand2))
    I["posta"]=("Pošta",tile(c.pur)+re_(29,38,70,50,9,c.paper)+p("M29 47Q29 38 38 38H90Q99 38 99 47L68.5 68.5Q64 71.6 59.5 68.5Z",c.lil))
    I["kontakty"]=("Kontakty",tile(c.sky2)+clipped(ci(64,50,17,c.paper)+p("M28 118C28 88 42 75 64 75C86 75 100 88 100 118Z",c.paper)+p("M52 75.6C55 85 73 85 76 75.6C72 74.9 68 74.8 64 74.8C60 74.8 56 74.9 52 75.6Z",c.sky)))
    I["pisma"]=("Písma",tile(c.paper,c.sand2)+p("M58.5 46H69.5L90 97H78.4L73.8 84.5H54.2L49.6 97H38ZM57.6 75.4H70.4L64 57.8Z",c.ink)+lf(70,33,23,12,42,c.pur))
    I["znaky"]=("Znaky",tile(c.och)+p("M64 28L73.4 51L98 52.8L79 68.6L85.2 92.6L64 79.4L42.8 92.6L49 68.6L30 52.8L54.6 51Z",c.paper)+ci(64,63,8,c.och2))
    I["instalacia"]=("Inštalácia",tile(c.ink,"#12061C")+f'<g transform="translate(33 17) scale(.62)"><path d="{LEAF_L}" fill="{c.lil}"/><path d="{LEAF_R}" fill="{c.clay}"/><path d="{LEAF_O}" fill="{c.paper}"/></g>'+p("M40 72H88L83.6 96Q82.8 101 77.8 101H50.2Q45.2 101 44.4 96Z",c.sand)+re_(36,66,56,11,4.5,c.paper))
    I["zaznamy"]=("Záznamy",tile(c.grey2)+re_(34,30,60,64,9,c.paper)+"".join(ci(46,y,4.2,f)+re_(55,y-2.8,w,5.6,2.8,c.sand2) for y,w,f in((45,28,c.moss),(58,22,c.moss),(71,28,c.och),(84,16,c.rose2))))
    # --- media ---
    I["fotky"]=("Fotky",tile(c.sky3,"#9DBFD2")+clipped(ci(86,42,12,c.och)+p("M4 96C24 58 38 50 50 58C64 67 74 84 124 92V130H0Z",c.moss)+p("M34 104C62 72 80 66 92 72C104 78 112 84 128 88V130H20Z",c.moss2)))
    I["hudba"]=("Hudba",tile(c.rose)+ci(50,83,12.5,c.paper)+re_(56.5,34,6.5,49,3,c.paper)+p("M57 31C66 41 84 38 88 56C89 63 86 69 82 73C83 60 72 54 57 53Z",c.paper))
    I["videa"]=("Videá",tile(c.ink,"#12061C")+ci(64,62,35,c.pur2)+p("M54 47.5Q54 42 59 44.7L82 58Q86.6 62 82 66L59 79.3Q54 82 54 76.5Z",c.paper))
    I["kamera"]=("Kamera",tile(c.grey2)+ci(64,64,34,c.paper)+ci(64,64,26,c.ink)+ci(64,64,17,c.sky2)+p("M52 60C54 54 58 51 64 50.5C61 54 58 58 52 60Z",c.paper)+ci(94,34,5,c.och))
    I["zaznamnik"]=("Záznamník",tile(c.rose2)+re_(52,28,24,44,12,c.paper)+st("M41 58V60A23 23 0 0 0 87 60V58",c.rose,7)+re_(60.5,82,7,14,3.5,c.rose))
    I["mapy"]=("Mapy",tile(c.leaf,"#93A872")+clipped(st("M0 92C30 96 34 70 58 74C84 78 86 104 130 92",c.paper,11)+st("M30 0C34 24 18 36 0 44",c.sky,14))+p("M72 24C86 24 95 34 95 46C95 60 82 68 72 84C62 68 49 60 49 46C49 34 58 24 72 24Z",c.pur)+ci(72,46,8.5,c.paper))
    I["pocasie"]=("Počasie",tile(c.sky)+ci(78,46,18,c.och)+p("M44 90A17 17 0 0 1 42 56.3A22 22 0 0 1 83.5 61A14.8 14.8 0 0 1 84 90Z",c.paper))
    I["snimka"]=("Snímka obrazovky",tile(c.lil2,"#BBA6DE")+st("M34 46V41Q34 33 42 33H48M80 33H86Q94 33 94 41V46M94 78V83Q94 91 86 91H80M48 91H42Q34 91 34 83V78",c.pur,7)+ci(64,62,13,c.pur)+ci(64,62,5,c.lil2))
    return I
def kos(full):
    b=(p("M44 42C46 30 60 26 66 34C74 26 88 32 86 44Z",c.paper)+p("M52 44C50 34 58 28 68 36C62 38 60 42 60 46Z",c.sand)) if full else ""
    return b+p("M30 46H98L91.6 104Q90.6 112 82.6 112H45.4Q37.4 112 36.4 104Z",c.grey2)+p("M36.6 50H91.4L86 100Q85.4 106 79.4 106H48.6Q42.6 106 42 100Z",c.grey)+re_(24,38 if not full else 44,80,11,5.5,c.ink)+"".join(re_(x,64,5,30,2.5,c.grey2) for x in(52,61.5,71))
# ---------- priecinky ----------
def folder(glyph="",state=None):
    s=p("M14 34Q14 22 26 22H47Q51 22 54 25L61 32H102Q114 32 114 44V94Q114 106 102 106H26Q14 106 14 94Z",c.pur2)+p("M12.4 55Q11.6 45 21.6 45H106.4Q116.4 45 115.6 55L112.4 96Q111.6 107 100.6 107H27.4Q16.4 107 15.6 96Z","#9B72DE")+p("M12.4 52Q11.6 42 21.6 42H106.4Q116.4 42 115.6 52L112.4 93Q111.6 104 100.6 104H27.4Q16.4 104 15.6 93Z",c.lil)+glyph
    if state=="praca": s+=ci(100,96,21,c.paper)+f'<g transform="translate(84.5 80) scale(.31)"><path d="{LEAF_L}" fill="{c.sand2}"/><path d="{LEAF_R}" fill="{c.clay}"/></g>'
    if state=="tah": s+=ci(100,96,21,c.paper)+f'<g transform="translate(84.5 80) scale(.31)"><path d="{LEAF_R}" fill="{c.sand2}"/><path d="{LEAF_L}" fill="{c.pur}"/></g>'
    if state=="hotovo": s+=ci(100,96,21,c.paper)+st("M91 96.5L97.5 103L109.5 90",c.moss2,7)
    return s
G=c.pur2
FG={"Domov":p("M64 54L88 74V90Q88 94 84 94H72V80H56V94H44Q40 94 40 90V74Z",G),
"Projekty":p("M42 58H60V76H42Z",G)+ci(77,67,10,G)+p("M51 80L62 95H40Z",G)+re_(68,81,18,14,3,G),
"Dokumenty":re_(44,57,40,6,3,G)+re_(44,70,40,6,3,G)+re_(44,83,25,6,3,G),
"Stiahnuté":st("M64 56V82M52 72L64 84L76 72",G,8)+re_(46,90,36,6,3,G),
"Obrázky":ci(80,62,6.5,G)+p("M38 94L56 66L69 84L76 76L90 94Z",G),
"Hudba":ci(55,87,8.5,G)+re_(59,56,5,32,2,G)+p("M59 54C66 62 78 60 80 72C81 77 79 81 76 84C77 75 69 71 59 70Z",G),
"Videá":p("M54 60Q54 55.5 58 58L79 71Q82.6 74 79 77L58 90Q54 92.5 54 88Z",G),
"Plocha":re_(40,54,48,32,5,G)+p("M57 86H71L74 95H54Z",G),
"Šablóny":p("M46 52H70L82 64V88Q82 94 76 94H52Q46 94 46 88Z",G)+p("M70 52L82 64H74Q70 64 70 60Z",C["lil"])+re_(53,72,22,5,2.5,C["lil"])+re_(53,81,15,5,2.5,C["lil"]),
"Sieť":ci(64,74,21,G)+p("M64 53C75 62 75 86 64 95C53 86 53 62 64 53Z",C["lil"])+p("M64 59C71 66 71 82 64 89C57 82 57 66 64 59Z",G)+re_(43,71.8,42,4.4,0,C["lil"]),
"Zamknutý":re_(46,70,36,25,6,G)+st("M53.5 70V65A10.5 10.5 0 0 1 74.5 65V70",G,6.5),
"Odkaz":st("M50 90L77 63M58 60H79V81",G,8.5),
"Verejné":ci(53,64,7.5,G)+ci(76,64,7.5,G)+p("M38 93C38 81 44 76 53 76C58 76 62 78 64.5 81C67 78 71 76 76 76C85 76 90 81 90 93Z",G)}
def svg(inner,s,extra="",label=None):
    a=f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return f'<svg width="{s}" height="{s}" viewBox="0 0 128 128" {a} style="display: block; flex: none{extra}">{inner}</svg>'

# ---------- typy suborov ----------
def ftype(k):
    P=dict(text=("#F1E6D2","#CDBB99","#DCCBAA"),kod=(C["ink"],"#12061C","#4A2E63"),obrazok=(C["sky3"],"#9DBFD2",C["sky"]),pdf=("#F3CFD5","#C98994",C["rose"]),zvuk=(C["rose"],"#A85D6C","#EFB3BE"),video=(C["pur2"],"#4B1F7A",C["lil"]),tabulka=(C["leaf"],"#93A872",C["moss"]),archiv=(C["och"],"#C08A2C","#F8D791"))
    a,e,f=P[k]
    s=p("M24 18Q24 8 34 8H76L104 36V112Q104 122 94 122H34Q24 122 24 112Z",e)+p("M24 16Q24 6 34 6H76L104 34V107Q104 117 94 117H34Q24 117 24 107Z",a)+p("M76 6L104 34H86Q76 34 76 24Z",f)
    G=dict(text="".join(re_(38,y,w,6.5,3.2,"#A8946C") for y,w in((52,52),(68,52),(84,34))),
     kod=st("M52 60L40 74L52 88M76 60L88 74L76 88",C["lil"],7)+st("M68 56L60 92",C["clay"],7),
     obrazok=ci(82,58,8,C["och"])+p("M36 100L56 68L70 88L78 78L92 100Z",C["sky2"]),
     pdf=re_(38,46,52,30,5,C["rose2"])+re_(38,84,52,6.5,3.2,C["rose2"])+re_(38,98,30,6.5,3.2,C["rose2"]),
     zvuk="".join(re_(x,74-h/2,7,h,3.5,C["paper"]) for x,h in((38,18),(50,40),(62,56),(74,32),(86,16))),
     video=p("M52 58Q52 52 57.4 54.6L82 70Q87 74 82 78L57.4 93.4Q52 96 52 90Z",C["paper"]),
     tabulka="".join(re_(x,y,15,11,2.5,C["moss2"] if y==52 else C["paper"]) for y in(52,67,82,97) for x in(38,56.5,75)),
     archiv="".join(re_(x,y,9,9,2,C["och2"]) for x,y in((55,8),(64,17),(55,26),(64,35),(55,44)))+re_(53,58,22,30,6,C["paper"])+re_(59.5,72,9,10,3,C["och2"]))
    return s+G[k]
FT=dict(text="Text",kod="Kód",obrazok="Obrázok",pdf="PDF",tabulka="Tabuľka",zvuk="Zvuk",video="Video",archiv="Archív")
# ---------- kurzory 48x48 ----------
def cursor(k):
    o=C["paper"]; y=C["pur"]
    def S(d,w=9): return f'<path d="{d}" fill="none" stroke="{o}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
    def L(d,w=4): return f'<path d="{d}" fill="none" stroke="{y}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
    def F(d): return f'<path d="{d}" fill="{y}" stroke="{o}" stroke-width="5" stroke-linejoin="round" paint-order="stroke"/>'
    G=dict(sipka=F("M9 7C8 6 7.6 7 7.7 8C8.6 20 13 30 20 38.6C21.2 40 22.8 39.6 23.2 38L25.4 29.6C25.8 28 27 26.8 28.6 26.4L37.2 24.4C38.8 24 39.4 22.4 38 21.2C29.6 14 20 9.6 9 7Z"),
     odkaz=F("M18 25V10.5a3.2 3.2 0 0 1 6.4 0V20a3 3 0 0 1 5.4 1.2a2.9 2.9 0 0 1 5 1.4a2.7 2.7 0 0 1 4.4 2.2V32C39.2 38.6 35 42.5 28.6 42.5C23.4 42.5 20.4 40 17.8 36L11.6 27.4C9.6 24.4 13.4 21.6 15.8 24.2Z"),
     text=S("M17 8C21 8 24 9.6 24 13V35C24 38.4 21 40 17 40M31 8C27 8 24 9.6 24 13M31 40C27 40 24 38.4 24 35M20 24H28",9)+L("M17 8C21 8 24 9.6 24 13V35C24 38.4 21 40 17 40M31 8C27 8 24 9.6 24 13M31 40C27 40 24 38.4 24 35M20 24H28",3.6),
     cakaj=f'<circle cx="24" cy="24" r="20" fill="{o}"/><g transform="translate(9 8.4) scale(.3)"><path d="{LEAF_L}" fill="{C["pur"]}"/><path d="{LEAF_R}" fill="{C["clay"]}"/><path d="{LEAF_O}" fill="{C["ink"]}"/></g>',
     posun="".join(f("M24 8V40M8 24H40M19 12.6L24 7.6L29 12.6M19 35.4L24 40.4L29 35.4M12.6 19L7.6 24L12.6 29M35.4 19L40.4 24L35.4 29",w) for f,w in((S,9),(L,3.8))),
     velkost="".join(f("M9 24H39M15.5 16.5L8 24L15.5 31.5M32.5 16.5L40 24L32.5 31.5",w) for f,w in((S,9.5),(L,4.2))),
     zakaz=f'<circle cx="24" cy="24" r="17" fill="{o}"/><circle cx="24" cy="24" r="13" fill="none" stroke="#A22E47" stroke-width="4.6"/><path d="M15 15L33 33" stroke="#A22E47" stroke-width="4.6"/>',
     presne="".join(f("M24 7V18M24 30V41M7 24H18M30 24H41",w) for f,w in((S,8.5),(L,3.4))))
    return G[k]
CUR=dict(sipka="Šípka",odkaz="Odkaz",text="Text",cakaj="Čakaj",posun="Posun",velkost="Veľkosť",presne="Presne",zakaz="Zakázané")
