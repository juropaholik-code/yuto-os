import json
import os
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from pomoc import KOREN
from yuto.strazca import chce_spravcu
HOOK = KOREN / "system/usr/libexec/yuto/hook"

class Strazca(unittest.TestCase):
    def test_zachyti(self):
        for p in ("sudo dnf install x", "cd /tmp && sudo rm x", "echo x | sudo tee /etc/y", "FOO=1 sudo -E ls", "su -c 'ls'", "pkexec ls", "run0 ls", "doas ls", "(sudo ls)", "x=$(sudo cat /etc/shadow)", "env A=b sudo ls", "time sudo ls", "nohup sudo ls &", "/usr/bin/sudo ls", "true\nsudo ls", "if true; then sudo ls; fi", "`sudo ls`", "! sudo ls", "bash -c 'sudo ls'", "command sudo ls", "xargs sudo rm < x"):
            self.assertTrue(chce_spravcu(p), p)
    def test_nechyta_text(self):
        for p in ("echo sudo", "grep -rn sudo .", "git commit -m 'sudo fix'", "man sudo", "cat sudo.txt", "ls ~/sudo", "yuto spravca --dovod 'x' -- dnf install y", "echo 'cd && sudo ls'", "python3 su.py", "", "rg 'sudo|su' src", "which sudo"):
            self.assertFalse(chce_spravcu(p), p)
    def test_nedokonceny_prikaz_nespadne(self):
        for p in ("echo 'nedokoncene", 'sudo "x', "a\\", None, 5): chce_spravcu(p)

class Hook(unittest.TestCase):
    """hook ako skutočný program: nesmie nikdy zablokovať Claude Code"""
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); (Path(self.d.name) / "yuto").mkdir(); self.sock = Path(self.d.name) / "yuto/hook.sock"; self.prijate = []; self.srv = None
    def tearDown(self):
        if self.srv: self.srv.close()
        self.d.cleanup()
    def sluzba(self, odpoved=None, cakaj=0):
        self.srv = socket.socket(socket.AF_UNIX); self.srv.bind(str(self.sock)); self.srv.listen(8)
        def bez():
            while True:
                try: c, _ = self.srv.accept()
                except OSError: return
                b = b""
                while not b.endswith(b"\n"):
                    x = c.recv(65536)
                    if not x: break
                    b += x
                self.prijate.append(json.loads(b)); time.sleep(cakaj)
                try:
                    if odpoved is not None: c.sendall(json.dumps(odpoved).encode() + b"\n")
                except OSError: pass
                c.close()
        threading.Thread(target=bez, daemon=True).start()
    def spusti(self, d, **env):
        t = time.time(); r = subprocess.run([str(HOOK)], input=json.dumps(d) if not isinstance(d, str) else d, capture_output=True, text=True, timeout=20, env={**os.environ, "XDG_RUNTIME_DIR": self.d.name, "YUTO_KOREN": str(KOREN / "system/usr/lib/yuto"), **env}); return r, time.time() - t
    def test_bez_sluzby_mlci(self):
        for d in ({"hook_event_name": "Stop", "session_id": "a"}, {"hook_event_name": "PermissionRequest", "session_id": "a", "tool_name": "Bash", "tool_input": {}}, "nie json", ""):
            r, t = self.spusti(d); self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", "")); self.assertLess(t, 1.5)
    def test_posle_udalost_a_necaka(self):
        self.sluzba(None, 5); r, t = self.spusti({"hook_event_name": "Stop", "session_id": "a", "last_assistant_message": "é"}, YUTO_KARTA="k1"); self.assertEqual(r.stdout, ""); self.assertLess(t, 1.5)
        time.sleep(.1); self.assertEqual(self.prijate[0]["last_assistant_message"], "é"); self.assertEqual(self.prijate[0]["yuto_karta"], "k1")
    def test_povolenie_vrati_rozhodnutie(self):
        r_ = {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow"}}}; self.sluzba(r_, .3); r, t = self.spusti({"hook_event_name": "PermissionRequest", "session_id": "a", "tool_name": "Bash", "tool_input": {"command": "x"}}); self.assertEqual(json.loads(r.stdout), r_); self.assertGreater(t, .3)
    def test_povolenie_bez_rozhodnutia_mlci(self):
        self.sluzba({}, 0); r, _ = self.spusti({"hook_event_name": "PermissionRequest", "session_id": "a", "tool_name": "Bash", "tool_input": {}}); self.assertEqual(r.stdout, "")
    def test_sudo_zamietne_s_navodom_aj_bez_sluzby(self):
        r, _ = self.spusti({"hook_event_name": "PreToolUse", "session_id": "a", "tool_name": "Bash", "tool_input": {"command": "sudo dnf install gimp"}}); o = json.loads(r.stdout)["hookSpecificOutput"]; self.assertEqual(o["permissionDecision"], "deny"); self.assertIn("yuto spravca", o["permissionDecisionReason"])
    def test_velky_vstup(self):
        self.sluzba(None); r, t = self.spusti({"hook_event_name": "PreToolUse", "session_id": "a", "tool_name": "Write", "tool_input": {"file_path": "/x", "content": "a" * 3_000_000}}); time.sleep(.2); self.assertEqual(self.prijate[0]["tool_input"]["file_path"], "/x"); self.assertLess(len(json.dumps(self.prijate[0])), 20000)
if __name__ == "__main__": unittest.main()
