"""Kto je na ťahu: z udalostí Claude Code a zo zoznamu jeho relácií poskladá jeden prehľad.

Čistá logika bez D-Bus a bez hodín (čas dostáva zvonku), aby sa dala celá otestovať.
"""
from dataclasses import dataclass, field
from pathlib import PurePath
from . import texty
from .jazyk import preklad, tvar

tr = preklad("stav")

DEN = 86400
CERSTVE = 2.5          # sekundy, počas ktorých udalosť platí viac než zoznam relácií
DORUCENIE = 20         # najdlhšie, čo sa čaká na doručenie odpovede
NOVA = 15              # nová relácia sa v zozname môže objaviť s oneskorením
_LEN_CLOVEK = {"authentication_failed": tr("Prihlásenie vypršalo. Prihlás sa znova."), "oauth_org_not_allowed": tr("Tento účet tu nemá prístup. Prihlás sa iným."), "account_on_hold": tr("Účet je pozastavený."),
               "billing_error": tr("Treba vyriešiť platbu za účet.")}

@dataclass
class Praca:
    id: str
    cwd: str = ""
    bg: str = ""
    druh: str = "terminal"
    nazov: str = ""
    stav: str = ""                 # pracuje, caka, hotovo, zlyhalo; prázdne = relácia bez práce
    text: str = ""
    cinnost: str = ""
    moznosti: list = field(default_factory=list)
    ziadosti: dict = field(default_factory=dict)
    od: float = 0
    zmena: float = 0
    udalost: float = -1e9
    prva: float = 0
    skryta: bool = False
    skoncil: bool = False          # relácia sama ohlásila koniec ťahu
    drzana: float = 0              # do tohto času sa relácia kvôli odpovedi zastavuje a znova rozbieha
    otazka: tuple = ()             # na čo človek odpovedá, keby sa odpoveď nedoručila
    v_zozname: bool = False
    vypadok: bool = False          # skončila len preto, že sa nedovolala na server; stačí ju nechať pokračovať
    dohovorila: bool = False       # relácia sama ohlásila koniec ťahu, výsledkom alebo chybou; zánik jej procesu už nič nemení
    beziace: set = field(default_factory=set)      # nástroje, ktoré práve bežia; tie internet nepotrebujú

def cinnost(nastroj, vstup):
    v = vstup if isinstance(vstup, dict) else {}
    subor = PurePath(str(v.get("file_path") or v.get("notebook_path") or v.get("path") or "")).name
    if nastroj in ("Edit", "MultiEdit", "NotebookEdit"): return tr("Upravuje {}", subor) if subor else tr("Upravuje súbor")
    if nastroj == "Write": return tr("Píše {}", subor) if subor else tr("Píše súbor")
    if nastroj == "Read": return tr("Číta {}", subor) if subor else tr("Číta súbor")
    if nastroj == "Bash": return texty.bezpecny(v.get("description"), 70) or tr("Spúšťa {}", texty.bezpecny(v.get("command"), 60))
    if nastroj in ("Grep", "Glob", "LS"): return tr("Hľadá v súboroch")
    if nastroj == "WebSearch": return tr("Hľadá na webe")
    if nastroj == "WebFetch": return tr("Číta stránku na webe")
    if nastroj in ("Agent", "Task", "Workflow"): return tr("Rozdelil si prácu")
    if nastroj in ("TodoWrite", "TaskCreate", "TaskUpdate"): return tr("Plánuje postup")
    if str(nastroj).startswith("mcp__"): return tr("Používa {}", str(nastroj).split("__")[1].replace("_", " "))
    return tr("Pracuje")

def ziadost_popis(d):
    v = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}; n = str(d.get("tool_name") or "")
    p = str(v.get("command") or v.get("file_path") or v.get("url") or v.get("path") or "")
    if n == "Bash": t = texty.bezpecny(v.get("description"), 160) or tr("Chce spustiť príkaz")
    elif n in ("Edit", "Write", "MultiEdit", "NotebookEdit"): t = tr("Chce zmeniť {}", PurePath(p).name)
    elif n == "Read": t = tr("Chce čítať {}", PurePath(p).name)
    elif n == "WebFetch": t = tr("Chce otvoriť stránku na webe")
    elif n == "ExitPlanMode": t = tr("Plán je hotový, pozri si ho")
    else: t = tr("Chce použiť {}", n.split("__")[-1].replace("_", " ") if n.startswith("mcp__") else n)
    return t, p, n

