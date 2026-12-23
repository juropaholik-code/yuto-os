# YUTO OS - prostredie: temy, pozadie, symboly, lista, dok, okna
from kit import *
import kit
SANS="'Atkinson Hyperlegible Next', 'Atkinson Hyperlegible', system-ui, sans-serif"
MONO="'Atkinson Hyperlegible Mono', ui-monospace, monospace"
SERIF="'Playfair Display', Georgia, serif"
FONTS="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Mono:wght@400;500;600&amp;family=Atkinson+Hyperlegible+Next:wght@400;500;600;700&amp;family=Playfair+Display:ital,wght@0,400;0,500;0,600;1,400;1,500&amp;display=swap"
class Th(dict):
    __getattr__=dict.__getitem__
DAY=Th(mode="day",paper="#FFFDF9",chrome="#F4EEE3",side="#EDE6D9",line="#E1D8C7",ink="#221B28",ink2="#645B6E",you="#440075",youT="#440075",youSoft="#E9DFF8",
 ai="#CB6540",aiT="#9A4424",aiSoft="#F9E3D7",both="#241033",ok="#4C6633",okSoft="#E4ECD5",och="#EDB54C",ochT="#7A4F07",ochSoft="#FBEBC9",bad="#A22E47",badSoft="#F8DEE2",
 dim="#D5C9B3",onyou="#FFFDF9",btn="#E6DCCB",sh="0 22px 48px -14px rgba(36, 16, 51, .38), 0 3px 8px rgba(36, 16, 51, .12)",scrim="rgba(36, 16, 51, .46)",up="#FFFDF9",up2="#F4EEE3",pillbg="#FFFDF9",pill2="#7E4FB0",infbg="#E4ECD5",infT="#3D5328")
NIGHT=Th(mode="night",paper="#1F1926",chrome="#2B2433",side="#251E2C",line="#443A50",ink="#F3ECDF",ink2="#BBB0C6",you="#B795F2",youT="#CDB4F8",youSoft="#3D2C5A",
 ai="#EC9168",aiT="#F4AC8A",aiSoft="#4B2D24",both="#F3ECDF",ok="#A9C585",okSoft="#303B25",och="#EDB54C",ochT="#F2C776",ochSoft="#43351A",bad="#F0899B",badSoft="#4A222C",
 dim="#55495F",onyou="#241033",btn="#443A50",sh="0 24px 52px -12px rgba(0, 0, 0, .66), 0 3px 8px rgba(0, 0, 0, .4)",scrim="rgba(12, 8, 16, .6)",up="#2E2738",up2="#3B3347",pillbg="#3B3245",pill2="#8D6CC4",infbg="#303B25",infT="#BCD69A")
VAR=Th({k:(f"var(--{k})" if k!="mode" else "var") for k in DAY})
_I=icons()
def icon(name,s,extra="",label=None):
    t=_I[name][1]
    for q in set(re.findall(r'\bq\d+\b',t)): t=re.sub(r'\b'+q+r'\b',f"q{next(kit.uid)}",t)
    return svg(t,s,extra,label)
def iname(n): return _I[n][0]

# ---------- pozadie: vyhonok na kopci, slnko alebo mesiac ----------
def _sprout(x,base,h,you,ai,both):
    k=h/88; return f'<g transform="translate({x-50*k:.1f} {base-96*k:.1f}) scale({k:.3f})"><path d="{LEAF_L}" fill="{you}"/><path d="{LEAF_R}" fill="{ai}"/><path d="{LEAF_O}" fill="{both}" stroke="{both}" stroke-width=".5" stroke-linejoin="round"/></g>'
