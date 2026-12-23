#!/usr/bin/python3 -I
"""Naplní plochu vymyslenými prácami cez skutočný hook, tak ako by to urobil Claude Code. Názvy sú z návrhu."""
import json, os, subprocess, sys, time
from pathlib import Path
DOM = Path.home(); P = DOM / "Projekty"; HOOK = "/usr/libexec/yuto/hook"; ZOZ = DOM / ".skuska/agents.json"
def hook(e, sid, projekt, cakaj=True, **d):
    p = subprocess.Popen([HOOK], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); p.stdin.write(json.dumps({"hook_event_name": e, "session_id": sid, "cwd": str(P / projekt), **d})); p.stdin.close()
    if cakaj: p.wait()
    return p
def relacia(sid, projekt, meno, stav, pred=0): return {"cwd": str(P / projekt), "kind": "background", "startedAt": int((time.time() - pred) * 1000), "id": sid[:8], "state": stav, "sessionId": sid, "name": meno}
def zoznam(*r): ZOZ.parent.mkdir(exist_ok=True); ZOZ.write_text(json.dumps(list(r)))
def karty(*k): c = DOM / ".config/yuto/karty.json"; c.parent.mkdir(parents=True, exist_ok=True); c.write_text(json.dumps({"karty": list(k)}))

def priprav():
    for n in ("Web obchod", "Rozvrh", "Fotky", "System"): (P / n).mkdir(parents=True, exist_ok=True)
    for n in ("Faktúry", "Dokumenty/Faktúry 2026", "Dokumenty/Škola", "Obrázky/Leto", "Stiahnuté"): (DOM / n).mkdir(parents=True, exist_ok=True)
    for i in range(6): (DOM / "Dokumenty/Faktúry 2026" / f"Faktúra {i + 1:02}.pdf").touch()
    (DOM / ".claude").mkdir(exist_ok=True); karty("Domov", "Web obchod", "Rozvrh"); zoznam()
def ticho(): zoznam()
def pracuje():
    zoznam(relacia("aaaa1111-0", "Web obchod", "Oprav košík na mobile", "working", 840))
    hook("UserPromptSubmit", "aaaa1111-0", "Web obchod", prompt="Oprav košík na mobile"); hook("PreToolUse", "aaaa1111-0", "Web obchod", tool_name="Edit", tool_input={"file_path": "/x/kosik.tsx"})
def tah():
    zoznam(relacia("aaaa1111-0", "Web obchod", "Oprav košík na mobile", "working", 840), relacia("bbbb2222-0", "Rozvrh", "Pridaj suplovanie", "blocked", 300), relacia("cccc3333-0", "Fotky", "Uprac fotky z leta", "done", 4000))
    hook("UserPromptSubmit", "aaaa1111-0", "Web obchod", prompt="Oprav košík na mobile"); hook("PreToolUse", "aaaa1111-0", "Web obchod", tool_name="Edit", tool_input={"file_path": "/x/kosik.tsx"})
    hook("UserPromptSubmit", "cccc3333-0", "Fotky", prompt="Uprac fotky z leta"); hook("Stop", "cccc3333-0", "Fotky", last_assistant_message="Fotky z leta sú roztriedené podľa miest do 14 priečinkov.\n\nNič som nezmazal.")
    hook("UserPromptSubmit", "bbbb2222-0", "Rozvrh", prompt="Pridaj suplovanie"); hook("PermissionRequest", "bbbb2222-0", "Rozvrh", False, tool_name="AskUserQuestion", tool_input={"questions": [{"question": "Má sa suplovanie ukazovať aj rodičom, alebo len učiteľom?", "header": "Kto", "multiSelect": False, "options": [{"label": "Aj rodičom"}, {"label": "Len učiteľom"}]}]})
def povolenie(): tah(); hook("PermissionRequest", "aaaa1111-0", "Web obchod", False, tool_name="Bash", tool_input={"command": "npm install --save-dev vitest", "description": "Doinštaluje nástroj na testy"})
globals()[sys.argv[1]]()
