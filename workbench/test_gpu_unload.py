"""GPU unloaded when Alice/terminal closed (Elaina 2026-12-27).

Keep-alive 2m on every chat turn + launcher-spawned Ollama, unload
all on bridge close (signal/atexit), loopback-only /api/unload and
/api/shutdown close hook behind launch_alice.py --stop.
"""
import json, os, signal, subprocess, sys, threading, time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "bridge"))
import alice_bridge as bridge


def read(*p):
    return open(os.path.join(HERE, *p), encoding="utf-8").read()


class FakeOllama:
    def __init__(self):
        self.loaded = ["anubis:test", "rocinante:test"]
        self.unload_calls = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _json(self, obj):
                body = json.dumps(obj).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.path == "/api/ps":
                    self._json({"models": [{"name": n} for n in outer.loaded]})
                else:
                    self._json({"models": []})

            def do_POST(self):
                data = json.loads(self.rfile.read(
                    int(self.headers.get("Content-Length") or 0)) or b"{}")
                if self.path == "/api/generate" and data.get("keep_alive") == 0:
                    outer.unload_calls.append(data.get("model"))
                    if data.get("model") in outer.loaded:
                        outer.loaded.remove(data["model"])
                self._json({"done": True})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


def test_keep_alive_and_unload_all():
    assert bridge.KEEP_ALIVE == "2m"
    fake = FakeOllama()
    old = bridge.OLLAMA
    bridge.OLLAMA = fake.url
    try:
        assert bridge._unload_other_models("anubis:test") == ["rocinante:test"]
        assert fake.loaded == ["anubis:test"]
        assert bridge._unload_models() == ["anubis:test"]
        assert fake.loaded == [] and bridge._loaded_models() == []
    finally:
        bridge.OLLAMA = old
        fake.server.shutdown()


def test_wiring_in_source():
    src = read("bridge", "alice_bridge.py")
    assert '"keep_alive": KEEP_ALIVE' in src          # every chat turn
    assert "atexit.register(_unload_models)" in src   # normal close
    assert "signal.SIGTERM" in src and "signal.SIGINT" in src
    assert '"/api/unload", "/api/shutdown"' in src
    assert "this machine only" in src                 # LAN cannot stop her
    launch = read("launch_alice.py")
    assert '"OLLAMA_KEEP_ALIVE"' in launch            # CLI models too
    assert '"--stop" in sys.argv' in launch
    assert "/api/shutdown" in launch


def _post(url):
    req = urllib.request.Request(url, data=b"{}",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())


def test_bridge_close_hooks_live():
    fake = FakeOllama()
    env = dict(os.environ, ALICE_OLLAMA=fake.url, ALICE_PORT="18081")
    proc = subprocess.Popen(
        [sys.executable, os.path.join(HERE, "bridge", "alice_bridge.py")],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen("http://127.0.0.1:18081/api/health",
                                       timeout=1)
                break
            except Exception:
                time.sleep(0.25)
        out = _post("http://127.0.0.1:18081/api/unload")
        assert out["ok"] and out["loaded"] == [] and fake.loaded == []
        # Reload one, then close the bridge: GPU must empty on exit.
        fake.loaded = ["anubis:test"]
        out = _post("http://127.0.0.1:18081/api/shutdown")
        assert out["loaded"] == []
        proc.wait(timeout=10)
        assert fake.loaded == []
    finally:
        if proc.poll() is None:
            proc.kill()
        fake.server.shutdown()


def test_sigterm_unloads_live():
    fake = FakeOllama()
    env = dict(os.environ, ALICE_OLLAMA=fake.url, ALICE_PORT="18082")
    proc = subprocess.Popen(
        [sys.executable, os.path.join(HERE, "bridge", "alice_bridge.py")],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen("http://127.0.0.1:18082/api/health",
                                       timeout=1)
                break
            except Exception:
                time.sleep(0.25)
        proc.send_signal(signal.SIGTERM)
        proc.wait(timeout=10)
        assert fake.loaded == [], fake.loaded
    finally:
        if proc.poll() is None:
            proc.kill()
        fake.server.shutdown()