def wall(w=1440,h=900,mode="day",sprout=True,sx=1250,small=((250,566,74),(326,560,52),(868,664,58))):
    H1="M-20 610C180 520 420 500 640 590C860 680 1120 640 1460 500V940H-20Z"
    H2="M-20 760C160 640 380 620 600 700C800 772 1000 752 1180 690C1300 650 1390 640 1460 646V940H-20Z"
    H3="M-20 800C220 720 520 760 760 806C1010 852 1260 800 1460 742V940H-20Z"
    H4="M-20 866C260 836 560 884 800 880C1060 876 1270 856 1460 822V940H-20Z"
    if mode=="day":
        bg,r2,r1,sun="#F8E9D3","#F8DFB6","#F6D08D","#F0B752"
        hs=[(H1,"#D8C5F5","#EADFFB"),(H2,"#A884E8","#BFA3F2"),(H3,"#5E2597","#7A41B8"),(H4,"#2F1147","#47206A")]
        L=dict(you="#440075",ai="#CB6540",both="#241033"); side=[("#7C9A57","#93B06C"),("#D98A67","#E9A384"),("#4C6633","#637F45")]
    else:
        bg,r2,r1,sun="#1B1425","#231A30","#2D223D","#F3E7CC"
        hs=[(H1,"#3B2A58","#4B376D"),(H2,"#2F2048","#3E2C5D"),(H3,"#231735","#312248"),(H4,"#150E20","#211730")]
        L=dict(you="#B795F2",ai="#EC9168",both="#F3ECDF"); side=[("#33432A","#415537"),("#5E3527","#724434"),("#25311F","#33432A")]
    o=f'<rect width="1440" height="900" fill="{bg}"/>'
    sy=330
    o+=ci(sx,sy,330,r2)+ci(sx,sy,232,r1)+ci(sx,sy,140 if mode=="day" else 112,sun)
    if mode!="day":
        o+=ci(sx+44,sy-26,96,r1)
        for x,y,l in((140,150,15),(330,90,10),(520,210,13),(700,120,9),(790,250,12),(570,470,9),(610,370,10),(1010,110,11),(1390,170,12),(60,420,11),(440,440,8)): o+=lf(x,y,l,l*.5,0,"#CDB4F8")+lf(x,y,l*.7,l*.35,90,"#CDB4F8")
    def hill(i):
        d,a,b=hs[i]; return f'<path d="{d}" fill="{b}"/><path transform="translate(0 7)" d="{d}" fill="{a}"/>'
    for x,y,hh in small: o+=_sprout(x,y,hh,hs[1][1],hs[1][2],hs[2][1])
    o+=hill(0)+hill(1)
    if sprout: o+=_sprout(sx,846,372,**L)
    o+=hill(2)
    # listy v popredi
    def big(x,y,l,wd,rot,c2): return lf(x,y,l,wd,rot,c2[1])+f'<g transform="translate(0 6)">{lf(x,y,l,wd,rot,c2[0])}</g>'
    o+=big(66,820,300,120,-24,side[0])+big(168,866,250,104,30,side[1])+big(1400,846,250,104,22,side[2])
    o+=hill(3)
    return f'<svg width="{w}" height="{h}" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMax slice" aria-hidden="true" style="position: absolute; left: 0; top: 0; display: block">{o}</svg>'

