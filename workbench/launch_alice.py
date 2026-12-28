#!/usr/bin/env python3
"""Alice cold start on Windows and Linux: model, bridge, browser.

Reads alice-config.json (written by install): AMD cards get
OLLAMA_VULKAN=1 so Ollama uses the card instead of silently falling
to CPU; NVIDIA CUDA needs nothing. Portable Ollama fetched by the
installer is used when no system ollama is on PATH.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from sizing import ollama_env  # noqa: E402
WIN = sys.platform.startswith("win")


def up(url):
    try:
        urllib.request.urlopen(url, timeout=2)
        return True
    except Exception:
        return False


def spawn(cmd, env_extra, log_name):
    env = dict(os.environ, **env_extra)
    os.makedirs(os.path.join(ROOT, "bridge"), exist_ok=True)
    log = open(os.path.join(ROOT, "bridge", log_name), "ab")
    if os.path.getsize(os.path.join(ROOT, "bridge", log_name)) > 5242880:
        log.close()
        os.replace(os.path.join(ROOT, "bridge", log_name),
                   os.path.join(ROOT, "bridge", log_name + ".1"))
        log = open(os.path.join(ROOT, "bridge", log_name), "ab")
    kwargs = dict(stdout=log, stderr=log, stdin=subprocess.DEVNULL, env=env, cwd=ROOT)
    if WIN:
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | 0x00000008
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen(cmd, **kwargs)


def ollama_exe(config):
    for cand in (config.get("ollama_path"),
                 os.path.join(ROOT, "ollama", "ollama.exe" if WIN else "ollama"),
                 shutil.which("ollama")):
        if cand and os.path.isfile(cand):
            return cand
    return "ollama"


def stop():
    """Close Alice properly: empty the GPU, then stop the bridge.

    Ollama itself is left running but with nothing loaded, so the
    card goes quiet; the next launch/turn reloads on demand.
    """
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8081/api/shutdown", data=b"{}",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            print(r.read().decode("utf-8", "replace"))
    except Exception:
        # Bridge already down: still empty the GPU directly.
        try:
            with urllib.request.urlopen(
                    "http://127.0.0.1:11434/api/ps", timeout=3) as r:
                import json as _json
                names = [m.get("name") for m in
                         _json.loads(r.read().decode()).get("models", [])]
            for name in names:
                if not name:
                    continue
                req = urllib.request.Request(
                    "http://127.0.0.1:11434/api/generate",
                    data=json.dumps({"model": name,
                                     "keep_alive": 0}).encode(),
                    headers={"Content-Type": "application/json"})
                urllib.request.urlopen(req, timeout=15).read()
            print("Alice bridge was already closed. GPU unloaded.")
        except Exception:
            print("Alice and Ollama are already closed. GPU quiet.")
    return 0


def main():
    if "--stop" in sys.argv:
        return stop()
    config = {}
    try:
        with open(os.path.join(ROOT, "alice-config.json")) as f:
            config = json.load(f)
    except (OSError, ValueError):
        pass
    if not up("http://127.0.0.1:11434/api/tags"):
        # OLLAMA_KEEP_ALIVE: any model (Alice turn or a CLI
        # `ollama run` in a terminal) unloads itself 2 minutes
        # after its last use, so closing the terminal/window
        # leaves the GPU empty instead of resident for 5+.
        env = {"OLLAMA_HOST": "127.0.0.1:11434",
               "OLLAMA_KEEP_ALIVE": os.environ.get("ALICE_KEEP_ALIVE", "2m"),
               **ollama_env(config.get("vendor", ""))}
        if config.get("models_dir"):
            env["OLLAMA_MODELS"] = config["models_dir"]
        spawn([ollama_exe(config), "serve"], env, "ollama.log")
        for _ in range(40):
            if up("http://127.0.0.1:11434/api/tags"):
                break
            time.sleep(0.5)
    if not up("http://127.0.0.1:8081/api/health"):
        spawn([sys.executable, os.path.join(ROOT, "bridge", "alice_bridge.py")],
              {}, "bridge.log")
        for _ in range(40):
            if up("http://127.0.0.1:8081/api/health"):
                break
            time.sleep(0.5)
    if "--no-open" not in sys.argv:
        webbrowser.open("http://127.0.0.1:8081")
    return 0


if __name__ == "__main__":
    sys.exit(main())