class Stav:
    def __init__(self, projekty, pamat=None, nabeh=0):
        """nabeh = kedy sa zapol počítač; podľa toho sa povie, či prácu prerušilo vypnutie, alebo odhlásenie"""
        self.p, self.prace, self.pauza, self.siet, self.nabeh = projekty, {}, False, True, nabeh; cislo = lambda z, k: isinstance(z.get(k), (int, float))
        self.stare = {s: z for s, z in pamat.items() if isinstance(z, dict) and z.get("stav") in ("caka", "hotovo", "zlyhalo") and isinstance(z.get("text"), str) and cislo(z, "od") and cislo(z, "zmena")} if isinstance(pamat, dict) else {}
    def pamat(self):
        """čo sa po novom prihlásení nedá vyčítať zo zoznamu relácií: výsledok práce, znenie otázky a čo si človek zavrel"""
        return {**self.stare, **{w.id: {"stav": w.stav, "text": w.text, "moznosti": w.moznosti, "od": w.od, "zmena": w.zmena, "skryta": w.skryta, "vypadok": w.vypadok, "koniec": w.dohovorila} for w in self.prace.values() if w.stav in ("caka", "hotovo", "zlyhalo")}}
    # ------------------------------------------------------------ udalosti z hookov
    def _daj(self, sid, d, teraz):
        w = self.prace.get(sid)
        if w is None: w = self.prace[sid] = Praca(sid, od=teraz, prva=teraz)
        if isinstance(d.get("cwd"), str) and d["cwd"]: w.cwd = d["cwd"]
        return w
    def _nastav(self, w, stav, teraz, text=None, cin=None, moznosti=()):
        if stav != w.stav: w.od = teraz
        w.stav, w.zmena, w.udalost, w.skryta, w.moznosti, w.vypadok = stav, teraz, teraz, False, list(moznosti), False
        if text is not None: w.text = text
        if cin is not None: w.cinnost = cin
    def udalost(self, d, teraz):
        """spracuje udalosť; vráti prácu, ktorej sa týkala, alebo None"""
        e, sid = d.get("hook_event_name"), d.get("session_id")
        if not isinstance(e, str) or not isinstance(sid, str) or not sid: return None
        if e == "SessionEnd": return self.prace[sid] if self._drzi(sid, teraz) else self.prace.pop(sid, None)
        w = self._daj(sid, d, teraz); w.skoncil = e == "Stop" or w.skoncil and e == "Notification"; w.dohovorila = e in ("Stop", "StopFailure") or w.dohovorila and e == "Notification"
        if e in ("UserPromptSubmit", "Stop", "StopFailure", "Interrupt"): w.beziace.clear()
        elif e == "PreToolUse": w.beziace.add(str(d.get("tool_use_id")))
        elif e in ("PostToolUse", "PostToolUseFailure"): w.beziace.discard(str(d.get("tool_use_id")))
        if e == "UserPromptSubmit":
            w.nazov = w.nazov or texty.veta(texty.bezpecny(d.get("prompt"), 400), 90); w.ziadosti.clear(); self._nastav(w, "pracuje", teraz, "", tr("Číta zadanie"))
        elif e == "PreToolUse":
            v = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}
            if d.get("tool_name") == "AskUserQuestion":
                q = [x for x in v.get("questions") or [] if isinstance(x, dict)]; m = [str(o.get("label")) for o in (q[0].get("options") or []) if isinstance(o, dict)] if q else []
                self._nastav(w, "caka", teraz, texty.bezpecny(q[0].get("question"), 240) if q else tr("Má na teba otázku"), moznosti=m)
            elif not w.ziadosti: self._nastav(w, "pracuje", teraz, "", cinnost(d.get("tool_name"), v))
        elif e in ("PostToolUse", "PostToolUseFailure", "PreCompact", "SubagentStart"):
            if not w.ziadosti: self._nastav(w, "pracuje", teraz, "", tr("Upratuje si pamäť") if e == "PreCompact" else None)
        elif e == "Stop":
            w.ziadosti.clear(); m = d.get("last_assistant_message"); m = m if isinstance(m, str) else ""; bezi = [x for x in d.get("background_tasks") or [] if isinstance(x, dict)]
            q = texty.otazka(m)
            if q: self._nastav(w, "caka", teraz, q)
            elif bezi: self._nastav(w, "pracuje", teraz, "", texty.bezpecny(bezi[0].get("description"), 70) or tr("Čaká na úlohu"))
            else: self._nastav(w, "hotovo", teraz, texty.veta(m) or tr("Hotovo"), "")
        elif e == "StopFailure":
            w.ziadosti.clear(); c = str(d.get("error")); v = texty.vypadok(c, d.get("last_assistant_message"))
            if v: self._nastav(w, "caka", teraz, v); w.vypadok = True
            elif c in _LEN_CLOVEK: self._nastav(w, "caka", teraz, _LEN_CLOVEK[c])
            else: self._nastav(w, "zlyhalo", teraz, texty.veta(texty.bezpecny(d.get("last_assistant_message"), 400)) or tr("Práca sa skončila chybou"))
        elif e == "Interrupt": w.ziadosti.clear(); self._nastav(w, "", teraz, "", "")
        elif e == "Notification" and d.get("notification_type") in ("permission_prompt", "elicitation_dialog", "elicitation_url_dialog") and w.stav != "caka":
            self._nastav(w, "caka", teraz, texty.veta(texty.bezpecny(d.get("message"), 300)) or tr("Čaká na teba"))
        return w
    # ------------------------------------------------------------ odpoveď práci na pozadí
    def _drzi(self, sid, teraz): return sid in self.prace and teraz < self.prace[sid].drzana
    def odpisuje(self, sid, text, teraz):
        w = self.prace[sid]; w.otazka = (w.stav, w.text, w.moznosti, w.vypadok, w.dohovorila); w.skoncil = w.dohovorila = False; self._nastav(w, "pracuje", teraz, "", tr("Číta tvoju odpoveď")); w.drzana = teraz + DORUCENIE
    def odpis_zlyhal(self, sid, teraz):
        w = self.prace.get(sid)
        if w and w.otazka: s, t, m, v, k = w.otazka; w.drzana = 0; w.skoncil = True; self._nastav(w, s, teraz, t, "", m); w.vypadok, w.dohovorila = v, k
    # ------------------------------------------------------------ žiadosti o povolenie
    def ziadost(self, kluc, d, teraz):
        sid = d.get("session_id")
        if not isinstance(sid, str) or not sid: return None
        w = self._daj(sid, d, teraz); t, p, n = ziadost_popis(d); w.ziadosti[kluc] = {"id": kluc, "nastroj": n, "prikaz": p, "text": t}; self._nastav(w, "caka", teraz, t); return w
    def vybav(self, kluc, teraz):
        for w in self.prace.values():
            if w.ziadosti.pop(kluc, None):
                if w.ziadosti: w.text = next(iter(w.ziadosti.values()))["text"]
                else: self._nastav(w, "pracuje", teraz, "")
                return w
        return None
    # ------------------------------------------------------------ zoznam relácií (claude agents --json --all)
    def zoznam(self, relacie, teraz):
        videne = set()
        for r in relacie:
            if not isinstance(r, dict) or not isinstance(r.get("sessionId"), str): continue
            sid = r["sessionId"]; w = self.prace.get(sid); nova = w is None; stav, status, poz = r.get("state"), r.get("status"), r.get("kind") == "background"
            if poz and stav == "stopped":
                videne.add(sid)
                if not self._drzi(sid, teraz): self.prace.pop(sid, None)
                continue
            w = w or self._daj(sid, r, teraz); videne.add(sid); w.v_zozname = True; w.cwd = w.cwd or str(r.get("cwd") or ""); w.druh = "pozadie" if poz else "terminal"; w.bg = str(r.get("id") or "") if poz else ""
            if poz and isinstance(r.get("name"), str) and r["name"].strip(): w.nazov = texty.bezpecny(r["name"], 90)
            if nova and isinstance(r.get("startedAt"), (int, float)): w.od = min(teraz, r["startedAt"] / 1000) if r["startedAt"] > 1e11 else teraz
            if teraz - w.udalost < CERSTVE: continue
            if poz: cis = {"working": "pracuje", "blocked": "caka", "done": "hotovo", "failed": "zlyhalo"}.get(stav)
            else: cis = {"busy": "pracuje", "waiting": "caka"}.get(status)
            if status == "busy": w.skoncil = False
            if cis is None or cis == w.stav: continue
            if poz and w.skoncil and (cis == "pracuje" or cis == "hotovo" and w.stav == "caka") or w.vypadok and cis != "pracuje" or cis == "zlyhalo" and w.dohovorila and w.stav != "pracuje": continue
            z = self.stare.get(sid) if nova else None
            if z and z["text"] and (z["stav"] == cis or cis != "pracuje" and z.get("vypadok") or cis == "zlyhalo" and (z.get("koniec") or z.get("moznosti"))):
                w.stav, w.text, w.moznosti, w.od, w.zmena, w.skryta = z["stav"], z["text"], [str(m) for m in z.get("moznosti") or []], z["od"], z["zmena"], bool(z.get("skryta")); w.vypadok = bool(z.get("vypadok")); w.dohovorila = bool(z.get("koniec")) or cis == "zlyhalo"; continue
            if cis == "zlyhalo":          # proces zanikol bez slova; otázka s možnosťami platí ďalej, odpoveď prácu znova rozbehne
                cis, w.vypadok, w.dohovorila = "caka", not w.moznosti, True; w.ziadosti.clear()
                if w.vypadok: w.text = texty.prerusena("" if not nova else "vypnutie" if w.od < self.nabeh else "odhlasenie")
            if cis == "caka" and not w.text: w.text = {"permission prompt": tr("Potrebuje tvoje povolenie"), "sandbox request": tr("Chce prístup na internet")}.get(r.get("waitingFor"), tr("Čaká na tvoju odpoveď"))
            w.stav, w.zmena, w.skryta = cis, teraz, False
            if not nova: w.od = teraz
            if cis == "pracuje": w.text, w.vypadok, w.dohovorila = "", False, False; w.ziadosti.clear()
            if cis == "hotovo" and not w.text: w.text = tr("Hotovo")
        self.stare = {}
        for sid in [s for s, w in self.prace.items() if s not in videne and teraz - w.udalost > CERSTVE and (w.v_zozname or teraz - max(w.udalost, w.prva) > NOVA)]: del self.prace[sid]
    def skry(self, sid, teraz):
        w = self.prace.get(sid)
        if w: w.skryta = True
        return w
    # ------------------------------------------------------------ výsledok
    def prehlad(self, teraz):
        for sid in [s for s, w in self.prace.items() if w.stav in ("hotovo", "zlyhalo") and teraz - w.zmena > DEN]: del self.prace[sid]
        v = [w for w in self.prace.values() if w.stav and not w.skryta]
        caka = sorted((w for w in v if w.stav == "caka"), key=lambda w: w.od); prac = sorted((w for w in v if w.stav == "pracuje"), key=lambda w: -w.zmena); hot = sorted((w for w in v if w.stav in ("hotovo", "zlyhalo")), key=lambda w: -w.zmena)
        stav, prvy = ("stoji", (prac or caka or [None])[0]) if self.pauza else ("ty", caka[0]) if caka else ("claude", prac[0]) if prac else ("ticho", None)
        ps = {}
        for w in prac + caka: ps[self.p.nazov(w.cwd)] = "ty" if w.stav == "caka" else "claude"
        return {"stav": stav, "projekt": self.p.nazov(prvy.cwd) if prvy else "", "cinnost": (self._cinnost(prvy) if prvy.stav == "pracuje" else prvy.text) if prvy else "", "pocet": {"caka": len(caka), "pracuje": len(prac), "hotovo": sum(w.stav == "hotovo" for w in hot), "zlyhalo": sum(w.stav == "zlyhalo" for w in hot)},
                "pauza": self.pauza, "projekty_stav": ps, "zhrnutie": self._zhrnutie(len(prac), len(caka)), "prace": [self._von(w) for w in caka + prac + hot[:6]]}
    def _cinnost(self, w): return w.cinnost if self.siet or w.beziace or w.stav != "pracuje" else tr("Čaká na internet")
    def _von(self, w):
        return {"id": w.id, "bg": w.bg, "druh": w.druh, "projekt": self.p.nazov(w.cwd), "cwd": w.cwd, "nazov": w.nazov, "stav": w.stav, "text": w.text, "cinnost": self._cinnost(w), "vypadok": w.vypadok, "moznosti": w.moznosti[:4],
                "ziadost": next(iter(w.ziadosti.values()), None), "od": w.od, "zmena": w.zmena}
    def _zhrnutie(self, prac, caka):
        prace = lambda n: texty.pocet(n, "práca", "práce", "prác"); cakaju = lambda n: tvar(n, "čaká", "čakajú", "čaká")
        if self.pauza: return tr("Claude stojí") + (f", {prace(prac + caka)} {cakaju(prac + caka)}" if prac + caka else "")
        na = tr("jednej veci|dvoch veciach|troch veciach|štyroch veciach|piatich veciach").split("|")
        a = tr("Claude pracuje na {}", na[prac - 1] if prac <= len(na) else tr("{} veciach", prac)) if prac else ""
        b = tr("{} {} na teba", texty.pocet(caka, "", "", "").strip() if a else prace(caka).capitalize(), cakaju(caka)) if caka else ""
        return f"{a}, {b}" if a and b else a or b