# ---------- symboly 20x20 (jedna hrubka, guľate konce) ----------
def sym(n,s=18,col="currentColor",extra="",sw=1.9):
    S=lambda d:f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
    F=lambda d:f'<path d="{d}" fill="{col}"/>'
    R=lambda x,y,w,h,r:f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}"/>'
    B=lambda x,y,w,h,r:f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="{col}" stroke-width="{sw}"/>'
    O=lambda x,y,r:f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{col}" stroke-width="{sw}"/>'
    D=lambda x,y,r:f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>'
    G={"wifi":S("M2.6 8.2a10.6 10.6 0 0 1 14.8 0M5.6 11.5a6.3 6.3 0 0 1 8.8 0")+D(10,15,1.7),
    "zvuk":F("M2.6 8.2Q2.6 7.4 3.4 7.4H5.6L8.9 4.6Q10 3.8 10 5.1V14.9Q10 16.2 8.9 15.4L5.6 12.6H3.4Q2.6 12.6 2.6 11.8Z")+S("M12.9 7.6a3.6 3.6 0 0 1 0 4.8M15.3 5.2a7 7 0 0 1 0 9.6"),
    "bateria":B(1.9,6,13.6,8,2.6)+R(4,8.1,7,3.8,1)+R(16.7,8.4,1.8,3.2,.9),
    "bluetooth":S("M6 6.6L14 13.4L10 17V3L14 6.6L6 13.4"),
    "hladat":O(8.8,8.8,5.4)+S("M12.9 12.9L17 17"),"plus":S("M10 4V16M4 10H16"),"zavriet":S("M5.6 5.6L14.4 14.4M14.4 5.6L5.6 14.4"),
    "mensie":S("M5 12.5H15"),"vacsie":B(4.8,4.8,10.4,10.4,2.6),"menu":S("M3.5 6H16.5M3.5 10H16.5M3.5 14H16.5"),"viac":D(4.6,10,1.6)+D(10,10,1.6)+D(15.4,10,1.6),
    "pauza":R(5,4,3.6,12,1.6)+R(11.4,4,3.6,12,1.6),"dalej":F("M6 4.9Q6 3.1 7.5 4L15 8.7Q16.4 9.9 15 11.2L7.5 16Q6 16.9 6 15.1Z"),
    "zamok":R(4,8.6,12,8.4,2.4)+S("M6.7 8.6V6.4a3.3 3.3 0 0 1 6.6 0V8.6"),"vypnut":S("M10 3V9.4M6 5.2a6.3 6.3 0 1 0 8 0"),
    "noc":F("M8 2.9A7.4 7.4 0 1 0 17.1 12A6.4 6.4 0 0 1 8 2.9Z"),"den":D(10,10,3.8)+S("M10 2.4V3.6M10 16.4V17.6M2.4 10H3.6M16.4 10H17.6M4.6 4.6L5.5 5.5M14.5 14.5L15.4 15.4M15.4 4.6L14.5 5.5M5.5 14.5L4.6 15.4"),
    "zvoncek":F("M10 2.6C6.6 2.6 5.2 5 5.2 7.8C5.2 11 3.6 11.8 3.6 13.2Q3.6 14 4.5 14H15.5Q16.4 14 16.4 13.2C16.4 11.8 14.8 11 14.8 7.8C14.8 5 13.4 2.6 10 2.6ZM8 15.4a2 2 0 0 0 4 0Z"),
    "spat":S("M12.4 4.4L6.8 10L12.4 15.6"),"vpred":S("M7.6 4.4L13.2 10L7.6 15.6"),"dole":S("M4.6 7.6L10 13L15.4 7.6"),"hore":S("M10 16V4.6M5 9.4L10 4.4L15 9.4"),
    "obnovit":S("M15.6 7.2A6.4 6.4 0 1 0 16.4 10.6")+F("M17.4 3.2V8.8H11.8Z"),"navrat":S("M4.4 7.2A6.4 6.4 0 1 1 3.6 10.6")+F("M2.6 3.2V8.8H8.2Z"),
    "hotovo":S("M4.4 10.6L8.4 14.6L15.8 6"),"enter":S("M16 4.6V9.4Q16 11.4 14 11.4H4.6M8.2 7.6L4.4 11.4L8.2 15.2"),
    "priecinok":F("M2.4 6Q2.4 4 4.4 4H7.4Q8.2 4 8.8 4.6L10 5.8H15.6Q17.6 5.8 17.6 7.8V14Q17.6 16 15.6 16H4.4Q2.4 16 2.4 14Z"),
    "terminal":S("M4 5.4L8.8 10L4 14.6M10.8 15H16"),"glob":O(10,10,7)+S("M3 10H17M10 3C13.4 6.4 13.4 13.6 10 17C6.6 13.6 6.6 6.4 10 3Z"),
    "subor":F("M4.6 4.4Q4.6 2.4 6.6 2.4H11V5.8Q11 7.6 12.8 7.6H15.8V15.6Q15.8 17.6 13.8 17.6H6.6Q4.6 17.6 4.6 15.6ZM12.6 2.8L15.4 5.9H13.6Q12.6 5.9 12.6 4.9Z"),
    "obrazok":B(2.8,3.8,14.4,12.4,2.8)+D(7,8,1.5)+S("M4 14.8L9 10.4L11.6 12.8L13.4 11.2L16.2 13.8"),
    "mikrofon":R(7.2,2.4,5.6,9.6,2.8)+S("M4.4 9.4a5.6 5.6 0 0 0 11.2 0M10 15V17.4"),"kamera":R(2,5.2,11,9.6,2.6)+F("M14.2 8.8L17.2 6.6Q18.2 6 18.2 7.2V12.8Q18.2 14 17.2 13.4L14.2 11.2Z"),
    "stit":F("M10 2.2L16.4 4.6V9.4C16.4 13.6 13.6 16.4 10 17.8C6.4 16.4 3.6 13.6 3.6 9.4V4.6Z"),"kluc":O(6.6,10,3.6)+S("M10.2 10H17.4M14.6 10V13.2M17.2 10V12.4"),
    "nastavenia":S("M3 6H8M13 6H17M3 14H7M12 14H17")+O(10.5,6,2.2)+O(9.5,14,2.2),"osoba":D(10,6.4,3.6)+F("M3.4 17C3.4 13 6.2 11.2 10 11.2C13.8 11.2 16.6 13 16.6 17Z"),
    "stiahnut":S("M10 3.4V12M6 8.6L10 12.6L14 8.6M4 16.4H16"),"mriezka":R(3,3,6,6,1.8)+R(11,3,6,6,1.8)+R(3,11,6,6,1.8)+R(11,11,6,6,1.8),
    "hviezda":F("M10 2.4L12.3 7.4L17.6 8L13.6 11.6L14.8 17L10 14.2L5.2 17L6.4 11.6L2.4 8L7.7 7.4Z"),"hodiny":O(10,10,7)+S("M10 6V10L12.8 11.8"),"kos":F("M4.6 6.6H15.4L14.7 15.8Q14.6 17.4 13 17.4H7Q5.4 17.4 5.3 15.8Z")+S("M3.4 4.8H16.6M8.2 4.6V3.2H11.8V4.6")}
    return f'<svg width="{s}" height="{s}" viewBox="0 0 20 20" aria-hidden="true" style="display: block; flex: none{extra}">{G[n]}</svg>'

