#!/usr/bin/python3 -I
"""Vymyslené Messages API na 127.0.0.1: skutočný Claude Code sa s ním rozpráva podľa scenára, von nejde nič."""
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def t(x): return {"type": "text", "text": x}
def n(meno, **v): return {"type": "tool_use", "id": f"toolu_{time.time_ns()}", "name": meno, "input": v}
# slovo v zadaní → odpovede jedna po druhej
SCENARE = {
 "filter": [[t("Pozriem filter podľa triedy a spravím rovnaký."), n("Read", file_path="/var/home/yuto/Projekty/Rozvrh/Filter.tsx")],
            [t("Pridám výber učebne."), n("Edit", file_path="/var/home/yuto/Projekty/Rozvrh/Filter.tsx", old_string="const hodiny = vsetky.filter(jeTrieda)", new_string="const [ucebna, setUcebna] = useState(null)\nconst hodiny = vsetky\n  .filter(jeTrieda)\n  .filter(h => !ucebna || h.ucebna === ucebna)")],
            [t("V rozvrhu pribudol filter podľa učebne.\n\nVýber si pamätá, kým stránku nezavrieš.")]],
 "testy": [[n("Bash", command="npm install --save-dev vitest", description="Doinštaluje nástroj na testy")], [t("Testy sú pripravené, spustíš ich cez `npm test`.")]],
 "suplovanie": [[n("AskUserQuestion", questions=[{"question": "Má sa suplovanie ukazovať aj rodičom, alebo len učiteľom?", "header": "Suplovanie", "multiSelect": False, "options": [{"label": "Aj rodičom", "description": "Uvidia ho v rozvrhu"}, {"label": "Len učiteľom", "description": "Rodičia ho neuvidia"}]}])], [t("Hotovo, suplovanie sa ukazuje podľa tvojho výberu.")]],
 "sudo": [[n("Bash", command="sudo dnf install gimp", description="Inštaluje GIMP")], [t("Skúsim to správne, cez yuto spravca."), n("Bash", command='yuto spravca --dovod "Aby si mohol tlačiť na tlačiarni v pracovni" -- systemctl enable --now cups', description="Zapne tlač")], [t("Tlač je zapnutá.")]],
 "adresy": [[t("Presmerovanie je pripravené, ešte som ho nezapol.\n\nMám staré adresy presmerovať na nové?")]],
 "miesto": [[t("Pozriem recept systému."), n("Read", file_path="/var/home/yuto/Projekty/System/Containerfile")],
           [t("Pridám do receptu jeden balík."), n("Edit", file_path="/var/home/yuto/Projekty/System/Containerfile", old_string="# Kontrola na záver", new_string="RUN dnf -y install ncdu && dnf clean all\n\n# Kontrola na záver")],
           [t("Postavím z neho novú verziu."), n("Bash", command='yuto postav "Prehľad miesta na disku v termináli"', description="Stavia novú verziu systému", timeout=600000)],
           [t("Príkaz ncdu je v novej verzii systému. Spustí sa po reštarte.")]],
 "pokazene": [[t("Pridám do receptu balík."), n("Edit", file_path="/var/home/yuto/Projekty/System/Containerfile", old_string="# Kontrola na záver", new_string="RUN dnf -y install takybaliknieje && dnf clean all\n\n# Kontrola na záver")],
           [t("Postavím z neho novú verziu."), n("Bash", command='yuto postav "Balík, ktorý neexistuje"', description="Stavia novú verziu systému", timeout=600000)],
           [t("Taký balík vo Fedore nie je. Systém ostal, ako bol.")]],
 "dlho": [[n("Bash", command="sleep 60", description="Overuje filter v prehliadači")], [t("Filter funguje aj v prehliadači.")]],
}
INE = [[t("Dobre, hotovo.")]]
ZAMIETNUTE = {"sudo": [t("Tlač ostala vypnutá, povolenie neprešlo.")], "miesto": [t("Systém sa nezmenil, povolenie neprešlo.")]}

def text(m): c = m.get("content"); return c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if x.get("type") == "text")
def odpoved(d):
    if "THE FOUR STATES" in json.dumps(d.get("system", "")): # malý model posudzuje, či práca na pozadí skončila
        k = text(d["messages"][-1]).strip(); pyta = k.endswith("?"); return [t(json.dumps({"state": "blocked" if pyta else "done", "detail": k.splitlines()[-1][:80], "tempo": "blocked" if pyta else "idle", "needs": k.splitlines()[-1] if pyta else "", "output": {}}, ensure_ascii=False))]
    if not d.get("tools"): return [t('{"title": "Skúška", "isNewTopic": true}' if "json" in json.dumps(d.get("system", "")).lower() else "Skúška")]
    m = d["messages"]; i = max((i for i, x in enumerate(m) if x["role"] == "user" and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in (x["content"] if isinstance(x["content"], list) else []))), default=0)
    z = text(m[i]).split("</system-reminder>")[-1].lower(); k = next((k for k in SCENARE if k in z), ""); s = SCENARE.get(k, INE); krok = sum(x["role"] == "assistant" for x in m[i:])
    if k in ZAMIETNUTE and ("nepovolil" in json.dumps(m[-1], ensure_ascii=False) or "nepodarilo overiť" in json.dumps(m[-1], ensure_ascii=False)): return ZAMIETNUTE[k]
    return s[min(krok, len(s) - 1)]

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, f, *a): print(self.command, self.path, a[1] if len(a) > 1 else "", flush=True)
    def json(self, o, kod=200): b = json.dumps(o).encode(); self.send_response(kod); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.json({"data": []} if "/v1/models" in self.path else {}, 200 if "/v1/models" in self.path else 404)
    def do_HEAD(self): self.send_response(200); self.send_header("content-length", "0"); self.end_headers()
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or "{}")
        if "count_tokens" in self.path: return self.json({"input_tokens": 1200})
        if "/v1/messages" not in self.path: return self.json({}, 404)
        o = odpoved(d); stop = "tool_use" if any(x["type"] == "tool_use" for x in o) else "end_turn"; u = {"input_tokens": 1200, "output_tokens": 60, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
        m = {"id": f"msg_{time.time_ns()}", "type": "message", "role": "assistant", "model": d.get("model", "skuska"), "content": [], "stop_reason": None, "stop_sequence": None, "usage": u}
        if not d.get("stream"): return self.json(m | {"content": o, "stop_reason": stop})
        self.send_response(200); self.send_header("content-type", "text/event-stream"); self.send_header("connection", "close"); self.end_headers(); self.close_connection = True
        def p(e, x): self.wfile.write(f"event: {e}\ndata: {json.dumps({'type': e, **x}, ensure_ascii=False)}\n\n".encode()); self.wfile.flush()
        p("message_start", {"message": m})
        for i, b in enumerate(o):
            if b["type"] == "text":
                p("content_block_start", {"index": i, "content_block": {"type": "text", "text": ""}})
                for s in b["text"].split(" "): p("content_block_delta", {"index": i, "delta": {"type": "text_delta", "text": s + " "}}); time.sleep(.02)
            else:
                p("content_block_start", {"index": i, "content_block": {**b, "input": {}}}); p("content_block_delta", {"index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"], ensure_ascii=False)}})
            p("content_block_stop", {"index": i})
        p("message_delta", {"delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 60}}); p("message_stop", {})

ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8787), H).serve_forever()