# ---------- text a drobnosti ----------
def D(style,*kids,tag="div",attrs=""): return f'<{tag}{" "+attrs if attrs else ""} style="{style}">{"".join(kids)}</{tag}>'
def T(txt,size=14,w=400,col="",lh=1.4,extra="",fam="",tag="span",attrs=""):
    f=f"font-family: {fam}; " if fam else ""
    if fam==SERIF: f+="font-variant-numeric: lining-nums; "
    return f'<{tag}{" "+attrs if attrs else ""} style="{f}font-size: {size}px; font-weight: {w}; line-height: {lh}{"; color: "+col if col else ""}{"; "+extra if extra else ""}">{txt}</{tag}>'
def btn(txt,bg,fg,h=36,px=18,r=None,extra="",ic="",label="",fs=14,w=600):
    a=f' aria-label="{label}"' if label else ""
    return f'<button type="button"{a} style="font-family: inherit; font-size: {fs}px; font-weight: {w}; line-height: 1; height: {h}px; padding: 0 {px}px; border: 0; border-radius: {r or h*.36:.0f}px; background: {bg}; color: {fg}; display: inline-flex; align-items: center; justify-content: center; gap: 8px; cursor: pointer; white-space: nowrap; flex: none{"; "+extra if extra else ""}">{ic}{txt}</button>'
def ibtn(ic,label,t,s=26,bg=None,col=None,r=None,isz=None):
    return btn("",bg or "transparent",col or t.ink2,s,0,r or s/2,f"width: {s}px",sym(ic,isz or int(s*.62)),label)
def kbd(txt,t): return T(txt,12,500,t.ink2,1,f"background: {t.btn}; border-radius: 6px; padding: 4px 7px; white-space: nowrap",MONO)
def leaves(s,t,state):
    "stav: ty / claude / spolu / pokoj / pauza"
    y,a,b=dict(ty=(t.you,t.dim,t.dim),claude=(t.dim,t.ai,t.dim),spolu=(t.you,t.ai,t.both),pokoj=(t.dim,t.dim,t.dim),pauza=(t.ink2,t.ink2,t.ink2))[state]
    if state=="ty": return f'<svg width="{s}" height="{s}" viewBox="0 0 100 100" aria-hidden="true" style="display: block; flex: none"><path d="{LEAF_R}" fill="{a}"/><path d="{LEAF_L}" fill="{y}"/></svg>'
    if state=="claude": return f'<svg width="{s}" height="{s}" viewBox="0 0 100 100" aria-hidden="true" style="display: block; flex: none"><path d="{LEAF_L}" fill="{y}"/><path d="{LEAF_R}" fill="{a}"/></svg>'
    return logo(s,y,a,b)
def chip(txt,bg,fg,ic="",fs=12.5): return f'<span style="display: inline-flex; align-items: center; gap: 6px; height: 24px; padding: 0 10px 0 {8 if ic else 10}px; border-radius: 9px; background: {bg}; color: {fg}; font-size: {fs}px; font-weight: 600; white-space: nowrap; flex: none">{ic}{txt}</span>'

# ---------- horna lista ----------
def pill(t,state,txt,sub="",pause=True):
    if state=="ty": bg,fg,l=t.you,t.onyou,f'<svg width="19" height="19" viewBox="0 0 100 100" aria-hidden="true" style="display: block; flex: none"><path d="{LEAF_R}" fill="{t.pill2}"/><path d="{LEAF_L}" fill="{t.onyou}"/></svg>'
    else: bg,fg,l=t.pillbg,t.ink,leaves(19,t,state)
    tail=f'<span style="width: 1px; height: 14px; background: {t.line}; flex: none"></span>'+ibtn("pauza","Pauza",t,22,isz=13) if pause and state=="claude" else ""
    s=T(sub,13,400,fg if state=="ty" else t.ink2,1,"white-space: nowrap") if sub else ""
    return f'<div role="status" style="display: flex; align-items: center; gap: 8px; height: 28px; padding: 0 {6 if tail else 14}px 0 10px; border-radius: 14px; background: {bg}; color: {fg}; box-shadow: 0 1px 2px rgba(36, 16, 51, .14)">{l}{T(txt,13,600,fg,1,"white-space: nowrap")}{s}{tail}</div>'
def topbar(t,pillhtml,tabs,active=0,clock="14:05",date="ut 22. 12.",mode=None,clk=None):
    tb=""
    for i,(n,st_) in enumerate(tabs):
        on=i==active
        tb+=f'<button type="button" style="font-family: inherit; font-size: 13.5px; font-weight: {600 if on else 400}; color: {t.ink if on else t.ink2}; background: {t.btn if on else "transparent"}; border: 0; height: 28px; padding: 0 12px 0 {8 if st_ else 12}px; border-radius: 10px; display: inline-flex; align-items: center; gap: 6px; cursor: pointer; white-space: nowrap">{leaves(16,t,st_) if st_ else ""}{n}</button>'
    tb+=ibtn("plus","Nový projekt",t,28,isz=15)
    R=f'<span style="display: flex; align-items: center; gap: 14px; color: {t.ink}">{mode or ibtn("den" if t.mode=="day" else "noc","Deň a noc",t,26,None,t.ink,None,18)}{sym("wifi",18)}{sym("zvuk",18)}{sym("bateria",19)}</span>{T(date,13.5,400,t.ink2,1,"white-space: nowrap")}{clk or T(clock,13.5,600,t.ink,1)}'
    return f'<div style="position: absolute; left: 0; top: 0; width: 1440px; height: 40px; background: {t.chrome}; display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; padding: 0 16px 0 10px; box-sizing: border-box; box-shadow: 0 2px 0 rgba(36, 16, 51, .10)"><div style="display: flex; align-items: center; gap: 4px">{tb}</div>{pillhtml}<div style="display: flex; align-items: center; justify-content: flex-end; gap: 14px">{R}</div></div>'

# ---------- dok ----------
def dock(t,run=None,badge=None):
    run=run or {}
    grp=[["zadanie","natahu"],["subory","terminal","internet","editor","fotky","hudba","softver","nastavenia"],["KOS"]]
    o=""
    for gi,g in enumerate(grp):
        if gi: o+=f'<span style="width: 2px; height: 40px; border-radius: 1px; background: {t.line}; margin: 0 5px; flex: none"></span>'
        for n in g:
            art=svg(kos(False),52,"","Kôš") if n=="KOS" else icon(n,52,"",iname(n))
            dot=run.get(n); d=f'<span style="position: absolute; left: 50%; bottom: -7px; width: 6px; height: 6px; margin-left: -3px; border-radius: 3px; background: {t.ai if dot=="ai" else t.you}"></span>' if dot else ""
            bd=f'<span style="position: absolute; right: -4px; top: -4px; min-width: 20px; height: 20px; border-radius: 10px; background: {t.you}; color: {t.onyou}; font-size: 12px; font-weight: 700; line-height: 20px; text-align: center">{badge[n]}</span>' if badge and n in badge else ""
            o+=f'<span style="position: relative; display: block; flex: none">{art}{d}{bd}</span>'
    return f'<div style="position: absolute; left: 50%; bottom: 14px; transform: translateX(-50%); display: flex; align-items: center; gap: 10px; height: 74px; padding: 0 14px 2px; box-sizing: border-box; border-radius: 26px; background: {t.chrome}; box-shadow: {t.sh}">{o}</div>'

# ---------- okno ----------
def win(t,x,y,w,h,title,ico,body,sub="",right="",r=20,head=None):
    ctl=f'<span style="display: flex; gap: 6px; margin-left: 6px">{ibtn("mensie","Zmenšiť",t,24,t.btn,t.ink2)}{ibtn("zavriet","Zavrieť",t,24,t.btn,t.ink2)}</span>'
    hd=head if head is not None else f'{icon(ico,24) if ico else ""}{T(title,14,600,t.ink,1,"white-space: nowrap")}{T(sub,13,400,t.ink2,1,"white-space: nowrap") if sub else ""}'
    return f'<section aria-label="{title}" style="position: absolute; left: {x}px; top: {y}px; width: {w}px; height: {h}px; border-radius: {r}px; background: {t.paper}; color: {t.ink}; box-shadow: {t.sh}; overflow: hidden; display: flex; flex-direction: column"><header style="height: 46px; flex: none; background: {t.chrome}; display: flex; align-items: center; gap: 9px; padding: 0 12px 0 13px; box-sizing: border-box">{hd}<span style="flex: 1"></span>{right}{ctl}</header>{body}</section>'

# ---------- obrazovka ----------
DEFJS="""class Component extends DCLogic {
  renderVals() {
    return {};
  }
}"""
def board(name,w,h,inner,bg="#F8E9D3",css="",cls="",js=None):
    return f'''<!doctype html>
<html lang="sk">
<head>
<meta charset="utf-8">
<title>{name}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="{FONTS}">
<style>
body {{ margin: 0; }}
a {{ color: #440075; }}
a:hover {{ color: #6A2FA8; }}
button:focus-visible, input:focus-visible {{ outline: 3px solid #8A5BD0; outline-offset: 2px; }}
input::placeholder {{ color: #645B6E; opacity: 1; }}{css}
</style>
</helmet>
<div{cls} style="position: relative; width: {w}px; height: {h}px; overflow: hidden; background: {bg}; font-family: {SANS}; color: #221B28">{inner}</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
{js or DEFJS}
</script>
</body>
</html>
'''
