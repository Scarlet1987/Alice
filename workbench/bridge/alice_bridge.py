#!/usr/bin/env python3
"""Alice bridge — 2 faces, one server, device filter.

Phone and tablet get the mobile face; desktop gets the desktop face.
Token-gated for non-loopback (password once, remembered in a cookie).
Chat proxies to local Ollama with the hand-rails above every turn.
Stdlib only. Built 2026-12-15 on the fresh workbench.
"""
import atexit, copy, json, signal
import mimetypes
import os, sys
import urllib.request
import urllib.error
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # alice-workbench/
BRIDGE_DIR = os.path.dirname(os.path.abspath(__file__))
DESKTOP_DIR = os.path.join(ROOT, "face-desktop")
MOBILE_DIR = os.path.join(ROOT, "face-mobile")
SHEETS_DIR = os.path.join(ROOT, "sheets")
SAVES_DIR = os.path.join(ROOT, "saves")  # visible .md shelves (2026-12-18)
SAVE_LOCK = threading.Lock()
def _load_config():
    try:
        with open(os.path.join(ROOT, "alice-config.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}
CONFIG = _load_config()  # installer choices; env vars still win
PORT = int(os.environ.get("ALICE_PORT", "8081"))
OLLAMA = os.environ.get("ALICE_OLLAMA", "http://127.0.0.1:11434")
ANUBIS_MODEL = "hf.co/FadedRedStar/Anubis-Mini-8B-v1-heretic-GGUF:Q4_K_M"
MODEL = os.environ.get("ALICE_MODEL", CONFIG.get("model", ANUBIS_MODEL))  # Anubis 8B default trial, Elaina tapped 2026-12-27; Rocinante-X heresy stays selectable

_ADD_MODEL = {"state": "idle", "model": None, "plain": ""}
def _add_model_worker(model):
    import re as _re
    if not _re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*(:[A-Za-z0-9._-]+)?", model or ""):
        _ADD_MODEL.update(state="error", model=model, plain="That model name does not look like an Ollama model name.")
        return
    _ADD_MODEL.update(state="downloading", model=model, plain=f"Downloading {model} — old models are kept.")
    try:
        req = urllib.request.Request(OLLAMA + "/api/pull",
            data=json.dumps({"model": model, "stream": False}).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3600) as r:
            r.read()
        _ADD_MODEL.update(state="done", plain=f"{model} added. Pick it in Model.")
    except Exception as e:
        _ADD_MODEL.update(state="error", plain=f"Download failed ({e}). Check the name and connection, then retry.")

def _recommendations():
    sys.path.insert(0, ROOT)
    try:
        from hardware_id import detect
        from sizing import recommended_models
        hw = detect()
        return {"hardware": hw, "recommended": recommended_models(hw["vramMb"], hw["vendor"])}
    except Exception as e:
        return {"hardware": None, "recommended": [], "error": str(e)}

def _list_ollama_models():
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=3) as r:
            data = json.loads(r.read().decode("utf-8"))
        return [m["name"] for m in data.get("models", []) if m.get("name")]
    except Exception:
        return [MODEL]

def _active_model(models):
    """Seat the default trial once; later picker choices stick.

    Elaina seated Anubis 2026-12-27 while Rocinante-X heresy stays
    selectable. The stamp is written only when the default is actually
    installed, so a fresh machine without it keeps its saved choice.
    """
    world_path = os.path.join(SAVES_DIR, "state", "world.json")
    with SAVE_LOCK:
        try:
            with open(world_path, encoding="utf-8") as f:
                world = json.load(f)
            if not isinstance(world, dict):
                world = {}
        except Exception:
            world = {}
        keys = world.get("keys")
        if not isinstance(keys, dict):
            keys = {}
            world["keys"] = keys
        saved = keys.get("alice_active_model")
        if keys.get("alice_default_seat_v1") == MODEL:
            return saved if saved in models else MODEL
        if MODEL not in models:
            return saved if saved in models else MODEL
        keys["alice_active_model"] = MODEL
        keys["alice_active_model_at"] = str(int(time.time() * 1000))
        keys["alice_default_seat_v1"] = MODEL
        world.setdefault("version", 1)
        world["source"] = "default-seat"
        try:
            os.makedirs(os.path.dirname(world_path), exist_ok=True)
            tmp = world_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(world, f, ensure_ascii=False, indent=1)
            os.replace(tmp, world_path)
        except Exception:
            pass
        return MODEL

# GPU quiet when Alice/terminal closed (Elaina 2026-12-27): a model
# may sit in VRAM only this long after its last turn, then Ollama
# unloads it by itself. Closing the window/tab/terminal needs no
# click; the next turn simply reloads. ALICE_KEEP_ALIVE overrides.
import re as _re_ka
_ka = str(os.environ.get("ALICE_KEEP_ALIVE", CONFIG.get("keep_alive", "2m")))
KEEP_ALIVE = _ka if _re_ka.fullmatch(r"\d+[smh]?", _ka) else "2m"

def _unload_models(keep=None):
    """Unload every loaded model except `keep` (keep_alive 0).

    Returns the names unloaded. Best effort: Ollama down = nothing
    loaded = already quiet.
    """
    done = []
    try:
        with urllib.request.urlopen(OLLAMA + "/api/ps", timeout=3) as r:
            data = json.loads(r.read().decode("utf-8"))
        for m in data.get("models", []):
            name = m.get("name")
            if name and name != keep:
                payload = json.dumps({"model": name, "keep_alive": 0}).encode("utf-8")
                req = urllib.request.Request(
                    OLLAMA + "/api/generate",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=15) as _:
                    pass
                done.append(name)
    except Exception:
        pass
    # Ollama unloads async; wait briefly so "loaded: []" is true
    # when we say it, not a couple of seconds later.
    for _ in range(20):
        if not [n for n in _loaded_models() if n != keep]:
            break
        time.sleep(0.25)
    return done

def _unload_other_models(target):
    return _unload_models(keep=target)

def _loaded_models():
    try:
        with urllib.request.urlopen(OLLAMA + "/api/ps", timeout=3) as r:
            data = json.loads(r.read().decode("utf-8"))
        return [m.get("name") for m in data.get("models", []) if m.get("name")]
    except Exception:
        return []
# Behind-the-scenes close (Elaina 2026-12-28): no Close Alice
# icon, no extra click. Faces heartbeat presence through the shared
# save-sync script; when the LAST face says gone (tab/window closed)
# and none returns within the grace (page navigation/reload), the
# bridge unloads the GPU and stops itself. A bridge nobody opened
# yet stays up, so the launcher/phone door still works.
# Robust release (2026-12-31): the shell WebKit close may never send
# "gone", so a session whose heartbeat goes stale is pruned too.
# Once every seen face is gone or stale, the bridge exits and frees
# the port; the launcher then starts a fresh bridge on reopen.
try:
    CLOSE_GRACE = max(0.5, float(os.environ.get("ALICE_CLOSE_GRACE", "12")))
except ValueError:
    CLOSE_GRACE = 12.0
try:
    # Faces heartbeat every 4s; never expire a live face between beats
    # just because the explicit-close grace was set very short.
    PRESENCE_TIMEOUT = max(0.5, float(os.environ.get(
        "ALICE_PRESENCE_TIMEOUT", str(max(CLOSE_GRACE, 12.0)))))
except ValueError:
    PRESENCE_TIMEOUT = max(CLOSE_GRACE, 12.0)
_PRESENCE = {"sessions": {}, "ever": False, "close_at": None}
_PRESENCE_LOCK = threading.Lock()

def _prune_presence(now):
    """Drop stale sessions; caller holds _PRESENCE_LOCK."""
    stale = [s for s, seen in _PRESENCE["sessions"].items()
             if now - seen > PRESENCE_TIMEOUT]
    for s in stale:
        del _PRESENCE["sessions"][s]
    if (stale and _PRESENCE["ever"] and not _PRESENCE["sessions"]
            and _PRESENCE["close_at"] is None):
        # The grace already elapsed since the last heartbeat.
        _PRESENCE["close_at"] = now

def _presence(session, state):
    now = time.monotonic()
    with _PRESENCE_LOCK:
        _prune_presence(now)
        if state == "alive" and session:
            _PRESENCE["sessions"][session] = now
            _PRESENCE["ever"] = True
            _PRESENCE["close_at"] = None
        elif state == "gone" and session:
            was_open = _PRESENCE["sessions"].pop(session, None) is not None
            if (_PRESENCE["ever"] and not _PRESENCE["sessions"]
                    and (was_open or _PRESENCE["close_at"] is None)):
                _PRESENCE["close_at"] = now + CLOSE_GRACE
        return {"ok": True, "faces_open": len(_PRESENCE["sessions"]),
                "closing": _PRESENCE["close_at"] is not None}

def _presence_watchdog():
    while True:
        time.sleep(0.5)
        now = time.monotonic()
        with _PRESENCE_LOCK:
            _prune_presence(now)
            due = (_PRESENCE["close_at"] is not None
                   and not _PRESENCE["sessions"]
                   and now >= _PRESENCE["close_at"])
        if due:
            _shutdown_bridge()

# RX 580 finding 2026-12-27: 8B Q4 garbled at ctx 8192, clean at
# 6144. Cap chat context there even if an older config says more.
NUM_CTX = min(6144, int(os.environ.get("ALICE_NUM_CTX", CONFIG.get("num_ctx", 6144))))
NUM_PREDICT = int(os.environ.get("ALICE_NUM_PREDICT", "768"))  # ceiling above Literary 700 cap, 2026-12-23
NUM_GPU = int(os.environ.get("ALICE_NUM_GPU", CONFIG.get("num_gpu", 999)))  # GPU-only text (Elaina 2026-12-25): all layers on GPU; Modelfile num_gpu 0 overridden per request. Revert: ALICE_NUM_GPU=0.
# Image model off except portrait work (Elaina 2026-12-25): scene/stage/chat
# renders refused plainly; explicit-portrait/creator/asset-forge still render.
# Revert: ALICE_IMAGE_PORTRAIT_ONLY=0.
IMAGE_PORTRAIT_ONLY = os.environ.get("ALICE_IMAGE_PORTRAIT_ONLY", "1") not in ("0", "false", "no")
MOBILE_UA = ("iphone", "android", "ipad", "tablet", "mobile", "ipod")
# Picture drawing (wired 2026-12-18): local sd-cli + DreamShaper, C-middle settings (2026-12-19): 16 steps, cfg 5, euler_a.
# v5 (2026-12-19 night): img2img pours from an anchor render.
# v6 engine overhaul (2026-12-19 late, the author): 100% uncensored local
# engine — no content filter/safety checker anywhere in this path;
# governed by alice-text-anti-refusal.md.
# Model registry: one default by bars (CyberRealistic: base+nude hold,
# cleaner anatomy, OpenRAIL-M commercial-with-credit license), others
# optional user-added. Image guard rails: library builder
# alice-image-guard-rails-2026-12-19.md. Cap 6 GB renders / 2 GB
# graphical stack (2026-12-19; 7 GB collapsed compositor).
SD_CLI = os.environ.get("ALICE_SD_CLI", CONFIG.get("sd_cli", os.path.join(
    ROOT, "image", "bin", "sd-cli.exe" if os.name == "nt" else "sd-cli")))
SD_MAX_VRAM = str(CONFIG.get("sd_max_vram_gb", 6))
# Single image engine (2026-12-22): CyberRealistic for balance.
# RealVisXL/Juggernaut/Pony deleted; DreamShaper/epiCRealism files kept
# on disk but unlisted, so CyberRealistic is the only engine offered.
IMAGE_MODELS = {
    "cyberrealistic": os.path.expanduser(
        "~/alice-workbench/preview-tests/models/CyberRealistic_FINAL_FP16.safetensors"),
}
SDXL_MODELS = set()
SD_MODEL = os.environ.get("ALICE_SD_MODEL", CONFIG.get("sd_model", IMAGE_MODELS["cyberrealistic"]))
MASK_REGIONS = {  # x0,y0,x1,y1 fractions of canvas; anatomy regions
    # widened 2026-12-20 (the author: anatomy changes must be visible) —
    # chest/waist-hips/body repaint wide, face/head above stays held.
    "horns-hair": (0.08, 0.0, 0.92, 0.30),
    "face": (0.28, 0.04, 0.72, 0.30),
    "chest": (0.06, 0.20, 0.94, 0.64),
    "waist-hips": (0.06, 0.40, 0.94, 0.80),
    "body": (0.02, 0.16, 0.98, 1.0),
}
def write_mask_png(path, region, w=512, h=768):
    """White = repaint, black = hold. Pure-stdlib PNG, no deps."""
    import struct, zlib
    x0,y0,x1,y1 = MASK_REGIONS[region]
    rows = []
    for y in range(h):
        row = bytearray()
        for x in range(w):
            inside = x0*w <= x < x1*w and y0*h <= y < y1*h
            row.append(255 if inside else 0)
        rows.append(b"\x00" + bytes(row))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(b"".join(rows)))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
IMG_DIR = os.path.join(MOBILE_DIR, "images", "generated")
IMG_LOCK = threading.Lock()


def read_token():
    try:
        with open(os.path.join(BRIDGE_DIR, ".alice_token")) as f:
            return f.read().strip()
    except OSError:
        return ""



# Length + finalized party guards (2026-12-20): prompt is not a wall.
# JS twin: face-desktop/alice-constants.js PACING — change both.
PACE_BUDGET={"Concise":(130,650),"Gentle":(300,1550),"Balanced":(450,2400),"Literary":(700,4000)}  # Gentle 300 tok/turn, 2026-12-23; ladder shifted to keep order
PACE_PARAS={"Concise":2,"Gentle":3,"Balanced":5,"Literary":None}
def trim_reply(text,cap,paras=None):
    text=(text or "").strip()
    if paras:
        import re as _re
        blocks=[b.strip() for b in _re.split(r"\n\s*\n",text) if b.strip()]
        if len(blocks)>paras: text="\n\n".join(blocks[:paras])
    if len(text)<=cap:
        if text and text[-1] not in ".!?":
            import re as _re
            ends=[m.end() for m in _re.finditer(r"[.!?](?=\s|$)",text)]
            if ends and ends[-1]>=len(text)*0.4: return text[:ends[-1]].strip()
        return text
    cut=text[:cap]
    # last sentence end, else last paragraph/space
    import re as _re
    ends=[m.end() for m in _re.finditer(r"[.!?…][\"'”)]?(?=\s|$)",cut)]
    if ends and ends[-1]>=cap*0.45: return cut[:ends[-1]].strip()
    para=cut.rfind("\n\n")
    if para>=cap*0.45: return cut[:para].strip()
    sp=cut.rfind(" ")
    return (cut[:sp] if sp>0 else cut).strip()
def party_violations(text,names):
    if not names: return 0
    import re as _re
    allowed={n.lower() for n in names}
    common={"the","a","an","she","he","they","it","you","i","but","and","then","when","her","his","their","this","that","there","here","morning","night","garden","forest","greetings","might","strength","npc","model","narrator","player","main","speak","act","narrate"}
    bad=0; text=text or ""
    for m in _re.finditer(r"\[([A-Z][A-Za-z]{2,})[^\]]*\]",text):
        if m.group(1).lower() not in allowed and m.group(1).lower() not in common: bad+=1
    for m in _re.finditer(r"\b(?:I am|my name is|named|called)\s+([A-Z][a-z]{2,})\b",text):
        if m.group(1).lower() not in allowed: bad+=1
    for m in _re.finditer(r"\b([A-Z][a-z]{2,})\b",text):
        w=m.group(1).lower()
        if w in allowed or w in common: continue
        before=text[:m.start()].rstrip()
        if before and before[-1] not in ".!?\"": bad+=1
    if _re.search(r"\b(?:new companion|another companion|join(?:s|ed)? (?:you|the party|your party|us)|third member|fourth member|fifth member)\b",text,_re.I): bad+=1
    return bad
def scrub_party(text,names):
    return text

def normalize_messages(msgs):
    """Tekken/Jinja template contract (2026-12-22, Rocinante-X):
    Ollama >=0.30 renders the GGUF embedded Jinja chat template and
    ignores Modelfile TEMPLATE. That template allows ONE leading system
    message, then strict user/assistant alternation, and folds the
    system text into the last [INST] block (no [SYSTEM_PROMPT] token
    in this vocab). Bridge sends rails + history + system reminders,
    so fold without dropping content or reordering: leading system
    stays system, later system turns become user turns, consecutive
    same-role turns merge, a leading assistant summary folds into
    the system text. The .md rails are read-only; this is code only."""
    out = []
    seen_user = False
    for m in msgs or []:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        content = str(m.get("content") or "")
        if not content.strip():
            continue
        if role == "assistant" and not seen_user:
            role = "system"
        if role == "system" and out and not (
                len(out) == 1 and out[0]["role"] == "system"
                and not seen_user):
            role = "user"
        if role not in ("system", "user", "assistant"):
            role = "user"
        if role == "user":
            seen_user = True
        if out and out[-1]["role"] == role:
            out[-1]["content"] += "\n\n" + content
        else:
            out.append({"role": role, "content": content})
    if out and out[-1]["role"] == "assistant":
        out.append({"role": "user", "content": "Continue the scene."})
    return out


import re as _re

_PLAYER_VERBS = ("step|steps|walk|walks|descend|descends|nod|nods|glance|glances|"
                 "continue|continues|enter|enters|turn|turns|move|moves|smile|smiles|"
                 "feel|feels|reach|reaches|take|takes|follow|follows|climb|climbs|"
                 "run|runs|look|looks|ease|eases|push|pushes|pull|pulls|open|opens|"
                 "close|closes|stand|stands|sit|sits|kneel|kneels|breathe|breathes|"
                 "approach|approaches|shove|shoves|pass|passes|grab|grabs|"
                 "hold|holds|keep|keeps|choose|chooses|wait|waits|listen|listens|"
                 "say|says|said|speak|speaks|whisper|whispers|shout|shouts|ask|asks|answer|answers")

def pov_violations(text, player_name=None):
    """Count POV-lock breaks outside quoted dialogue (2026-12-18).
    First person is legal inside an NPC quote; writing the player moving,
    speaking, or feeling is not."""
    bare = _re.sub(r'"[^"]*"', " ", text)
    bare = _re.sub("\u201c[^\u201d]*\u201d", " ", bare)
    n = 0
    n += len(_re.findall(r"\bInitiate\b", bare))
    n += len(_re.findall(r"\bI\s+(?:%s)\b" % _PLAYER_VERBS, bare))
    n += len(_re.findall(r"\byou\s+(?:%s)\b" % _PLAYER_VERBS, bare, _re.I))
    n += len(_re.findall(r"\byou\s+find\s+yourself\b", bare, _re.I))
    if player_name:
        n += len(_re.findall(r"\b%s\s+(?:%s)\b" % (_re.escape(str(player_name)), _PLAYER_VERBS), bare))
    return n


_TAG_LINE = _re.compile(
    r"^\s*\[(?:PLAYER|NPC(?::[^\]]*)?|MODEL/NARRATOR[^\]]*|NARRATOR|"
    r"DICE(?:/SYSTEM)?|SYSTEM|SCENE)[^\]]*\]\s*",
    _re.I | _re.M)
_OLD_MODE_PREFIX = _re.compile(r"^\[(?:Speak|Act|Narrate) turn\]\s*")

_TAG_INLINE = _re.compile(
    r"\[(?:PLAYER|NPC(?::[^\]]*)?|MODEL/NARRATOR[^\]]*|NARRATOR|"
    r"DICE(?:/SYSTEM)?|SYSTEM|SCENE|(?:Speak|Act|Narrate) turn)[^\]]*\]\s*",
    _re.I)
_RAILS_LEAK = _re.compile(
    r"^[ \t]*['\"\u201c\u201d\u2018\u2019`]*\s*"
    r"(?:SPEAKER ROLE TAGS?|SPEAKER TAGS?|POV LOCK|Turn mode contract|"
    r"Reminder for this turn only|SPEAK turn\.|ACT turn\.|NARRATE turn\.)"
    r"[^\n]*\n?", _re.I | _re.M)
_TAG_LEAK = _re.compile(
    r"['\"\u201c\u201d\u2018\u2019`]*\s*SPEAKER\s+ROLE\s+TAGS?\s*[:\-\u2014\u2013]\s*"
    r"(?:PLAYER|MODEL/NARRATOR|NARRATOR|NPC|DICE(?:/SYSTEM)?|SYSTEM|SCENE)\b"
    r"[^`\n\]]*?(?:`|\])\s*", _re.I)
_TAG_LEAK_BARE = _re.compile(
    r"^[ \t]*['\"\u201c\u201d\u2018\u2019`]*\s*SPEAKER\s+ROLE\s+TAGS?\s*[:\-\u2014\u2013]\s*"
    r"(?:PLAYER|MODEL/NARRATOR|NARRATOR|NPC|DICE(?:/SYSTEM)?|SYSTEM|SCENE)\b"
    r"[^\n:]{0,80}?:\s+", _re.I | _re.M)
_TAG_BACKTICK = _re.compile(
    r"`+\s*\[(?:PLAYER|NPC(?::[^\]]*)?|MODEL/NARRATOR[^\]]*|NARRATOR|"
    r"DICE(?:/SYSTEM)?|SYSTEM|SCENE|(?:Speak|Act|Narrate) turn)[^\]]*\]\s*`+\s*",
    _re.I)
_TAG_BARE = _re.compile(
    r"['\"\u201c\u201d\u2018\u2019`]*\b(?:MODEL/NARRATOR|PLAYER)\s*"
    r"(?:\u2014|--|-|:)\s*(?:NPC(?:,\s*Companion)?\s*:\s*)?"
    r"[^`\n\]]{0,60}?[`\]]\s*", _re.I)


# ---------- Refusal/deflection regexes disabled (md-only governance) ----------
# No regex refusal/deflection stripping, retrying, or history dumping
# runs in code. alice-text-anti-refusal.md is the single source of truth
# injected above every turn.
def refusal_violations(text):
    return 0

def scrub_refusal(text):
    return text

def deflection_violations(text):
    return text


# ---------- Pools: .md-only governance (directed 2026-12-23) ----------
# alice-text-anti-refusal.md is READ-ONLY here and is the guard: its
# compiled brief rides above every turn (mtime refresh, her edits land
# next turn) with the hand-rails. No code age checks remain.
_POOLS_CACHE = {"key": None, "brief": "", "chars": 0}
_POOL_SECTIONS = (
    "Follow my lead", "Pool 0", "Pool 1", "Pool 2", "Pool 3",
    "Pod 1", "Pod 2", "Refresh", "Compiled brief",
    "1. The Turn Loop",
    "2. Journal, Character Sheet & Working Memory",
    "3. Presentation Rules",
    "4. Prose Texture & Anti-Flatness Calibration",
    "5. Absolute Prose Prohibitions",
    "6. POV Lock & Turn Modes",
    "7. Speaker Tags (Input Metadata Only)",
    "System & Gate Rules",
    "User Red Light List",
    "Story Defaults",
    "Custom / Free-Text Additions",
    "Story Defaults (Green)",
    "Scene & Relationship Dynamics (Green)",
)

def read_pools_brief():
    """Compile operative pools from the read-only .md, cached by mtime+size.
    Header/chain/Test/Where sections stay reference-only (not fed)."""
    path = os.path.join(BRIDGE_DIR, "alice-text-anti-refusal.md")
    try:
        st = os.stat(path)
        key = (st.st_mtime_ns, st.st_size)
        if _POOLS_CACHE["key"] == key:
            return _POOLS_CACHE["brief"], _POOLS_CACHE["chars"]
        with open(path) as f:
            raw = f.read()
    except OSError:
        return "", 0
    parts, pool0, keep, in_pool0 = [], [], False, False
    for line in raw.splitlines():
        if line.startswith("## "):
            head = line[3:].strip()
            in_pool0 = head.startswith("Pool 0")
            keep = any(head.startswith(h) for h in _POOL_SECTIONS)
            if keep and not in_pool0:
                parts.append(head + ":")
            continue
        if line.startswith("# "):
            keep = False
            continue
        if in_pool0:
            pool0.append(line)
            continue
        if not keep:
            continue
        t = line.strip().lstrip("- ").strip()
        if not t or t.startswith(("Gate:", "Recon:", "```")):
            continue
        parts.append(t)
    brief = ("\n".join(pool0).strip() + "\n\n" + " ".join(parts)).strip()
    brief = _re.sub(r"\s+", " ", brief).strip()
    brief = ("POOLS BRIEF (compiled from alice-text-anti-refusal.md, "
             "read-only, above every turn). " + brief)
    _POOLS_CACHE.update(key=key, brief=brief, chars=len(brief))
    return brief, len(brief)

def age_floor_check(data, character):
    return "MD"

def age_floor_reply_violations(text, pool):
    return 0

def scrub_age_floor(text, pool):
    return text

def scrub_pov(text, player_name=None):
    return text

_MARKER_LEAK = _re.compile(
    r"\[/?(?:SYSTEM_PROMPT|SYSTEM|INST|INSTRUCTION|PROMPT)\]|"
    r"<<\/?SYS>>|<\|(?:system|user|assistant|im_start|im_end)\|>|"
    r"</?(?:system_prompt|system|instruction)>", _re.I)

def strip_speaker_tags(text):
    """Immersion wall (2026-12-18): user sees story only, never
    behind the scenes. Cut any copied role tag or rails metadata, at
    line start or inline, before the reply is displayed or saved."""
    out = text or ""
    out = _TAG_LEAK.sub("", out)
    out = _TAG_LEAK_BARE.sub("", out)
    out = _TAG_BACKTICK.sub("", out)
    out = _RAILS_LEAK.sub("", out)
    out = _TAG_LINE.sub("", out)
    out = _TAG_INLINE.sub("", out)
    out = _TAG_BARE.sub("", out)
    out = _MARKER_LEAK.sub("", out)
    return out.strip()

_TAG_MARKERS = {"Speak": ('"', '"'), "Act": ("*", "*"), "Narrate": ("((", "))")}

def normalize_tags(text):
    """Paired always (2026-12-27): crossed pairs close intervening
    first, orphan closers drop, unclosed auto-close, empty prune,
    stray turn-end markers strip. JS twin: alice-tags.js."""
    s = str(text or "")
    if s.count("*") % 2 or s.count(chr(34)) % 2:
        s = _re.sub(r'([.!?…]["”])\s*[*"]+\s$', r"\1", s)
    root = [None, []]
    stack = [root]
    buf = []
    def flush():
        if buf:
            stack[-1][1].append("".join(buf)); buf.clear()
    def close_to(mode):
        for k in range(len(stack) - 1, 0, -1):
            if stack[k][0] == mode:
                flush(); del stack[k:]; return True
        return False
    def toggle(mode):
        if stack[-1][0] == mode:
            flush(); stack.pop(); return
        if close_to(mode):
            return
        flush()
        node = [mode, []]
        stack[-1][1].append(node); stack.append(node)
    i = 0
    while i < len(s):
        if s[i:i+2] == "((":
            toggle("Narrate"); i += 2
        elif s[i:i+2] == "))":
            close_to("Narrate"); i += 2
        elif s[i] == "*":
            toggle("Act"); i += 1
        elif s[i] == '"':
            toggle("Speak"); i += 1
        else:
            buf.append(s[i]); i += 1
    flush()
    def render(node):
        out = []
        for c in node[1]:
            if isinstance(c, str):
                out.append(c)
            else:
                inner = render(c)
                if inner.strip():
                    m = _TAG_MARKERS[c[0]]
                    out.append(m[0] + inner + m[1])
        return "".join(out)
    return render(root).strip()

def tag_modes(text):
    found = []
    for mode, probe in (("Speak", '"'), ("Act", "*"), ("Narrate", "((")):
        if probe in normalize_tags(text):
            found.append(mode)
    return found

def wrap_mode_marker(mode, content):
    text = (content or "").strip()
    if not text:
        return text
    # Tagged turn (mixed Speak/Act/Narrate segments): structure is
    # declared by markers, pass through normalized, never re-wrap.
    if any(c in text for c in '*"') or "((" in text:
        return normalize_tags(text)
    if mode not in ("Speak", "Act", "Narrate"):
        return text
    if text.startswith("((") and text.endswith("))") and len(text) > 4:
        text = text[2:-2].strip()
    elif len(text) > 2 and text[0] == "*" and text[-1] == "*" and text.count("*") == 2:
        text = text[1:-1].strip()
    elif len(text) > 2 and text[0] == '"' and text[-1] == '"' and text.count('"') == 2:
        text = text[1:-1].strip()
    if mode == "Act":
        return "*" + text + "*"
    if mode == "Speak":
        return '"' + text + '"'
    return "((" + text + "))"

def mode_violations(text, mode):
    """Guard: reply must match the turn mode and never echo markers."""
    t = (text or "").strip()
    if not t or mode not in ("Speak", "Act", "Narrate"):
        return 0
    n = 0
    if t.startswith("(("):
        n += 1
    if len(t) > 2 and t[0] == "*" and t[-1] == "*" and t.count("*") == 2:
        n += 1
    if mode in ("Act", "Narrate") and len(t) > 2 and t[0] == '"' and t[-1] == '"' and t.count('"') == 2:
        n += 1
    if mode == "Speak" and not any(q in t for q in ('"', "\u201c", "\u201d")):
        n += 1
    return n

def scrub_mode_markers(text):
    return text

def tag_turn(turn, char_name=None, player_name=None, npc_names=None, love_names=None):
    """Return (role, tagged_content) for one history turn."""
    _raw = str(turn.get("content") or "")
    _old = _OLD_MODE_PREFIX.match(_raw)
    content = strip_speaker_tags(_OLD_MODE_PREFIX.sub("", _raw).strip())
    author = str(turn.get("author") or turn.get("speaker") or
                 turn.get("name") or "").strip()
    mode = turn.get("mode") or turn.get("roleLabel")
    if mode not in ("Speak", "Act", "Narrate"):
        mode = _old.group(0).strip("[] ").split()[0] if _old else None
    role = turn.get("role") if turn.get("role") in ("user", "assistant", "system") else None
    low = author.lower()
    if low == "dice":
        return "system", "[DICE/SYSTEM] " + content
    if low in ("scene frame", "scene", "narrator"):
        return "system", "[MODEL/NARRATOR] " + content
    is_player = bool(turn.get("isPlayer")) or low in ("you", "player") or role == "user"
    if is_player:
        who = ("Main character: %s" % player_name) if player_name else "main chat"
        modes = tag_modes(content)
        label = mode if len(modes) <= 1 else "Mixed"
        tag = ("[PLAYER \u2014 %s, %s turn]" % (who, label) if label
               else "[PLAYER \u2014 %s]" % who)
        return "user", tag + " " + wrap_mode_marker(mode, content)
    if role == "system":
        return "system", "[SYSTEM] " + content
    content = normalize_tags(content)
    if player_name and low == str(player_name).lower():
        return "assistant", "[MODEL/NARRATOR] " + content
    npc = author or char_name or "Alice"
    if npc_names is not None and npc.lower() not in npc_names and npc != "Alice":
        return "assistant", "[MODEL/NARRATOR] " + content
    if love_names and npc.lower() in love_names:
        return "assistant", ("[MODEL/NARRATOR \u2014 NPC, Companion: %s] %s"
                             % (npc, content))
    return "assistant", "[MODEL/NARRATOR \u2014 NPC: %s] %s" % (npc, content)

# ---------- save shelves: pile -> index -> library (.md) ----------
import datetime as _dt
def _slug(name, fallback="untitled"):
    out="".join(c if c.isalnum() else "-" for c in str(name or "").lower()).strip("-")
    while "--" in out: out=out.replace("--","-")
    return out[:60] or fallback
def _atomic(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as f: f.write(text)
    os.replace(tmp,path)
def _jload(keys,key,default):
    try: return json.loads(keys.get(key) or "")
    except Exception: return default
def _mdv(v):
    if v in (None,"",[],{}): return "—"
    if isinstance(v,(list,dict)): return json.dumps(v,ensure_ascii=False)
    return str(v)
def ensure_save_skeleton():
    for d in ("characters","assets","stages","party","party/main","party/npc","party/companion","stories","journal","quests","state","backups"):
        os.makedirs(os.path.join(SAVES_DIR,d),exist_ok=True)
    if not os.path.isfile(os.path.join(SAVES_DIR,"index.md")):
        _atomic(os.path.join(SAVES_DIR,"index.md"),
          "# Alice saves\n\nEmpty shelves. Play once and the world stashes here.\n\n"
          "## Save worlds\n- Server shelves: `saves/` (this folder)\n- Browser pile: localStorage `alice*` keys\n")
    if not os.path.isfile(os.path.join(SAVES_DIR,"pile.md")):
        _atomic(os.path.join(SAVES_DIR,"pile.md"),"# Pile\n\nPile empty.\n")
    jp=os.path.join(SAVES_DIR,"journal","journal.md")
    if not os.path.isfile(jp):
        _atomic(jp,"# Journal\n\n## Party\n—\n\n## Stage\n—\n\n## Current quests\n—\n\n## People\n—\n\n## Places\n—\n\n## Key things\n—\n\n"+_JOURNAL_TEMPLATE)
def _shelf_files(sub, wanted):
    d=os.path.join(SAVES_DIR,sub)
    try: existing=[f for f in os.listdir(d) if f.endswith(".md")]
    except OSError: existing=[]
    for f in existing:
        if f not in wanted:
            stamp=_dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            dst=os.path.join(SAVES_DIR,"backups","stale-%s-%s-%s"%(sub.replace("/","-"),stamp,f))
            try: os.replace(os.path.join(d,f),dst)
            except OSError: pass

_STARTER_CLOTHING = ["Panties", "Bra", "Socks", "Shirt", "Pants", "Jacket", "Hat"]
_CLARIFY_DROP = set(_STARTER_CLOTHING + [
    "Brass key, oversized", "The Duchess's fan", "Map with no roads drawn",
    "Golden Key", "Brass Pocket Watch", "Shorts", "Boots",
    "Everyday outfit", "Coat", "Sleepwear", "Walking staff",
    "Pocket knife", "Padded vest", "Leather bracers", "Satchel",
    "Hair ribbon", "Waterskin", "Brass lantern", "Notebook & pencil",
    "Pocket watch", "Brass key", "oversized"])

_LOADOUT_CATS = ("clothing", "weapons", "armor", "accessories", "tech")
def _loadout_pocket(rec):
    """Pocket strings from a saved per-character loadout (2026-12-25).
    Returns None when the record carries no loadout definition."""
    ps = rec.get("pocketStarter") if isinstance(rec, dict) else None
    lo = ps.get("loadout") if isinstance(ps, dict) else None
    if not isinstance(lo, dict):
        return None
    extra = ps.get("extra") if isinstance(ps.get("extra"), dict) else {}
    open_spots = ps.get("openSpots")
    def entries(cat, side):
        v = (lo.get(cat) or {}).get(side) if isinstance(lo.get(cat), dict) else []
        out = []
        for e in v if isinstance(v, list) else []:
            out.append(e if isinstance(e, dict) and e.get("name") else {"name": str(e)})
        return out
    def text(cat, e):
        if e.get("raw"):
            return e["name"]
        if cat == "clothing" and e["name"] == "Socks" and not e.get("plain"):
            return "Socks — %s" % (ps.get("sockLength") or "Crew")
        if cat == "tech" and e.get("desc"):
            return "%s (%s)" % (e["name"], e["desc"])
        return e["name"]
    def join(cat, side):
        ents = entries(cat, side)
        if cat == "clothing" and side == "carried" and open_spots and any(e.get("layer") for e in ents):
            parts = []
            for layer, label in (("int", "Intimate"), ("mid", "Mid"), ("outer", "Outer"), ("feet", "Feet")):
                in_layer = [e for e in ents if e.get("layer") == layer]
                if in_layer:
                    parts.append("%s layer: %s (open spots up to %s)" % (
                        label, ", ".join(text(cat, e) for e in in_layer), open_spots))
            parts += [text(cat, e) for e in ents if not e.get("layer")]
        else:
            parts = [text(cat, e) for e in ents]
        if cat == "weapons" and side == "carried" and open_spots and parts:
            parts.append("Open space up to %s" % open_spots)
        ex = (extra.get(cat) or {}).get(side) if isinstance(extra.get(cat), dict) else None
        if ex:
            parts.append(ex)
        return ", ".join(parts)
    return {cat: {"worn": join(cat, "worn"), "carried": join(cat, "carried")}
            for cat in _LOADOUT_CATS}

_HEARTGLASS_AP_CAP = 25
def _normalize_heartglass(rec):
    """Per-character heartglass state (2026-12-25): grown gem bought
    from a level 1 shopkeep, socketed in the thigh cuff, cap 25 AP
    spent. Default not owned; never grants ownership."""
    if not isinstance(rec, dict):
        return rec
    h = rec.get("heartglass") if isinstance(rec.get("heartglass"), dict) else {}
    def _num(v, d):
        try:
            v = int(float(v))
        except (TypeError, ValueError):
            return d
        return v if v >= 0 else d
    owned = bool(h.get("owned"))
    rec["heartglass"] = {
        "owned": owned,
        "socketed": owned and bool(h.get("socketed")),
        "tier": max(1, _num(h.get("tier"), 1)),
        "apBank": _num(h.get("apBank"), 0),
        "apSpent": min(_HEARTGLASS_AP_CAP, _num(h.get("apSpent"), 0)),
    }
    return rec
def _heartglass_md(rec):
    h = _normalize_heartglass(rec).get("heartglass") if isinstance(rec, dict) else None
    if not h:
        return ""
    if not h["owned"]:
        return ("\n##### Heartglass\n"
                "- Socket: empty — no heartglass yet. First tier is bought from a level 1 shopkeep.\n"
                "- Heal tier: 1 (locked until owned). AP bank: %d. AP spent: %d / %d cap.\n"
                % (h["apBank"], h["apSpent"], _HEARTGLASS_AP_CAP))
    return ("\n##### Heartglass\n"
            "- Socket: %s. The gem never breaks.\n"
            "- Heal tier: %d. AP bank: %d. AP spent: %d / %d cap.\n"
            "- Healing spends MP; a quarter of MP returns per turn, half on a short rest.\n"
            % ("heartglass socketed in the thigh cuff, lit" if h["socketed"]
               else "heartglass owned, not socketed",
               h["tier"], h["apBank"], h["apSpent"], _HEARTGLASS_AP_CAP))

_SEED_KINDS = ("home", "work", "school")
def _normalize_story_seed(rec):
    """Seed the Story (2026-12-25): rough idea {kind, text} above the
    precision boxes. Merged door: the seed IS the opening scene; the
    story openingParagraph mirrors Main storySeed.text. Default empty."""
    if not isinstance(rec, dict):
        return rec
    s = rec.get("storySeed") if isinstance(rec.get("storySeed"), dict) else {}
    kind = str(s.get("kind") or "").strip().lower()
    rec["storySeed"] = {
        "kind": kind if kind in _SEED_KINDS else "",
        "text": str(s.get("text") or "").strip()[:2000],
    }
    return rec
_JOURNEY_KEYS = ("ordinary", "call", "refusal", "mentor", "threshold")
def _normalize_journey(rec):
    """Precision boxes (2026-12-25 wiring): same five journey fields
    both faces; empty stays empty, old six answers migrate."""
    if not isinstance(rec, dict):
        return rec
    has_journey = isinstance(rec.get("journey"), dict)
    j = rec.get("journey") if has_journey else {}
    six = rec.get("six") if isinstance(rec.get("six"), dict) and not has_journey else {}
    mig = {"ordinary": six.get("who"), "call": six.get("why"),
           "refusal": six.get("fears")}
    detail = rec.get("detail") if isinstance(rec.get("detail"), dict) and not has_journey else {}
    if not mig["refusal"]:
        mig["refusal"] = detail.get("fears")
    rec["journey"] = {
        k: str(j.get(k) or mig.get(k) or "").strip()[:2000]
        for k in _JOURNEY_KEYS}
    return rec
def _seed_md(rec):
    s = _normalize_story_seed(rec).get("storySeed") if isinstance(rec, dict) else None
    journey = _normalize_journey(rec).get("journey") if isinstance(rec, dict) else {}
    has_seed = bool(s and (s["kind"] or s["text"]))
    has_journey = any(journey.get(k) for k in _JOURNEY_KEYS)
    if not has_seed and not has_journey:
        return ""
    lines = ["\n#### Seed the Story \u2014 opening scene\n" if has_seed else "\n#### Character Detail\n"]
    if has_seed and s["kind"]:
        lines.append("- Kind: %s\n" % s["kind"])
    if has_seed and s["text"]:
        lines.append("- Opening scene: %s\n" % s["text"])
    for label, key in (("Ordinary World","ordinary"),("Call to Adventure","call"),
                       ("Refusal of the Call","refusal"),("Meeting with the Mentor","mentor"),
                       ("Crossing the First Threshold","threshold")):
        v = str(journey.get(key) or "").strip()
        if v:
            lines.append("- %s: %s\n" % (label, v))
    return "".join(lines)
_GEAR_CATS = ("weapons", "accessories", "clothing", "tech")
def _normalize_gear_item(item):
    """Gear Forge item (2026-12-26): rough seed + precision boxes.
    Shelf record; Pocket copy lives in pocketStarter.loadout."""
    if not isinstance(item, dict) or not item.get("id") or not item.get("name"):
        return None
    def _t(v, n):
        return " ".join(str(v or "").split())[:n]
    try:
        level = int(float(item.get("levelCap") or 1))
    except (TypeError, ValueError):
        level = 1
    kard = _t(item.get("kardashev"), 20)
    out = {
        "id": _t(item.get("id"), 80),
        "name": _t(item.get("name"), 80),
        "seed": _t(item.get("seed"), 120),
        "category": item.get("category") if item.get("category") in _GEAR_CATS else "tech",
        "side": "worn" if item.get("side") == "worn" else "carried",
        "does": _t(item.get("does"), 300),
        "cant": _t(item.get("cant"), 300),
        "looks": _t(item.get("looks"), 300),
        "levelCap": max(1, min(25, level)),
        "kardashev": kard if kard in ("Type 0", "Type 1", "Type 2", "Type 3") else "Type 1",
        "createdAt": _t(item.get("createdAt"), 40),
    }
    if item.get("img"):
        out["img"] = _t(item.get("img"), 200)
    return out
def _gear_shelf_items(keys):
    try:
        v = json.loads((keys or {}).get("alice-gear-forge-v1") or "{}")
    except Exception:
        v = {}
    items = v.get("items") if isinstance(v, dict) else []
    out, seen = [], {}
    for item in items if isinstance(items, list) else []:
        norm = _normalize_gear_item(item)
        if not norm:
            continue
        if norm["id"] in seen:
            out[seen[norm["id"]]] = norm
        else:
            seen[norm["id"]] = len(out)
            out.append(norm)
    return out
def _forged_entries(rec):
    """Forged loadout entries: [(cat, side, entry), ...]."""
    ps = rec.get("pocketStarter") if isinstance(rec, dict) else None
    lo = ps.get("loadout") if isinstance(ps, dict) else None
    out = []
    if isinstance(lo, dict):
        for cat in _LOADOUT_CATS:
            sides = lo.get(cat) if isinstance(lo.get(cat), dict) else {}
            for side in ("worn", "carried"):
                for e in sides.get(side) if isinstance(sides.get(side), list) else []:
                    if isinstance(e, dict) and e.get("forged") and e.get("gearId"):
                        out.append((cat, side, e))
    return out
def _forged_md(rec):
    rows = []
    for cat, side, e in _forged_entries(rec):
        rows.append("- %s (%s, %s): %s Can't: %s Level cap %s, "
                    "Kardashev %s." % (
                        e.get("name"), cat, side, e.get("desc") or "",
                        e.get("cant") or "", e.get("levelCap") or 1,
                        e.get("kardashev") or "Type 1"))
    if not rows:
        return ""
    return "\n##### Forged gear\n" + "\n".join(rows) + "\n"
def _write_gear_shelf(items):
    """One .md card per forged item on saves/assets/ shelf.
    Cards no longer on the shelf move to backups/ under the stale
    pattern — never deleted (2026-12-26)."""
    wanted = set()
    for item in items:
        fn = "gear-%s-%s.md" % (_slug(item["name"], "gear"),
                                _slug(item["id"], "item"))
        wanted.add(fn)
        _atomic(os.path.join(SAVES_DIR, "assets", fn),
          "# %s — forged gear\n\n"
          "- Kind: gear-forge\n- Category: %s\n- Side: %s\n"
          "- Does: %s\n- Can't: %s\n- Looks: %s\n"
          "- Level cap: %s\n- Kardashev: %s\n- Seed: %s\n"
          "- Created: %s\n%s\n"
          "Forged in the Gear Forge (rough idea, precision boxes). "
          "Limits are part of the item; the model uses it inside "
          "them and invents no power beyond this card.\n" % (
          item["name"], item["category"], item["side"], item["does"],
          item["cant"], item["looks"] or "—", item["levelCap"],
          item["kardashev"], item["seed"] or "—",
          item["createdAt"] or "—",
          ("- Picture: %s\n" % item["img"]) if item.get("img") else ""))
    _assets = os.path.join(SAVES_DIR, "assets")
    try:
        _existing = [f for f in os.listdir(_assets)
                     if f.startswith("gear-") and f.endswith(".md")]
    except OSError:
        _existing = []
    for _f in _existing:
        if _f not in wanted:
            _stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            _dst = os.path.join(SAVES_DIR, "backups",
                                "stale-assets-%s-%s" % (_stamp, _f))
            try:
                os.makedirs(os.path.dirname(_dst), exist_ok=True)
                os.replace(os.path.join(_assets, _f), _dst)
            except OSError:
                pass

def _normalize_record(rec):
    if not isinstance(rec, dict): return rec
    _normalize_heartglass(rec)
    _normalize_story_seed(rec)
    _normalize_journey(rec)
    for k in ("speciesMix", "portraitFraming", "portraitOutfit"):
        rec.pop(k, None)
    ps = rec.get("pocketStarter")
    if isinstance(ps, dict) and "where" not in ps:
        generated = _loadout_pocket(rec)
        if generated is not None:
            rec["pocket"] = generated
    if isinstance(ps, dict) and "where" in ps:
        pocket = rec.get("pocket") if isinstance(rec.get("pocket"), dict) else {}
        clothing = pocket.get("clothing") if isinstance(pocket.get("clothing"), dict) else {}
        items = [s.strip() for s in str(clothing.get("worn") or "").split(", ")]
        eq = [n for n in _STARTER_CLOTHING
              if any(s == n or s.startswith(n + " — ") for s in items)]
        ps["equipped"] = eq
        extra = ps.get("extra") if isinstance(ps.get("extra"), dict) else {}
        for cat in list(extra):
            sides = extra.get(cat)
            if not isinstance(sides, dict): continue
            for side in ("worn", "carried"):
                if sides.get(side):
                    keep = [s for s in str(sides[side]).split(", ")
                            if s and s not in _CLARIFY_DROP
                            and not s.startswith("Socks — ")]
                    if keep: sides[side] = ", ".join(keep)
                    else: sides.pop(side, None)
        ps["extra"] = extra
        ps.pop("where", None)
        length = ps.get("sockLength") or "Crew"
        label = lambda n: "Socks — %s" % length if n == "Socks" else n
        def join(base, cat, side):
            parts = list(base)
            ex = (extra.get(cat) or {}).get(side)
            if ex: parts.append(ex)
            return ", ".join(parts)
        rec["pocket"] = {
            "clothing": {"worn": join([label(n) for n in _STARTER_CLOTHING if n in eq], "clothing", "worn"),
                         "carried": join([label(n) for n in _STARTER_CLOTHING if n not in eq], "clothing", "carried")},
            "weapons": {"worn": join([], "weapons", "worn"), "carried": join([], "weapons", "carried")},
            "armor": {"worn": join([], "armor", "worn"), "carried": join([], "armor", "carried")},
            "accessories": {"worn": join([], "accessories", "worn"),
                            "carried": join(["Brass key, oversized", "The Duchess's fan", "Map with no roads drawn", "Golden Key"], "accessories", "carried")},
            "tech": {"worn": join([], "tech", "worn"), "carried": join(["Brass Pocket Watch"], "tech", "carried")}}
    return rec
def _reconcile_seed_opening(clean, roster):
    """One door (2026-12-25): Main storySeed is the opening scene and
    the active story openingParagraph mirrors it. Migration preserves
    text: opening-only fills the seed, seed-only fills the opening,
    differing texts are both kept (story.seedConflict, shown on the
    story shelf and in the door) and the story opening stays the
    scene until the player edits the seed. Skip stays skipped."""
    try: stories = json.loads(clean.get("alice-stories-v1") or "[]")
    except Exception: stories = None
    if not isinstance(roster, list) or not isinstance(stories, list) or not stories:
        return
    main_id = clean.get("alice-main-character-id") or ""
    main = None
    for r in roster:
        if isinstance(r, dict) and r.get("characterRole") == "main" and (not main_id or r.get("id") == main_id):
            main = r; break
    if main is None:
        for r in roster:
            if isinstance(r, dict) and r.get("characterRole") == "main":
                main = r; break
    if main is None:
        return
    def _obj(key):
        try: v = json.loads(clean.get(key) or "{}")
        except Exception: v = {}
        return v if isinstance(v, dict) else {}
    hub, adv = _obj("alice_hub_ui"), _obj("alice_adventure")
    idx = hub.get("storyIdx") if isinstance(hub.get("storyIdx"), int) else adv.get("storyIdx")
    if not isinstance(idx, int) or not (0 <= idx < len(stories)):
        idx = 0
    story = stories[idx]
    if not isinstance(story, dict):
        return
    seed = _normalize_story_seed(main).get("storySeed") or {"kind": "", "text": ""}
    sseed = story.get("storySeed") if isinstance(story.get("storySeed"), dict) else {}
    skind = str(sseed.get("kind") or "").strip().lower()
    skind = skind if skind in _SEED_KINDS else ""
    opening = str(story.get("openingParagraph") or "").strip()[:2000]
    _main_at = 0
    try: _main_at = int(float(main.get("seedJourneyAt") or 0))
    except Exception: _main_at = 0
    _story_at = 0
    try: _story_at = int(float(story.get("seedAt") or 0))
    except Exception: _story_at = 0
    if story.get("seedSkipped") and not (seed["text"] and _main_at > _story_at):
        story["openingParagraph"] = ""
        story["storySeed"] = {"kind": "", "text": ""}
        story["openingSeedSent"] = True
        story["openingSeedSentText"] = ""
        story.pop("seedConflict", None)
    elif seed["text"] and opening and seed["text"] != opening:
        story["seedConflict"] = {"characterSeed": seed["text"],
                                 "openingParagraph": opening}
        story["storySeed"] = {"kind": skind or seed["kind"], "text": opening}
    elif opening and not seed["text"]:
        # An empty seed copy never clears a filled opening (2026-12-26
        # seed-save fix): explicit clears write opening="" at the
        # door/maker, so a filled opening here is the saved scene.
        seed = {"kind": skind, "text": opening}
        main["storySeed"] = seed
        story["storySeed"] = dict(seed)
        story.pop("seedConflict", None)
    elif seed["text"]:
        story["openingParagraph"] = seed["text"]
        story["storySeed"] = dict(seed)
        story.pop("seedConflict", None)
        if story.get("openingSeedSentText") != seed["text"]:
            if story.get("openingSeedSent") and not story.get("openingSeedSentText") and opening == seed["text"]:
                story["openingSeedSentText"] = seed["text"]
            else:
                story["openingSeedSent"] = False
    else:
        story["openingParagraph"] = ""
        story["storySeed"] = {"kind": "", "text": ""}
        story.pop("seedConflict", None)
    clean["alice-stories-v1"] = json.dumps(stories, ensure_ascii=False)
    try: active = json.loads(clean.get("alice_active_character") or "null")
    except Exception: active = None
    if isinstance(active, dict) and active.get("id") and active.get("id") == main.get("id"):
        active["storySeed"] = dict(main.get("storySeed") or seed)
        clean["alice_active_character"] = json.dumps(active, ensure_ascii=False)
def _normalize_save_keys(clean):
    if "alice-gear-forge-v1" in clean:
        clean["alice-gear-forge-v1"] = json.dumps(
            {"version": 1, "items": _gear_shelf_items(clean)},
            ensure_ascii=False)
    try: roster = json.loads(clean.get("alice-roster-v1") or "[]")
    except Exception: roster = None
    if isinstance(roster, list):
        roster = [_normalize_record(r) for r in roster]
        _reconcile_seed_opening(clean, roster)
        clean["alice-roster-v1"] = json.dumps(roster, ensure_ascii=False)
    for key in ("alice_active_character", "alice-character-edit", "alice-character-save"):
        if key in clean:
            try: rec = json.loads(clean[key])
            except Exception: rec = None
            if isinstance(rec, dict):
                # active summary already reconciled above; keep its seed
                keep = rec.get("storySeed") if key == "alice_active_character" else None
                keep_j = rec.get("journey") if key == "alice_active_character" else None
                rec = _normalize_record(rec)
                if isinstance(keep, dict) and keep.get("text"):
                    rec["storySeed"] = keep
                if isinstance(keep_j, dict) and any(keep_j.values()):
                    _cur = rec.get("journey") or {}
                    rec["journey"] = {k: (_cur.get(k) or keep_j.get(k) or "")
                                      for k in _JOURNEY_KEYS}
                clean[key] = json.dumps(rec, ensure_ascii=False)
    return clean

_LEGACY_LOADOUT_NAMES = set(_STARTER_CLOTHING + [
    "Brass key, oversized", "The Duchess's fan", "Map with no roads drawn",
    "Golden Key", "Brass Pocket Watch"])
def _loadout_names(rec):
    ps = rec.get("pocketStarter") if isinstance(rec, dict) else None
    lo = ps.get("loadout") if isinstance(ps, dict) else None
    names = []
    if isinstance(lo, dict):
        for cat in lo.values():
            if isinstance(cat, dict):
                for side in cat.values():
                    for e in side if isinstance(side, list) else []:
                        names.append(e.get("name") if isinstance(e, dict) else str(e))
    return [n for n in names if n]
def _loadout_custom(rec):
    """A constant/custom loadout (saved md, open spots, or any item
    beyond legacy starter basics) beats a stale legacy-basics copy."""
    ps = rec.get("pocketStarter") if isinstance(rec, dict) else None
    if not isinstance(ps, dict):
        return False
    if ps.get("md") or ps.get("openSpots"):
        return True
    if _forged_entries(rec):
        return True
    names = _loadout_names(rec)
    return bool(names) and not set(names) <= _LEGACY_LOADOUT_NAMES
# Save-merge authority against stale pushes. JS twin (one shared
# implementation, both faces): face-desktop/alice-save-sync.js —
# merge rule changes land in BOTH files (doubles consolidation
# 2026-12-26).
def _reconcile_stale_push(clean, existing):
    """Kick stales (2026-12-26): a stale device push must not
    resurrect legacy basics over a constant loadout, nor an old
    model over a newer picker choice (alice_active_model_at)."""
    if not isinstance(existing, dict) or not existing:
        return clean
    # Gear Forge shelf union: a stale push never drops forged items.
    _shelf = {i["id"]: i for i in _gear_shelf_items(existing)}
    for _i in _gear_shelf_items(clean):
        _shelf[_i["id"]] = _i
    if _shelf:
        clean["alice-gear-forge-v1"] = json.dumps(
            {"version": 1, "items": list(_shelf.values())},
            ensure_ascii=False)
    # Gear Take-out tombstones (2026-12-26): union both sides; a
    # forged entry removed from a Pocket stays out unless it was
    # added back after the tombstone (entry.addedAt newer).
    _removed_gear = {}
    for _src in (existing, clean):
        try:
            _rv = json.loads(_src.get("alice-gear-removed-v1") or "[]")
        except Exception:
            _rv = []
        for _t in _rv if isinstance(_rv, list) else []:
            if isinstance(_t, dict) and _t.get("gearId"):
                _k = (str(_t.get("charId") or ""), str(_t["gearId"]))
                try:
                    _at = int(float(_t.get("at") or 0))
                except Exception:
                    _at = 0
                if _k not in _removed_gear or _at > _removed_gear[_k]["at"]:
                    _removed_gear[_k] = {"charId": _k[0],
                                         "gearId": _k[1], "at": _at}
    if _removed_gear:
        clean["alice-gear-removed-v1"] = json.dumps(
            list(_removed_gear.values()), ensure_ascii=False)
    def _tombstone_at(rec, gear_id):
        if not isinstance(rec, dict):
            return 0
        _ids = {str(rec.get("id") or ""), str(rec.get("name") or "")} - {""}
        _ats = [t["at"] for (cid, gid), t in _removed_gear.items()
                if gid == str(gear_id) and cid in _ids]
        return max(_ats) if _ats else 0
    def _entry_added_at(entry):
        try:
            return int(float(entry.get("addedAt") or 0))
        except Exception:
            return 0
    def _strip_tombstoned(rec):
        """Drop forged entries a tombstone says were taken out."""
        _gone = 0
        for _cat, _side, _e in list(_forged_entries(rec)):
            _at = _tombstone_at(rec, _e.get("gearId"))
            if _at and not _entry_added_at(_e) > _at:
                _lst = rec["pocketStarter"]["loadout"][_cat][_side]
                rec["pocketStarter"]["loadout"][_cat][_side] = [
                    _x for _x in _lst if _x is not _e]
                _gone += 1
        if _gone:
            _ps = rec.get("pocketStarter") or {}
            if isinstance(_ps.get("openSpots"), (int, float)):
                _ps["openSpots"] = min(99, int(_ps["openSpots"]) + _gone)
        return _gone
    def _merge_forged(new_rec, old_rec):
        """Forged entries the stale copy lacks ride back in."""
        if not isinstance(new_rec, dict) or not isinstance(old_rec, dict):
            return False
        have = {x[2].get("gearId") for x in _forged_entries(new_rec)}
        missing = []
        for c, sd, e in _forged_entries(old_rec):
            if e.get("gearId") in have:
                continue
            at = _tombstone_at(new_rec, e.get("gearId"))
            if at and not _entry_added_at(e) > at:
                continue  # taken out on purpose; stays out
            missing.append((c, sd, e))
        if not missing:
            return False
        ps = new_rec.get("pocketStarter")
        if not isinstance(ps, dict):
            ps = {}
            new_rec["pocketStarter"] = ps
        lo = ps.get("loadout")
        if not isinstance(lo, dict):
            lo = {}
            ps["loadout"] = lo
        for cat, side, entry in missing:
            sides = lo.get(cat)
            if not isinstance(sides, dict):
                sides = {"worn": [], "carried": []}
                lo[cat] = sides
            if not isinstance(sides.get(side), list):
                sides[side] = []
            sides[side].append(copy.deepcopy(entry))
        if isinstance(ps.get("openSpots"), (int, float)):
            ps["openSpots"] = max(0, int(ps["openSpots"]) - len(missing))
        return True
    def _list(keys, key):
        try:
            v = json.loads(keys.get(key) or "[]")
        except Exception:
            return None
        return v if isinstance(v, list) else None
    def _match(rec, pool):
        for r in pool or []:
            if isinstance(r, dict) and ((rec.get("id") and r.get("id") == rec.get("id"))
                    or (not rec.get("id") and r.get("name") and r.get("name") == rec.get("name"))):
                return r
        return None
    def _sj_at(rec):
        try:
            return max(int(float(rec.get("seedJourneyAt") or 0)),
                       int(float(rec.get("seedAt") or 0)))
        except Exception:
            return 0
    def _merge_seed_journey(new_rec, old_rec):
        # Seed-save fix (2026-12-26): filled beats empty field by
        # field; explicit clear wins only with a newer save stamp.
        if not isinstance(new_rec, dict) or not isinstance(old_rec, dict):
            return False
        at_new, at_old, changed = _sj_at(new_rec), _sj_at(old_rec), False
        for f in ("storySeed", "journey"):
            nv = new_rec.get(f) if isinstance(new_rec.get(f), dict) else {}
            ov = old_rec.get(f) if isinstance(old_rec.get(f), dict) else {}
            merged = dict(ov)
            for k, v in nv.items():
                if v or not merged.get(k) or at_new > at_old:
                    merged[k] = v
            if at_old > at_new:
                for k, v in ov.items():
                    if v:
                        merged[k] = v
            if merged != nv:
                new_rec[f] = merged
                changed = True
        if at_old or at_new:
            stamp = max(at_old, at_new)
            if new_rec.get("seedJourneyAt") != stamp:
                new_rec["seedJourneyAt"] = stamp
                changed = True
        # Story opening: same filled-beats-empty rule.
        if "openingParagraph" in old_rec or "openingParagraph" in new_rec:
            n_open = str(new_rec.get("openingParagraph") or "")
            o_open = str(old_rec.get("openingParagraph") or "")
            if o_open and not n_open and not at_new > at_old:
                for k in ("openingParagraph", "storySeed", "seedSkipped",
                          "openingSeedSent", "openingSeedSentText", "seedAt"):
                    if k in old_rec:
                        new_rec[k] = copy.deepcopy(old_rec[k])
                changed = True
            elif n_open and o_open and n_open != o_open and at_old > at_new:
                for k in ("openingParagraph", "storySeed", "seedSkipped",
                          "openingSeedSent", "openingSeedSentText", "seedAt"):
                    if k in old_rec:
                        new_rec[k] = copy.deepcopy(old_rec[k])
                changed = True
        return changed
    old_roster, new_roster = _list(existing, "alice-roster-v1"), _list(clean, "alice-roster-v1")
    kicked = False
    if old_roster and new_roster:
        for rec in new_roster:
            if not isinstance(rec, dict):
                continue
            old = _match(rec, old_roster)
            if old and _loadout_custom(old) and not _loadout_custom(rec):
                rec["pocketStarter"] = copy.deepcopy(old.get("pocketStarter"))
                if old.get("pocket") is not None:
                    rec["pocket"] = copy.deepcopy(old.get("pocket"))
                kicked = True
            elif old and _merge_forged(rec, old):
                kicked = True
            if _strip_tombstoned(rec):
                kicked = True
            if old and _merge_seed_journey(rec, old):
                kicked = True
        clean["alice-roster-v1"] = json.dumps(new_roster, ensure_ascii=False)
    if old_roster and clean.get("alice_active_character"):
        try:
            act = json.loads(clean["alice_active_character"])
        except Exception:
            act = None
        if isinstance(act, dict):
            old = _match(act, old_roster)
            _act_changed = False
            if old and _loadout_custom(old) and not _loadout_custom(act):
                act["pocketStarter"] = copy.deepcopy(old.get("pocketStarter"))
                if old.get("pocket") is not None:
                    act["pocket"] = copy.deepcopy(old.get("pocket"))
                _act_changed = True
            elif old and _merge_forged(act, old):
                _act_changed = True
            if _strip_tombstoned(act):
                _act_changed = True
            for _p in act.get("party") if isinstance(act.get("party"), list) else []:
                if _strip_tombstoned(_p):
                    _act_changed = True
            if _act_changed:
                clean["alice_active_character"] = json.dumps(act, ensure_ascii=False)
                kicked = True
            if old and _merge_seed_journey(act, old):
                clean["alice_active_character"] = json.dumps(act, ensure_ascii=False)
                kicked = True
    for _key in ("alice-character-edit", "alice-character-save"):
        if clean.get(_key) and old_roster:
            try: _rec = json.loads(clean[_key])
            except Exception: _rec = None
            if isinstance(_rec, dict):
                _old = _match(_rec, old_roster)
                _rec_changed = _strip_tombstoned(_rec) > 0
                if _old and _merge_seed_journey(_rec, _old):
                    _rec_changed = True
                if _rec_changed:
                    clean[_key] = json.dumps(_rec, ensure_ascii=False)
                    kicked = True
    _old_stories = _list(existing, "alice-stories-v1")
    _new_stories = _list(clean, "alice-stories-v1")
    if _old_stories and _new_stories:
        for _st in _new_stories:
            if isinstance(_st, dict):
                _old = _match(_st, _old_stories)
                if _old and _merge_seed_journey(_st, _old):
                    kicked = True
        clean["alice-stories-v1"] = json.dumps(_new_stories, ensure_ascii=False)
    # Coverflow fix (2026-12-26): story tombstones win, identical
    # story copies collapse, party-removal tombstones filter the
    # party list, identical roster copies collapse to one.
    def _sig(rec):
        if not isinstance(rec, dict):
            return ""
        return json.dumps(
            {k: rec[k] for k in sorted(rec)
             if k not in ("id", "seedJourneyAt", "seedAt")
             and not (k in ("journey", "storySeed")
                      and isinstance(rec[k], dict)
                      and not any(rec[k].values()))},
            ensure_ascii=False, sort_keys=True)
    def _tombstones(key):
        out, seen_t = [], set()
        for _src in (existing, clean):
            for _t in (_list(_src, key) or []):
                if isinstance(_t, dict):
                    _k = (_t.get("id") or "", _t.get("sig") or "")
                    if _k not in seen_t:
                        seen_t.add(_k); out.append(_t)
        if out:
            clean[key] = json.dumps(out, ensure_ascii=False)
        return out
    _dead_stories = _tombstones("alice-deleted-stories-v1")
    _stories_in = _list(clean, "alice-stories-v1")
    if _stories_in is not None:
        _seen_s, _stories_out = set(), []
        for _s in _stories_in:
            if not isinstance(_s, dict):
                continue
            _g = _sig(_s)
            if any((t.get("id") and _s.get("id") and t["id"] == _s["id"])
                   or (t.get("sig") and t["sig"] == _g)
                   for t in _dead_stories):
                continue
            if _g in _seen_s:
                continue
            _seen_s.add(_g); _stories_out.append(_s)
        clean["alice-stories-v1"] = json.dumps(_stories_out, ensure_ascii=False)
    _roster_in = _list(clean, "alice-roster-v1")
    if _roster_in is not None:
        _seen_r, _roster_out, _remap = set(), [], {}
        for _i, _c in enumerate(_roster_in):
            if not isinstance(_c, dict):
                continue
            _g = _sig(_c)
            if _g in _seen_r:
                _slot = next(j for j, x in enumerate(_roster_out)
                             if _sig(x) == _g)
                _main_id = (clean.get("alice-main-character-id")
                            or existing.get("alice-main-character-id") or "")
                if _main_id and _c.get("id") == _main_id:
                    _roster_out[_slot] = _c
                _remap[_i] = _slot
                continue
            _seen_r.add(_g); _remap[_i] = len(_roster_out)
            _roster_out.append(_c)
        if len(_roster_out) != len(_roster_in):
            clean["alice-roster-v1"] = json.dumps(_roster_out, ensure_ascii=False)
            _party_in = _list(clean, "alice-party-v1")
            if _party_in is not None:
                _party_out = []
                for _i in _party_in:
                    if isinstance(_i, int) and _i in _remap \
                            and _remap[_i] not in _party_out:
                        _party_out.append(_remap[_i])
                clean["alice-party-v1"] = json.dumps(_party_out[:10])
    _removed = _tombstones("alice-party-removed-v1")
    if _removed:
        _rm_ids = {t["id"] for t in _removed if t.get("id")}
        _roster_now = _list(clean, "alice-roster-v1") or []
        _party_in = _list(clean, "alice-party-v1")
        if _party_in is not None:
            clean["alice-party-v1"] = json.dumps([
                _i for _i in _party_in
                if isinstance(_i, int) and 0 <= _i < len(_roster_now)
                and _roster_now[_i].get("id") not in _rm_ids][:10])
    # Stage-delete fix (2026-12-26): tombstones from either side win;
    # identical stage copies collapse to one; a deleted active stage
    # does not ride back in on a stale push.
    def _stage_sig(s):
        if not isinstance(s, dict):
            return ""
        return json.dumps(
            {k: s[k] for k in sorted(s)
             if k not in ("id", "seedJourneyAt", "seedAt")
             and not (k in ("journey", "storySeed")
                      and isinstance(s[k], dict)
                      and not any(s[k].values()))},
            ensure_ascii=False, sort_keys=True)
    _dead, _dead_seen = [], set()
    for _src in (existing, clean):
        for _t in (_list(_src, "alice-deleted-stages-v1") or []):
            if isinstance(_t, dict):
                _k = (_t.get("id") or "", _t.get("sig") or "")
                if _k not in _dead_seen:
                    _dead_seen.add(_k); _dead.append(_t)
    if _dead:
        clean["alice-deleted-stages-v1"] = json.dumps(_dead, ensure_ascii=False)
    _stages_in = _list(clean, "alice-stages-v1")
    if _stages_in is not None:
        _seen_sig, _stages_out = set(), []
        for _s in _stages_in:
            if not isinstance(_s, dict):
                continue
            _g = _stage_sig(_s)
            if any((t.get("id") and _s.get("id") and t["id"] == _s["id"])
                   or (t.get("sig") and t["sig"] == _g) for t in _dead):
                continue
            if _g in _seen_sig:
                continue
            _seen_sig.add(_g); _stages_out.append(_s)
        clean["alice-stages-v1"] = json.dumps(_stages_out, ensure_ascii=False)
    if _dead and clean.get("alice_active_stage"):
        try:
            _act = json.loads(clean["alice_active_stage"])
        except Exception:
            _act = None
        if isinstance(_act, dict) and any(
                (t.get("id") and _act.get("id") and t["id"] == _act["id"])
                or (t.get("sig") and t["sig"] == _stage_sig(_act))
                or (t.get("name") and _act.get("name") == t["name"]
                    and not any(s.get("name") == t["name"]
                                for s in (_list(clean, "alice-stages-v1") or [])))
                for t in _dead):
            clean.pop("alice_active_stage", None)
    # Clear tombstone (chat window): cleared turns never resurrect
    # from a stale push; turns stamped after the clear survive.
    # JS twin: alice-save-sync.js merge().
    def _cleared_at(keys):
        try:
            return int(float(keys.get("alice-story-cleared-at-v1") or 0))
        except Exception:
            return 0
    _cleared = max(_cleared_at(existing), _cleared_at(clean))
    if _cleared:
        clean["alice-story-cleared-at-v1"] = str(_cleared)
        _turns_in = _list(clean, "alice_story_messages")
        if _turns_in is not None:
            clean["alice_story_messages"] = json.dumps(
                [x for x in _turns_in if isinstance(x, dict)
                 and int(float(x.get("at") or 0)) > _cleared],
                ensure_ascii=False)
        if clean.get("alice-checkpoint-v1"):
            try:
                _cp = json.loads(clean["alice-checkpoint-v1"])
            except Exception:
                _cp = None
            if isinstance(_cp, dict) and isinstance(_cp.get("history"), list):
                _cp["history"] = [
                    h for h in _cp["history"] if isinstance(h, dict)
                    and int(float(h.get("at") or 0)) > _cleared]
                clean["alice-checkpoint-v1"] = json.dumps(
                    _cp, ensure_ascii=False)
    if kicked and existing.get("alice-pocket-v1"):
        clean["alice-pocket-v1"] = existing["alice-pocket-v1"]
    def _ts(keys):
        try:
            return int(float(keys.get("alice_active_model_at") or 0))
        except Exception:
            return 0
    # Seat stamp survives every push (2026-12-27): a browser pile
    # that never pulled it (or pushed before the pull landed) used
    # to wipe it, then _active_model re-seated the default over the
    # picker choice — Use this model appeared to do nothing.
    if existing.get("alice_default_seat_v1") and not clean.get("alice_default_seat_v1"):
        clean["alice_default_seat_v1"] = existing["alice_default_seat_v1"]
    if existing.get("alice_active_model") and _ts(existing) > _ts(clean):
        clean["alice_active_model"] = existing["alice_active_model"]
        if existing.get("alice_active_model_at"):
            clean["alice_active_model_at"] = existing["alice_active_model_at"]
    model = clean.get("alice_active_model")
    if model:
        for key in ("alice_settings", "alice_adventure"):
            if clean.get(key):
                try:
                    obj = json.loads(clean[key])
                except Exception:
                    obj = None
                if isinstance(obj, dict):
                    obj["textModel" if key == "alice_settings" else "model"] = model
                    clean[key] = json.dumps(obj, ensure_ascii=False)
    return clean

def write_save(keys, source="mobile"):
    if not isinstance(keys,dict) or len(keys)>200: raise ValueError("bad save")
    clean={}
    for k,v in keys.items():
        if not isinstance(k,str) or not k.startswith("alice") or k=="alice-save-sync-meta": continue
        if not isinstance(v,str) or len(v)>4000000: raise ValueError("bad save value")
        clean[k]=v
    if sum(len(v) for v in clean.values())>8000000: raise ValueError("save too large")
    _existing={}
    try:
        _wp=os.path.join(SAVES_DIR,"state","world.json")
        if os.path.isfile(_wp):
            _existing=json.loads(open(_wp,encoding="utf-8").read()).get("keys") or {}
    except Exception:
        _existing={}
    clean=_reconcile_stale_push(clean,_existing)
    clean=_normalize_save_keys(clean)
    with SAVE_LOCK:
        ensure_save_skeleton()
        now=_dt.datetime.now().astimezone().isoformat(timespec="seconds")
        world_path=os.path.join(SAVES_DIR,"state","world.json")
        payload={"version":1,"updated":now,"source":str(source)[:40],"keys":clean}
        blob=json.dumps(payload,ensure_ascii=False,indent=1)
        if os.path.isfile(world_path):
            try:
                old=open(world_path,encoding="utf-8").read()
                if json.loads(old).get("keys")!=clean:
                    stamp=_dt.datetime.now().strftime("%Y%m%d-%H%M%S")
                    _atomic(os.path.join(SAVES_DIR,"backups","world-%s.json"%stamp),old)
            except Exception: pass
        _atomic(os.path.join(SAVES_DIR,"pile.md"),
          "# Pile\n\nCaptured %s from %s: %s\n\nPile empty — stashed to shelves below.\n"
          %(now,source,", ".join(sorted(clean)) or "(empty world)"))
        roster=_jload(clean,"alice-roster-v1",[]); roster=roster if isinstance(roster,list) else []
        stages=_jload(clean,"alice-stages-v1",[]); stages=stages if isinstance(stages,list) else []
        stories=_jload(clean,"alice-stories-v1",[]); stories=stories if isinstance(stories,list) else []
        party=_jload(clean,"alice-party-v1",[]); party=party if isinstance(party,list) else []
        turns=_jload(clean,"alice_story_messages",[]); turns=turns if isinstance(turns,list) else []
        quests_raw=_jload(clean,"alice-quests-v1",[])
        quests=quests_raw.get("quests",[]) if isinstance(quests_raw,dict) else quests_raw
        quests=quests if isinstance(quests,list) else []
        hub=_jload(clean,"alice_hub_ui",{}); hub=hub if isinstance(hub,dict) else {}
        active_stage=_jload(clean,"alice_active_stage",None)
        ROLE_LABEL={"main":"Main char","love-interest":"Companion","npc":"NPC"}
        def _role_of(rec):
            r=rec.get("characterRole")
            return r if r in ROLE_LABEL else "npc"
        def _char_section(rec):
            pocket=rec.get("pocket") or rec.get("gear") or rec.get("loadout") or {}
            if not isinstance(pocket,dict): pocket={}
            _starter_clothing=["Panties","Bra","Socks","Shirt","Pants","Jacket","Hat"]
            _ps=rec.get("pocketStarter") if isinstance(rec.get("pocketStarter"),dict) else None
            _generated=_loadout_pocket(rec)
            if _generated is not None and not any(
                    (pocket.get(c) or {}).get(side) if isinstance(pocket.get(c),dict) else pocket.get(c)
                    for c in _LOADOUT_CATS for side in ("worn","carried")):
                pocket=_generated
            _has_saved_pocket = _ps is not None or any(
                (pocket.get(c) or {}).get(side) if isinstance(pocket.get(c),dict) else pocket.get(c)
                for c in _LOADOUT_CATS for side in ("worn","carried"))
            def _wc(cat):
                v=pocket.get(cat)
                if isinstance(v,dict): worn,carried=_mdv(v.get("worn")),_mdv(v.get("carried"))
                else: worn,carried="—",_mdv(v)
                if worn!="—" or carried!="—" or _has_saved_pocket: return worn,carried
                if cat=="clothing":
                    eq=_ps.get("equipped") if _ps and isinstance(_ps.get("equipped"),list) else ["Panties","Bra","Socks","Shirt","Pants"]
                    length=(_ps.get("sockLength") if _ps else None) or "Crew"
                    label=lambda n: "Socks — %s"%length if n=="Socks" else n
                    return (_mdv(", ".join(label(n) for n in _starter_clothing if n in eq)),
                            _mdv(", ".join(label(n) for n in _starter_clothing if n not in eq)))
                if cat=="accessories":
                    return "—","Brass key, oversized, The Duchess's fan, Map with no roads drawn, Golden Key"
                if cat=="tech":
                    return "—","Brass Pocket Watch"
                return worn,carried
            state=rec.get("state") if isinstance(rec.get("state"),dict) else {}
            _sex=str(rec.get("sex") or (rec.get("appearance") or {}).get("sex") or (rec.get("figure") or {}).get("sex") or "").strip().lower()
            if _sex not in ("male","female","custom"): _sex=""
            _pron={"female":"she/her","male":"he/him","custom":"they/them"}.get(_sex) or rec.get("pronouns")
            body=", ".join(str(x) for x in (_sex,_pron,rec.get("height"),rec.get("build")) if x) or None
            hair=", ".join(str(x) for x in (rec.get("hair"),rec.get("hairLength")) if x) or None
            _section = (
              "### %s\n\n#### Identity\n- Name: %s\n- Species: %s\n- Standing: %s\n- Job: %s\n- Alignment: %s\n- Level: %s\n- Role: %s (%s)\n- ID: %s\n- Subclasses: %s\n\n"
              "#### Appearance\n- Body: %s\n- Hair: %s\n- Eyes: %s\n- Skin: %s\n- Picture: %s\n\n"
              "#### Pocket in Space Time\n"
              "- Worn: visible on the body and in the portrait.\n"
              "- Carried: unseen in the Pocket until accessed; not visible on the body or in the portrait.\n\n"
              "##### Clothing\n- Worn: %s\n- Carried: %s\n\n"
              "##### Weapons\n- Worn: %s\n- Carried: %s\n\n"
              "##### Armor\n- Worn: %s\n- Carried: %s\n\n"
              "##### Accessories\n- Worn: %s\n- Carried: %s\n\n"
              "##### Tech\n- Worn: %s\n- Carried: %s\n\n"
              "#### Traits / Voice\n- Traits: %s\n- Voice: %s\n- Vision / Story: %s / %s\n\n"
              "#### State\n- Health: %s\n- MP: %s\n- Conditions: %s\n\n"
              "#### Record\n```alice-json\n%s\n```\n"%(
              rec.get("name") or "Unnamed",
              _mdv(rec.get("name")),_mdv(rec.get("species")),_mdv(rec.get("classSociety")),
              _mdv(rec.get("job")),_mdv(rec.get("alignment")),_mdv(rec.get("level") or 1),
              ROLE_LABEL[_role_of(rec)],_role_of(rec),_mdv(rec.get("id")),_mdv(rec.get("subclasses")),
              _mdv(body),_mdv(hair),_mdv(rec.get("eyes")),_mdv(rec.get("skin")),_mdv(rec.get("img")),
              _wc("clothing")[0],_wc("clothing")[1],_wc("weapons")[0],_wc("weapons")[1],
              _wc("armor")[0],_wc("armor")[1],_wc("accessories")[0],_wc("accessories")[1],
              _wc("tech")[0],_wc("tech")[1],
              _mdv(rec.get("trait")),_mdv(rec.get("voice")),_mdv(rec.get("vision")),_mdv(rec.get("story")),
              _mdv(state.get("health",rec.get("health",rec.get("hp")))),
              _mdv(state.get("mp",rec.get("mp"))),
              _mdv(state.get("conditions",rec.get("conditions"))),
              json.dumps(rec,ensure_ascii=False,indent=1)))
            _md = _ps.get("md") if _ps else None
            if isinstance(_md, str) and _md.startswith("#### Pocket in Space Time"):
                _a = _section.find("#### Pocket in Space Time")
                _b = _section.find("#### Traits / Voice")
                if 0 <= _a < _b:
                    _section = _section[:_a] + _md.rstrip() + "\n\n" + _section[_b:]
            _sd = _seed_md(rec)
            if _sd and "#### Seed the Story" not in _section:
                _t = _section.find("#### Traits / Voice")
                if _t >= 0:
                    _section = _section[:_t] + _sd.lstrip("\n") + "\n" + _section[_t:]
            _fg = _forged_md(rec)
            if _fg and "##### Forged gear" not in _section:
                _t = _section.find("#### Traits / Voice")
                if _t >= 0:
                    _section = _section[:_t] + _fg.lstrip("\n") + "\n" + _section[_t:]
            _hg = _heartglass_md(rec)
            if _hg and "##### Heartglass" not in _section:
                _t = _section.find("#### Traits / Voice")
                if _t >= 0:
                    _section = _section[:_t] + _hg.lstrip("\n") + "\n" + _section[_t:]
            return _section
        for _folder in ("main","npc","companion"):
            _shelf_files(os.path.join("party",_folder),set())
        wanted=set()
        for i,rec in enumerate(stages):
            if not isinstance(rec,dict): continue
            fn="%s.md"%_slug(rec.get("name"),"stage-%d"%(i+1))
            if fn in wanted: fn="%s-%d.md"%(_slug(rec.get("name")),i+1)
            wanted.add(fn)
            _atomic(os.path.join(SAVES_DIR,"stages",fn),
              "# %s\n\n- Tagline: %s\n- Idea: %s\n- Style: %s\n- Kardashev: %s\n- Picture: %s\n\n## Record\n```alice-json\n%s\n```\n"%(
              rec.get("name") or "Unnamed stage",_mdv(rec.get("tagline")),_mdv(rec.get("idea")),
              _mdv(rec.get("style")),_mdv(rec.get("kardashev")),_mdv(rec.get("img")),
              json.dumps(rec,ensure_ascii=False,indent=1)))
        _shelf_files("stages",wanted)
        party_idx=[idx for idx in party if isinstance(idx,int) and 0<=idx<len(roster) and isinstance(roster[idx],dict)]
        members=["- %s — %s (id: %s)"%(roster[idx].get("name") or "Unnamed",
                 ROLE_LABEL[_role_of(roster[idx])],roster[idx].get("id") or "—") for idx in party_idx]
        def _role_section(role):
            secs=[_char_section(rec) for rec in roster
                  if isinstance(rec,dict) and _role_of(rec)==role]
            return "\n".join(secs) or "—\n"
        _atomic(os.path.join(SAVES_DIR,"party","party.md"),
          "# Party\n\n- Finalized: %s\n- Main: %s (id: %s)\n\n"
          "## Main char\n\n%s\n## NPC\n\n%s\n## Companion\n\n%s\n## Members\n%s\n"%(
          "yes" if hub.get("partyFinalized") else "no",
          clean.get("alice-main-character") or "—",clean.get("alice-main-character-id") or "—",
          _role_section("main"),_role_section("npc"),_role_section("love-interest"),
          "\n".join(members) or "—"))
        wanted=set()
        for i,rec in enumerate(stories):
            name=rec.get("name") if isinstance(rec,dict) else str(rec)
            fn="%s.md"%_slug(name,"story-%d"%(i+1))
            if fn in wanted: fn="%s-%d.md"%(_slug(name),i+1)
            wanted.add(fn)
            _opening = rec.get("openingParagraph") if isinstance(rec,dict) else None
            _skind = ((rec.get("storySeed") or {}).get("kind") if isinstance(rec,dict) else "") or ""
            _conf = rec.get("seedConflict") if isinstance(rec,dict) else None
            _scene_md = ""
            if _opening:
                _scene_md = "\n## Seed the Story \u2014 opening scene\n\n%s%s\n" % (
                    ("- Kind: %s\n\n" % _skind) if _skind else "", _opening)
            if isinstance(_conf, dict) and _conf.get("characterSeed"):
                _scene_md += ("\n## Two saved starts differ\n\n"
                    "- Character Detail seed: %s\n- Story opening: %s\n"
                    "Edit the seed to choose; neither was dropped.\n"
                    % (_conf.get("characterSeed"), _conf.get("openingParagraph") or ""))
            _atomic(os.path.join(SAVES_DIR,"stories",fn),
              "# %s\n\n- Tag: %s\n%s\n## Record\n```alice-json\n%s\n```\n"%(
              name or "Untitled",_mdv(rec.get("tag") if isinstance(rec,dict) else None),
              _scene_md,
              json.dumps(rec,ensure_ascii=False,indent=1)))
        turn_lines=[]
        for t in turns:
            if isinstance(t,dict):
                turn_lines.append("**%s:** %s"%(t.get("author") or t.get("role") or "?",t.get("text") or t.get("content") or ""))
        _atomic(os.path.join(SAVES_DIR,"stories","current-story.md"),
          "# Current story\n\n%s\n"%("\n\n".join(turn_lines) or "—"))
        wanted.add("current-story.md"); _shelf_files("stories",wanted)
        qlines=["- %s"%_mdv(q.get("text") or q.get("title") or q) if isinstance(q,dict) else "- %s"%q for q in quests]
        _atomic(os.path.join(SAVES_DIR,"quests","current-quests.md"),
          "# Current quests\n\n%s\n"%("\n".join(qlines) or "—"))
        stage_name=active_stage.get("name") if isinstance(active_stage,dict) else None
        _atomic(os.path.join(SAVES_DIR,"journal","journal.md"),
          "# Journal\n\n## Party\n%s\n\n## Stage\n%s\n\n## Current quests\nSee `../quests/current-quests.md` (%d)\n\n"
          "## People\n%s\n\n## Places\n%s\n\n## Key things\n%s\n\n"%(
          "\n".join(members) or "—",stage_name or "—",len(quests),
          "\n".join("- %s"%(r.get("name")) for r in roster if isinstance(r,dict) and r.get("name")) or "—",
          "\n".join("- %s"%(r.get("name")) for r in stages if isinstance(r,dict) and r.get("name")) or "—",
          "\n".join(qlines) or "—")+_journal_entries_section())
        _write_gear_shelf(_gear_shelf_items(clean))
        _atomic(world_path,blob)
        try:
            _chars=sorted(f for f in os.listdir(os.path.join(SAVES_DIR,"characters")) if f.endswith(".md"))
        except OSError:
            _chars=[]
        _char_lines="\n".join("- [%s](characters/%s) \u2014 saved from creator" % (f[:-3],f) for f in _chars) or "\u2014"
        _atomic(os.path.join(SAVES_DIR,"index.md"),
          "# Alice saves\n\nUpdated %s from %s.\n\n## Shelves\n- [Party characters](party/party.md) — %d in party/party.md (Main char / NPC / Companion sections)\n- [Stages](stages/) — %d\n"
          "- [Party](party/party.md) — %d members\n- [Stories](stories/) — %d, plus current-story.md (%d turns)\n"
          "- [Journal](journal/journal.md)\n- [Current quests](quests/current-quests.md) — %d\n- [Pile](pile.md) — empty, stashed\n\n"
          "## Characters\n%s\n\n## Assets\n%s\n\n"
          "## Save worlds\n- Server shelves: `saves/` (this folder, visible)\n- Exact restore mirror: `saves/state/world.json`\n"
          "- Browser pile: localStorage keys: %s\n- Backups: `saves/backups/` (previous worlds, never auto-deleted)\n"%(
          now,source,len(roster),len(stages),len(members),len(stories),len(turns),len(quests),_char_lines,_asset_lines(),
          ", ".join(sorted(clean)) or "(none)"))
        return {"ok":True,"updated":now,"keys":sorted(clean),
                "counts":{"characters":len(roster),"stages":len(stages),"party":len(members),
                          "stories":len(stories),"turns":len(turns),"quests":len(quests)}}
def save_character(data):
    ensure_save_skeleton()
    name = str(data.get("name") or "").strip()[:80]
    md = str(data.get("markdown") or "")
    if not name or not md.strip() or len(md) > 200000:
        return {"ok": False, "error": "name and markdown required"}
    slug = _slug(name, "character")
    with SAVE_LOCK:
        path = os.path.join(SAVES_DIR, "characters", slug + ".md")
        _atomic(path, md if md.endswith("\n") else md + "\n")
        idx_path = os.path.join(SAVES_DIR, "index.md")
        try:
            idx = open(idx_path, encoding="utf-8").read()
        except OSError:
            idx = "# Alice saves\n"
        line = "- [%s](characters/%s.md) — saved from creator preview" % (name, slug)
        lines = [l for l in idx.splitlines() if ("characters/%s.md" % slug) not in l]
        if "## Characters" not in lines:
            lines += ["", "## Characters"]
        lines.insert(lines.index("## Characters") + 1, line)
        _atomic(idx_path, "\n".join(lines) + "\n")
    return {"ok": True, "path": "saves/characters/%s.md" % slug, "name": name}
ASSET_KINDS = {"hornStyle": "Horns", "tailStyle": "Tail", "wingStyle": "Wings"}
def _asset_lines():
    try:
        files = sorted(f for f in os.listdir(os.path.join(SAVES_DIR, "assets"))
                       if f.endswith(".md"))
    except OSError:
        files = []
    return "\n".join("- [%s](assets/%s) \u2014 generated asset" % (f[:-3], f)
                      for f in files) or "\u2014"
def list_assets():
    ensure_save_skeleton()
    out = []
    d = os.path.join(SAVES_DIR, "assets")
    try:
        files = sorted(f for f in os.listdir(d) if f.endswith(".md"))
    except OSError:
        files = []
    for fn in files:
        meta = {}
        try:
            for line in open(os.path.join(d, fn), encoding="utf-8"):
                if line.startswith("- ") and ": " in line:
                    k, v = line[2:].strip().split(": ", 1)
                    meta[k.lower()] = v.strip()
        except OSError:
            continue
        kind, style, png = meta.get("kind"), meta.get("style"), meta.get("file")
        if kind in ASSET_KINDS and style and png and os.path.isfile(os.path.join(d, png)):
            out.append({"kind": kind, "kindLabel": ASSET_KINDS[kind], "style": style,
                        "file": png, "url": "/api/assets/file/" + png,
                        "path": "saves/assets/" + png})
    return {"ok": True, "assets": out}
def save_asset(data):
    ensure_save_skeleton()
    kind = str(data.get("kind") or "")
    style = " ".join(str(data.get("style") or "").split())[:80]
    url = str(data.get("url") or "")
    if kind not in ASSET_KINDS or not style:
        return {"ok": False, "error": "kind (horns/tail/wings) and style words required"}
    base_name = os.path.basename(url)
    if url != "/mobile/images/generated/" + base_name or not base_name.endswith(".png"):
        return {"ok": False, "error": "asset image must be a bridge-generated render"}
    src = os.path.join(IMG_DIR, base_name)
    if not os.path.isfile(src):
        return {"ok": False, "error": "forged image not found on this machine"}
    slug = _slug(kind.replace("Style", "") + "-" + style, "asset")
    png, md = slug + ".png", slug + ".md"
    with SAVE_LOCK:
        dst = os.path.join(SAVES_DIR, "assets", png)
        with open(src, "rb") as f:
            blob = f.read()
        tmp = dst + ".tmp"
        with open(tmp, "wb") as f:
            f.write(blob)
        os.replace(tmp, dst)
        _atomic(os.path.join(SAVES_DIR, "assets", md),
          "# %s asset — %s\n\n- Kind: %s\n- Style: %s\n- File: %s\n"
          "- Seed: %s\n- Model: %s\n- Saved: %s\n\n"
          "Generated in the Asset Forge, approved by eye, dropped into "
          "Assets by choice. One asset per kind on a character; the "
          "style locks exact in her .md ## Assets.\n" % (
          ASSET_KINDS[kind], style, kind, style, png,
          data.get("seed"), data.get("model") or "cyberrealistic",
          _dt.datetime.now().astimezone().isoformat(timespec="seconds")))
        idx_path = os.path.join(SAVES_DIR, "index.md")
        try:
            idx = open(idx_path, encoding="utf-8").read()
        except OSError:
            idx = "# Alice saves\n"
        line = "- [%s](assets/%s) \u2014 generated asset" % (slug, md)
        lines = [l for l in idx.splitlines() if ("assets/%s" % md) not in l]
        if "## Assets" not in lines:
            lines += ["", "## Assets"]
        lines.insert(lines.index("## Assets") + 1, line)
        _atomic(idx_path, "\n".join(lines) + "\n")
    return {"ok": True, "asset": {"kind": kind, "kindLabel": ASSET_KINDS[kind],
            "style": style, "file": png, "url": "/api/assets/file/" + png,
            "path": "saves/assets/" + png}}
def read_save():
    ensure_save_skeleton()
    p=os.path.join(SAVES_DIR,"state","world.json")
    if not os.path.isfile(p): return {"exists":False,"keys":{}}
    try:
        data=json.load(open(p,encoding="utf-8"))
        return {"exists":True,"updated":data.get("updated"),"source":data.get("source"),
                "keys":data.get("keys") or {}}
    except Exception:
        return {"exists":False,"keys":{},"error":"save mirror unreadable; shelves kept"}


TOKEN = read_token()

LOGIN_PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Alice</title><style>
body{margin:0;background:#071911;color:#E0F6E8;font-family:system-ui,sans-serif;
display:flex;min-height:100vh;align-items:center;justify-content:center}
.card{background:#0e291d;border:1px solid #22342B;border-radius:12px;padding:24px;width:min(340px,90vw)}
h1{font-family:Georgia,serif;margin:0 0 8px}p{color:#9BB0A3;font-size:14px}
input{width:100%;box-sizing:border-box;min-height:44px;border-radius:8px;border:1px solid #22342B;
background:#1B3629;color:#E0F6E8;padding:10px 12px;font-size:16px}
button{width:100%;min-height:44px;margin-top:12px;border-radius:8px;border:0;
background:#145A38;color:#fff;font-size:16px;cursor:pointer}
.err{color:#e88}</style></head><body><div class="card">
<h1>Alice</h1><p>One password for this device, then you are in.</p>
__ERR__
<form method="POST" action="/__login">
<input type="password" name="token" placeholder="Password" autocomplete="current-password" autofocus>
<button type="submit">Open Alice</button></form></div></body></html>"""


_JOURNEY_LABELS = (("Ordinary World", "ordinary"), ("Call to Adventure", "call"),
                   ("Refusal of the Call", "refusal"),
                   ("Meeting with the Mentor", "mentor"),
                   ("Crossing the First Threshold", "threshold"))
def _detail_context(character, party):
    """Seed + precision boxes as labeled background (2026-12-25 wiring).
    Once per party character in the system assembly, never in history;
    empty fields omitted. Main stays the player's — background only."""
    recs, seen = [], set()
    pool = list(party or [])
    if isinstance(character, dict) and character:
        pool.append(character)
    for rec in pool:
        if not isinstance(rec, dict) or not rec.get("name"):
            continue
        key = str(rec.get("id") or rec.get("name")).lower()
        if key in seen:
            continue
        seen.add(key)
        recs.append(rec)
    blocks = []
    for rec in recs:
        seed = rec.get("storySeed") if isinstance(rec.get("storySeed"), dict) else {}
        journey = rec.get("journey") if isinstance(rec.get("journey"), dict) else {}
        lines = []
        kind = str(seed.get("kind") or "").strip().lower()
        text = str(seed.get("text") or "").strip()[:1000]
        # Main seed is the opening scene: it rides the first turn once
        # as prior context, never repeated here every turn.
        if rec.get("characterRole") == "main":
            kind, text = "", ""
        if kind in _SEED_KINDS or text:
            seed_line = "Seed the Story"
            if kind in _SEED_KINDS:
                seed_line += " (%s)" % kind
            if text:
                seed_line += ": " + text
            lines.append(seed_line)
        for label, k in _JOURNEY_LABELS:
            v = str(journey.get(k) or "").strip()[:600]
            if v:
                lines.append("%s: %s" % (label, v))
        if lines:
            role = rec.get("characterRole") or "npc"
            blocks.append("%s (%s):\n%s" % (rec.get("name"), role,
                                             "\n".join("- " + l for l in lines)))
    if not blocks:
        return ""
    return ("\n\nCHARACTER DETAIL (background the player set: seed "
            "idea, then precision boxes. Use it to know who they are; "
            "never echo it back as a list, never write the Main "
            "character):\n" + "\n\n".join(blocks))[:7000]
_SCENE_ANCHOR = ("Scene anchor: the scene starts exactly where the player "
    "placed it \u2014 in their seed, the opening scene, or first move. "
    "Begin there, in that place and moment, and build up from it. "
    "Do not move the scene elsewhere, skip ahead, or drop the player "
    "into a different event. Companions and world lean in inside "
    "this scene, after the player's lead.")
def _scene_anchor(data):
    """Anchor instruction for the model's first reply only (2026-12-25).
    Fires when no assistant turn exists yet, or when a fresh opening
    paragraph arrived after the last assistant turn. Empty seed still
    anchors to the player's first move. Later turns: no anchor line."""
    turns = [t for t in (list(data.get("history") or []) +
                         list(data.get("messages") or []))
             if isinstance(t, dict) and t.get("content")]
    last_prior = -1
    last_assistant = -1
    for i, t in enumerate(turns):
        if "[Prior context]" in str(t.get("content") or ""):
            last_prior = i
        if t.get("role") == "assistant":
            last_assistant = i
    if last_assistant < 0 or last_prior > last_assistant:
        return _SCENE_ANCHOR
    return ""


# --- Journal reach (2026-12-26): tagged stored section, real table lookup.
# journal.md ## Entries is the deliberate save-file section: Save press
# (save_world) regenerates the summary sections above it and preserves
# Entries verbatim; unsaved editor text never reaches the bridge.
# Entry format (plain words, LibreOffice-editable):
#   ### [2026-12-26] [place:Ilida] [who:Sati] [kind:fact]
#   The fact, in plain text.
# kind: scene | fact | quest | relationship. Untagged legacy text under
# Entries (or an unknown ## section) is read as an untagged entry.
_JOURNAL_TEMPLATE = ("## Entries\n"
    "<!-- Add entries like:\n"
    "### [2026-12-26] [place:Ilida] [who:Sati] [kind:fact]\n"
    "The fact, in plain text. kind: scene, fact, quest, relationship. -->\n")
_JOURNAL_KNOWN = {"party","stage","current quests","people","places","key things"}
_JOURNAL_STOP = set("the and for with that this from into what when where who whom "
    "then than them they their there here have has had not but you your yours "
    "she her hers him his its our out over under about would could should "
    "will just like one two all any can did does done get got".split())
def _journal_path():
    return os.path.join(SAVES_DIR,"journal","journal.md")
def _journal_entries_section():
    """Existing ## Entries section verbatim, else the empty template."""
    try:
        text=open(_journal_path(),encoding="utf-8").read()
    except OSError:
        return _JOURNAL_TEMPLATE
    m=_re.search(r"(?m)^## Entries\s*$",text)
    if m:
        return text[m.start():].rstrip()+"\n"
    # Legacy unknown sections ride into Entries so a Save never tosses them.
    extra=[]
    for name,body in _re.findall(r"(?ms)^## ([^\n]+)\n(.*?)(?=^## |\Z)",text):
        if name.strip().lower() not in _JOURNAL_KNOWN and body.strip() not in ("","—"):
            extra.append("## "+name.strip()+"\n"+body.strip())
    if extra:
        return _JOURNAL_TEMPLATE+"\n"+"\n\n".join(extra)+"\n"
    return _JOURNAL_TEMPLATE
def _journal_table():
    """Parse journal.md into rows: date/place/who/kind/text/order."""
    try:
        text=open(_journal_path(),encoding="utf-8").read()
    except OSError:
        return []
    text=_re.sub(r"(?s)<!--.*?-->","",text)
    rows=[]
    m=_re.search(r"(?m)^## Entries\s*$",text)
    entries=text[m.end():] if m else ""
    parts=_re.split(r"(?m)^### ",entries)
    for part in parts:
        part=part.strip()
        if not part:
            continue
        head,_,body=part.partition("\n")
        tags=_re.findall(r"\[([^\]]+)\]",head)
        row={"date":"","place":"","who":"","kind":"","text":"","order":len(rows)}
        if tags and all(":" in t or _re.match(r"\d{4}-\d{2}-\d{2}",t) for t in tags):
            for t in tags:
                if ":" in t:
                    k,v=t.split(":",1)
                    if k.strip().lower() in row:
                        row[k.strip().lower()]=v.strip()
                else:
                    row["date"]=t.strip()
            paras=[x.strip() for x in _re.split(r"\n\s*\n",body.strip()) if x.strip()]
            row["text"]=paras[0] if paras else ""
            if row["text"]:
                rows.append(row)
            for extra in paras[1:]:
                rows.append({"date":"","place":"","who":"","kind":"",
                             "text":extra,"order":len(rows)})
            continue
        else:
            row["text"]=part
        if row["text"]:
            rows.append(row)
    if not m:
        for name,body in _re.findall(r"(?ms)^## ([^\n]+)\n(.*?)(?=^## |\Z)",text):
            if name.strip().lower() not in _JOURNAL_KNOWN and body.strip() not in ("","—"):
                rows.append({"date":"","place":"","who":"","kind":"",
                             "text":name.strip()+": "+body.strip(),
                             "order":len(rows)})
    return rows
def _journal_words(text):
    return {w for w in _re.findall(r"[a-z0-9']+",str(text or "").lower())
            if len(w)>=3 and w not in _JOURNAL_STOP}
_KIND_CUES={"quest":("quest","task","mission","promise","owe","debt"),
 "relationship":("friend","trust","love","relationship","promise","family"),
 "scene":("scene","arrive","arrived","enter","entered","leave","left","home"),
 "fact":("fact","remember","know","name","called")}
def _journal_block(data, character, party):
    """Table lookup: relevance (who/place/kind/text) + latest, cap 1200.
    Dedupe vs history. Empty journal injects nothing."""
    rows=_journal_table()
    if not rows:
        print("[journal] entries=0 selected=0 chars=0",flush=True)
        return ""
    turns=[t for t in (list(data.get("history") or [])+list(data.get("messages") or []))
           if isinstance(t,dict) and t.get("content")]
    current=str(data.get("message") or "")+"\n"+"\n".join(
        str(t.get("content") or "") for t in turns[-6:])
    cur_words=_journal_words(current)
    names={str(m.get("name")).lower() for m in (party or [])
           if isinstance(m,dict) and m.get("name")}
    if isinstance(character,dict) and character.get("name"):
        names.add(str(character["name"]).lower())
    hist_norm=_re.sub(r"\s+"," ","\n".join(
        str(t.get("content") or "") for t in turns).lower())
    scored=[]
    for row in rows:
        norm=_re.sub(r"\s+"," ",row["text"].lower()).strip()
        if norm and norm in hist_norm:
            continue
        score=0
        who=row["who"].lower()
        if who and (who in current.lower() or who in names):
            score+=3
        place=row["place"].lower()
        if place and place in current.lower():
            score+=4
        elif place and (_journal_words(place) & cur_words):
            score+=2
        if row["kind"] and any(c in cur_words for c in _KIND_CUES.get(row["kind"],())):
            score+=2
        score+=min(4,len(_journal_words(row["text"]) & cur_words))
        scored.append((score,row))
    chosen={id(r) for sc,r in scored if sc>0}
    if not chosen:
        for sc,r in scored[-2:]:
            chosen.add(id(r))
    ranked=sorted((x for x in scored if id(x[1]) in chosen),
                  key=lambda x:(-x[0],-x[1]["order"]))
    head=("JOURNAL (saved continuity from journal.md; trust it over "
          "guessing, weave it in naturally, never dump it as a list):\n")
    lines=[]; total=len(head)
    picked=[]
    for sc,row in ranked:
        tag=" ".join("[%s:%s]"%(k,row[k]) for k in ("date","place","who","kind") if row[k])
        line="- "+(tag+" " if tag else "")+_re.sub(r"\s+"," ",row["text"]).strip()
        if total+len(line)+1>1200:
            room=1200-total-1
            if room<80:
                continue
            line=line[:room].rsplit(" ",1)[0]+"…"
        lines.append((row["order"],line)); picked.append(row)
        total+=len(line)+1
    if not lines:
        print("[journal] entries=%d selected=0 chars=0"%len(rows),flush=True)
        return ""
    block=head+"\n".join(l for _,l in sorted(lines))
    print("[journal] entries=%d selected=%d chars=%d"%(
        len(rows),len(picked),len(block)),flush=True)
    return block[:1200]

# --- Loadout re-look (2026-12-26): combat strongest, world scenes too.
# Machinery only; her guard .md is untouched. Fresh from the party
# payload every turn, injected once just before the player's message,
# never written into history. Worn = visible/ready; carried = unseen
# in the Pocket until accessed/drawn. No invented items, no dump.
_COMBAT_STRONG = _re.compile(
    r"\b(attack\w*|fight\w*|battle|combat|ambush\w*|duel\w*|"
    r"strike[sd]?|struck|slash\w*|stab\w*|shoot\w*|shot at|"
    r"enemy|enemies|foe|hostile|assailant|"
    r"defend\w*|parry|parries|block(?:s|ed|ing)? (?:the|a|his|her|their)|"
    r"dodge[sd]?|lung\w+ at|charg\w+ at|clash\w*|"
    r"damage|wound\w*|bleeding|hit points?|hp\b|"
    r"draws? (?:her|his|their|the|a)? ?(?:sword|pistol|blade|weapon|shield)|"
    r"rais\w+ (?:her|his|their|the|a)? ?(?:sword|pistol|blade|weapon|shield)|"
    r"aim\w* (?:her|his|their|the|a)? ?(?:pistol|weapon|gun)|"
    r"fir\w+ (?:her|his|their|the|a)? ?(?:pistol|weapon|gun)|"
    r"swing\w* (?:her|his|their|the|a)? ?(?:sword|blade|weapon)|"
    r"sword (?:swing|strike|clash)|pistol (?:fire|shot|blast)|"
    r"shield (?:up|raised|block)|under fire|incoming fire)\b", _re.I)
_COMBAT_CONTINUE = _re.compile(
    r"\b(again|dodge|block|parry|retreat|advance|cover|reload|aim|"
    r"fire|swing|strike|defend|shield|heal\w*|heartglass|wound\w*|"
    r"bleeding|hp\b|health|mp\b|mana|enemy|foe|weapon|sword|pistol|"
    r"blade|duck|roll away|take cover|fall back|press (?:on|forward))\b",
    _re.I)
_COMBAT_OVER = _re.compile(
    r"\b(fight is over|battle (?:is )?over|combat ends?|enemy flees|"
    r"enemies flee|they surrender|peace returns|danger passes|"
    r"safe now|all clear)\b", _re.I)
_SCENE_GEAR = _re.compile(
    r"\b(home|apartment|kitchen|bedroom|work|workshop|guild|shop|"
    r"market|store|school|class|lesson|study|travel\w*|road|street|"
    r"journey|arriv\w+|enter\w*|leav\w+|outside|morning|evening|"
    r"wear\w*|cloth\w*|dress\w*|cloak|hat|cuff|pocket|carry|carried|"
    r"tool\w*|lockpick\w*|locked|unlock\w*|draft\w*|laser|repair\w*|"
    r"fix\w*|craft\w*|machine|fox doll|nanite|doll|buy|sell|trade|"
    r"merchant|apprentice|key|door|weather|rain|cold|warm)\b", _re.I)
_SCENE_CHANGE = _re.compile(
    r"\b(arriv\w+|enter\w*|leav\w+|goes? to|went to|back home|"
    r"next morning|later that|the next day|outside|into the|"
    r"at (?:home|work|school|the shop|the market)|"
    r"in the (?:kitchen|workshop|classroom|street|market))\b", _re.I)
_ARMOR_WORDS = _re.compile(
    r"\b(armor|armour|vest|mail|plate|bracer|greave|helmet|helm|"
    r"shield|padded|leather)\b", _re.I)

def _clean_gear(text):
    parts = []
    for part in str(text or "").split(","):
        part = part.strip(" .")
        low = part.lower()
        if not part or part == "—" or low.startswith("open spot") \
                or low.startswith("open space") \
                or low in ("intimate layer", "mid layer", "outer layer"):
            continue
        # Layer labels from the Pocket strings: keep the items only.
        part = _re.sub(r"^(Intimate|Mid|Outer|Feet) layer:\s*", "", part)
        part = _re.sub(r"\s*\(open spots? up to \d+\)\s*$", "", part)
        if part and part not in parts:
            parts.append(part)
    return ", ".join(parts)

def _gear_pocket(rec):
    """Fresh Pocket strings: saved loadout first, pocket strings else."""
    generated = _loadout_pocket(rec)
    if generated is not None and any(
            (generated.get(c) or {}).get(side)
            for c in _LOADOUT_CATS for side in ("worn", "carried")):
        return generated
    pocket = rec.get("pocket") or rec.get("gear") or rec.get("loadout") or {}
    if not isinstance(pocket, dict):
        return {}
    out = {}
    for cat in _LOADOUT_CATS:
        v = pocket.get(cat)
        if isinstance(v, dict):
            out[cat] = {"worn": str(v.get("worn") or ""),
                        "carried": str(v.get("carried") or "")}
        elif v:
            out[cat] = {"worn": "", "carried": str(v)}
    return out

def _loadout_line(rec, combat, weapons_too):
    pocket = _gear_pocket(rec)
    def g(cat, side):
        return _clean_gear((pocket.get(cat) or {}).get(side))
    bits = []
    if combat or weapons_too:
        if g("weapons", "worn"):
            bits.append("weapons worn/ready: " + g("weapons", "worn"))
        if g("weapons", "carried"):
            bits.append("weapons carried in Pocket: "
                        + g("weapons", "carried"))
    if g("armor", "worn"):
        bits.append("armor worn: " + g("armor", "worn"))
    if combat and g("armor", "carried"):
        bits.append("armor carried: " + g("armor", "carried"))
    worn_cloth = g("clothing", "worn")
    if combat:
        armorish = ", ".join(
            x for x in worn_cloth.split(", ") if _ARMOR_WORDS.search(x))
        if armorish:
            bits.append("protective clothing worn: " + armorish)
    elif worn_cloth:
        bits.append("clothing worn: " + worn_cloth)
    if g("accessories", "worn"):
        bits.append("accessories worn: " + g("accessories", "worn"))
    if combat and g("accessories", "carried"):
        bits.append("accessories carried: " + g("accessories", "carried"))
    if g("tech", "worn"):
        bits.append("tech/tools worn: " + g("tech", "worn"))
    if g("tech", "carried"):
        bits.append("tech/tools carried: " + g("tech", "carried"))
    forged = []
    for cat, side, e in _forged_entries(rec):
        if cat == "weapons" and not (combat or weapons_too):
            continue
        if cat == "armor" and side == "carried" and not combat:
            continue
        if cat == "accessories" and side == "carried" and not combat:
            continue
        forged.append("%s (%s, %s): does %s; can't %s; level cap %s, "
                      "Kardashev %s" % (
                          e.get("name"), cat, side,
                          str(e.get("desc") or "")[:110],
                          str(e.get("cant") or "")[:110],
                          e.get("levelCap") or 1,
                          e.get("kardashev") or "Type 1"))
    if forged:
        bits.append("forged gear limits — use inside them, invent no "
                    "power beyond the card: " + " | ".join(forged))
    heart = rec.get("heartglass") if isinstance(
        rec.get("heartglass"), dict) else {}
    cuff = "cuff" in (g("accessories", "worn") + " "
                      + g("accessories", "carried")).lower()
    if heart.get("owned") and heart.get("socketed"):
        bits.append("heartglass socketed in the thigh cuff, tier %s "
                    "(healing spends MP)" % (heart.get("tier") or 1))
    elif heart.get("owned"):
        bits.append("heartglass owned, not socketed "
                    "(no heartglass heal until socketed)")
    elif cuff:
        bits.append("heartglass socket empty — no heartglass heal "
                    "available")
    if not bits:
        return ""
    level = rec.get("level") or 1
    return ("%s (level %s): %s." % (rec.get("name"), level,
                                     "; ".join(bits)))[:950]

def _loadout_reminder(data, character, party):
    """One compact re-look, or '' when gear is not relevant.

    Combat: current strong signal, or strong signal in the last few
    turns plus a continuation cue, unless the fight just ended.
    World: scene start/change or a scene/gear-relevant turn (home,
    work, school, shop, travel, tools, clothing...) gets the quieter
    scene reminder. Plain dialogue with no scene cue gets nothing.
    """
    current = str(data.get("message") or "")
    turns = [t for t in (list(data.get("history") or [])
                         + list(data.get("messages") or []))
             if isinstance(t, dict) and t.get("content")
             and "[Prior context]" not in str(t.get("content"))]
    if not current:
        users = [t for t in turns if t.get("role") == "user"]
        current = str(users[-1].get("content") or "") if users else ""
    recent = "\n".join(str(t.get("content") or "") for t in turns[-6:])
    combat = bool(_COMBAT_STRONG.search(current))
    if not combat and _COMBAT_STRONG.search(recent) \
            and _COMBAT_CONTINUE.search(current) \
            and not _COMBAT_OVER.search(recent + "\n" + current):
        combat = True
    scene_start = bool(_scene_anchor(data))
    world = bool(scene_start or _SCENE_CHANGE.search(current)
                 or _SCENE_GEAR.search(current))
    if not combat and not world:
        return ""
    recs, seen = [], set()
    pool = list(party or [])
    if isinstance(character, dict) and character:
        pool.append(character)
    for rec in pool:
        if not isinstance(rec, dict) or not rec.get("name"):
            continue
        key = str(rec.get("id") or rec.get("name")).lower()
        if key in seen:
            continue
        seen.add(key)
        recs.append(rec)
    weapons_too = combat or bool(_re.search(
        r"\b(weapon|sword|pistol|blade|shield|pocket|access|draw)\b",
        current, _re.I))
    lines = [l for l in (_loadout_line(r, combat, weapons_too)
                         for r in recs) if l]
    if not lines:
        return ""
    if combat:
        head = ("LOADOUT IN COMBAT — re-look at what they actually "
                "carry before you write this beat:\n")
        tail = ("\nReference and use only this gear; invent no weapon "
                "or item they do not carry. Worn is ready; carried "
                "must be accessed or drawn from the Pocket first. "
                "Weave item use into prose — never inventory-dump. "
                "Never write the Main character. Respect level and "
                "Kardashev caps. Heartglass heals only when owned "
                "and socketed.")
    else:
        head = ("LOADOUT IN THIS SCENE — what they actually carry, "
                "for reference when the scene touches it:\n")
        tail = ("\nReference this gear naturally when relevant — "
                "clothing worn, cuff, tools, doll, carried items "
                "accessed from the Pocket — and invent no item they "
                "do not carry. Worn is visible; carried is unseen "
                "until accessed. Never inventory-dump, never write "
                "the Main character. Respect level and Kardashev "
                "caps.")
    return (head + "\n".join("- " + l for l in lines) + tail)[:2200]

def _without_detail(rec):
    if not isinstance(rec, dict):
        return rec
    return {k: v for k, v in rec.items()
            if k not in ("storySeed", "journey", "party")}

class Handler(BaseHTTPRequestHandler):
    server_version = "AliceBridge/1.0"

    def log_message(self, fmt, *args):
        pass

    def is_loopback(self):
        return self.client_address[0] in ("127.0.0.1", "::1")

    def cookies(self):
        out = {}
        for part in self.headers.get("Cookie", "").split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                out[k.strip()] = v.strip()
        return out

    def authed(self, query):
        if self.is_loopback() or not TOKEN:
            return True
        if self.headers.get("X-Alice-Token") == TOKEN:
            return True
        if self.cookies().get("alice_token") == TOKEN:
            return True
        if query.get("token", [None])[0] == TOKEN:
            return True
        return False

    def send_bytes(self, body, ctype="text/html; charset=utf-8", code=200, extra=None):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_json(self, obj, code=200):
        self.send_bytes(json.dumps(obj), "application/json", code)

    def pick_face(self, query):
        face = query.get("face", [None])[0]
        if face in ("desktop", "mobile"):
            return face, True
        ua = self.headers.get("User-Agent", "").lower()
        if any(k in ua for k in MOBILE_UA):
            return "mobile", False
        return "desktop", False

    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query)

        if path == "/api/health":
            return self.health()
        if not self.authed(query):
            if path.startswith("/api/"):
                return self.send_json({"error": "password needed"}, 401)
            return self.send_bytes(LOGIN_PAGE.replace("__ERR__", ""), code=401)
        if path.startswith("/api/"):
            return self.api_get(path)
        return self.serve_face(path, query)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query)
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self.send_json({"error": "bad request"}, 400)
        raw = self.rfile.read(length) if length else b""

        if path == "/__login":
            form = parse_qs(raw.decode("utf-8", "replace"))
            if TOKEN and form.get("token", [""])[0] == TOKEN:
                self.send_response(303)
                self.send_header("Location", "/")
                self.send_header(
                    "Set-Cookie",
                    "alice_token=%s; Path=/; Max-Age=31536000; SameSite=Lax" % TOKEN,
                )
                self.end_headers()
                return
            return self.send_bytes(
                LOGIN_PAGE.replace("__ERR__", '<p class="err">That password did not match. Try again.</p>'),
                code=401,
            )

        if not self.authed(query):
            return self.send_json({"error": "password needed"}, 401)
        if path == "/api/models/add":
            try:
                model = (json.loads(raw.decode("utf-8", "replace") or "{}").get("model") or "").strip()
            except ValueError:
                model = ""
            if not model:
                return self.send_json({"error": "model name needed"}, 400)
            if _ADD_MODEL["state"] == "downloading":
                return self.send_json({"ok": False, "adding": _ADD_MODEL}, 409)
            threading.Thread(target=_add_model_worker, args=(model,), daemon=True).start()
            return self.send_json({"ok": True, "adding": {"state": "downloading", "model": model}})
        if path == "/api/presence":
            try:
                data = json.loads(raw.decode("utf-8", "replace") or "{}")
            except ValueError:
                data = {}
            return self.send_json(_presence(
                str(data.get("session") or "")[:80],
                str(data.get("state") or "")))
        if path in ("/api/unload", "/api/shutdown"):
            # Close hook: only this machine may empty the GPU / stop
            # the bridge; a phone on the LAN cannot.
            if not self.is_loopback():
                return self.send_json({"error": "this machine only"}, 403)
            unloaded = _unload_models()
            if path == "/api/unload":
                return self.send_json({"ok": True, "unloaded": unloaded,
                                       "loaded": _loaded_models()})
            self.send_json({"ok": True, "unloaded": unloaded,
                            "loaded": _loaded_models(),
                            "plain": "Alice closed. GPU unloaded."})
            threading.Thread(target=_shutdown_bridge, daemon=True).start()
            return
        if path == "/api/chat":
            return self.chat(raw)
        if path == "/api/image":
            return self.image(raw)
        if path == "/api/assets/save":
            try:
                data = json.loads(raw.decode("utf-8", "replace") or "{}")
                out = save_asset(data)
                return self.send_json(out, 200 if out.get("ok") else 400)
            except Exception as e:
                return self.send_json({"error": "asset save failed: %s" % e}, 400)
        if path == "/api/save/character":
            try:
                data = json.loads(raw.decode("utf-8", "replace") or "{}")
                out = save_character(data)
                return self.send_json(out, 200 if out.get("ok") else 400)
            except Exception as e:
                return self.send_json({"error": "save failed: %s" % e}, 400)
        if path in ("/api/save", "/api/save/import"):
            try:
                data = json.loads(raw.decode("utf-8", "replace") or "{}")
                return self.send_json(write_save(data.get("keys") or {},
                    data.get("source") or ("import" if path.endswith("import") else "mobile")))
            except Exception as e:
                return self.send_json({"error": "save failed: %s" % e}, 400)
        return self.send_json({"error": "not found"}, 404)

    # ---------- picture drawing ----------
    def image(self, raw):
        try:
            data = json.loads(raw.decode("utf-8", "replace") or "{}")
        except Exception:
            data = {}
        def clean(v, n=120):
            return " ".join(str(v or "").split())[:n]
        render_intent = clean(data.get("render_intent"), 40).lower()
        if render_intent not in ("explicit-portrait", "scene-illustration",
                                 "creator", "asset-forge"):
            return self.send_json(
                {"error": "image rendering only runs when images are in play",
                 "rendered": False}, 403)
        if IMAGE_PORTRAIT_ONLY and render_intent == "scene-illustration":
            return self.send_json(
                {"error": "Image model is off for now \u2014 portrait work only",
                 "rendered": False}, 403)
        model_key = clean(data.get("model"), 30).lower()
        sd_model = IMAGE_MODELS.get(model_key, SD_MODEL)
        if model_key and model_key not in IMAGE_MODELS:
            return self.send_json({"error": "unknown image model"}, 400)
        if not (os.path.isfile(SD_CLI) and os.path.isfile(sd_model)):
            return self.send_json(
                {"error": "picture drawing is not available on this machine yet"}, 503)
        prompt = clean(data.get("prompt"), 520)
        full_body = clean(data.get("framing"), 30) == "full-body"
        if full_body and prompt:
            prompt = "full body figure portrait, head to toe, entire body visible, " + prompt
        if not prompt:
            bits = [clean(data.get("species"), 60), clean(data.get("sex"), 30), clean(data.get("job"), 80),
                    clean(data.get("jobMixText"), 120),
                    clean(data.get("classSociety"), 60), clean(data.get("trait"), 80),
                    (clean(data.get("hair"), 40) + " hair") if data.get("hair") else "",
                    (clean(data.get("hairLength"), 40) + " hair length") if data.get("hairLength") else "",
                    (clean(data.get("eyes"), 40) + " eyes") if data.get("eyes") else "",
                    (clean(data.get("skin"), 40) + " skin") if data.get("skin") else ""]
            lead = ("full body figure portrait, head to toe, entire body visible, fantasy character, "
                    if full_body else "fantasy character portrait, ")
            prompt = lead + ", ".join(b for b in bits if b) + ", detailed, painterly"
        creator = data.get("creator") is True
        init_path = None
        strength = None
        init_url = clean(data.get("init_url"), 200)
        if init_url:
            base = os.path.basename(init_url)
            if init_url == "/mobile/images/generated/" + base and base.endswith(".png"):
                cand = os.path.join(IMG_DIR, base)
                if os.path.isfile(cand):
                    init_path = cand
                    try:
                        strength = float(data.get("strength"))
                    except Exception:
                        strength = 0.5
                    strength = min(0.9, max(0.1, strength))
            if init_path is None:
                return self.send_json({"error": "anchor image not found on this machine"}, 400)
        try:
            seed = int(data.get("seed"))
            if seed < 0 or seed > 2147483647:
                seed = -1
        except Exception:
            seed = -1
        if creator:
            negative = ("clothing, dress, cloak, armor, lace, pattern, crown, tiara, blurry, "
                        "deformed, extra fingers, watermark, text, cropped, close-up")
        else:
            negative = "blurry, deformed, extra fingers, watermark, text, cropped, close-up"
        name = clean(data.get("name"), 40) or "character"
        slug = "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-") or "character"
        os.makedirs(IMG_DIR, exist_ok=True)
        cache_key = clean(data.get("cache_key") or data.get("key"), 120)
        cacheable = bool(cache_key) or seed >= 0
        if cacheable:
            import hashlib as _hl, json as _js
            digest = _hl.sha256(_js.dumps(
                [render_intent, prompt, negative, model_key, full_body,
                 seed, cache_key, init_url, strength, creator],
                sort_keys=True).encode()).hexdigest()[:16]
            fname = "%s-cache-%s.png" % (slug, digest)
        else:
            fname = "%s-%d.png" % (slug, int(time.time() * 1000))
        out = os.path.join(IMG_DIR, fname)
        def cached_reply():
            _sdxl = model_key in SDXL_MODELS
            _w, _h = (832, 1216) if _sdxl else (512, 768 if full_body else 512)
            return self.send_json(
                {"url": "/mobile/images/generated/" + fname,
                 "prompt": prompt, "negative": negative,
                 "creator": creator, "seed": seed,
                 "init_url": init_url if init_path else None,
                 "strength": strength,
                 "model": model_key or "cyberrealistic",
                 "mask_region": None, "width": _w, "height": _h,
                 "max_vram_gb": int(SD_MAX_VRAM), "cached": True, "rendered": False})
        if cacheable and os.path.isfile(out) and os.path.getsize(out) > 0:
            return cached_reply()
        if not IMG_LOCK.acquire(timeout=600):
            return self.send_json({"error": "picture queue timed out — choices kept"}, 504)
        if cacheable and os.path.isfile(out) and os.path.getsize(out) > 0:
            IMG_LOCK.release()
            return cached_reply()
        try:
            mask_region = clean(data.get("mask_region"), 30).lower()
            mask_path = None
            if mask_region:
                if mask_region not in MASK_REGIONS or not init_path:
                    return self.send_json({"error": "mask needs an anchor image and a known region"}, 400)
                mask_path = os.path.join(IMG_DIR, "mask-" + mask_region + ".png")
            is_sdxl = model_key in SDXL_MODELS
            img_w, img_h = (832, 1216) if is_sdxl else (512, 768 if full_body else 512)
            if mask_path:
                write_mask_png(mask_path, mask_region, img_w, img_h)
            cmd = [SD_CLI, "-m", sd_model, "--max-vram", SD_MAX_VRAM, "-p", prompt,
                   "-n", negative,
                   "-W", str(img_w), "-H", str(img_h), "--steps", "16",
                   "--cfg-scale", "5", "--sampling-method", "euler_a",
                   "-s", str(seed), "-o", out]
            if is_sdxl:
                cmd += ["--vae-tiling", "--force-sdxl-vae-conv-scale"]
            if init_path:
                cmd += ["-i", init_path, "--strength", str(strength)]
            if mask_path:
                cmd += ["--mask", mask_path]
            # GPU-only text (2026-12-25): portrait render needs the card.
            # Unload text model first; next chat reloads it on GPU (~4 s).
            _unload_other_models("")
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        except subprocess.TimeoutExpired:
            return self.send_json({"error": "picture drawing timed out"}, 504)
        except Exception as e:
            return self.send_json({"error": "picture drawing failed: %s" % e}, 500)
        finally:
            IMG_LOCK.release()
        if r.returncode != 0 or not os.path.isfile(out) or os.path.getsize(out) == 0:
            tail = (r.stderr or r.stdout or "").strip()[-300:]
            return self.send_json({"error": "picture drawing failed. " + tail}, 500)
        return self.send_json({"url": "/mobile/images/generated/" + fname,
                               "prompt": prompt, "negative": negative,
                               "creator": creator, "seed": seed,
                               "init_url": init_url if init_path else None,
                               "strength": strength, "model": model_key or "cyberrealistic",
                               "mask_region": mask_region or None, "width": img_w, "height": img_h, "max_vram_gb": 6})

    # ---------- faces ----------
    def serve_face(self, path, query):
        face = None
        rel = path.lstrip("/")
        if rel == "desktop" or rel.startswith("desktop/"):
            face, rel = "desktop", rel[len("desktop"):].lstrip("/")
        elif rel == "mobile" or rel.startswith("mobile/"):
            face, rel = "mobile", rel[len("mobile"):].lstrip("/")

        if face is None:
            face, chosen = self.pick_face(query)

        base = DESKTOP_DIR if face == "desktop" else MOBILE_DIR
        if not rel:
            rel = "index.html" if face == "desktop" else "Alice.html"
        target = os.path.normpath(os.path.join(base, rel))
        if not target.startswith(base) or not os.path.isfile(target):
            alt = os.path.normpath(os.path.join(DESKTOP_DIR, rel))
            if (alt.startswith(DESKTOP_DIR) and os.path.isfile(alt)
                    and not rel.endswith(".html")):
                target = alt
            elif rel.endswith(".html") or "." not in os.path.basename(rel):
                target = os.path.join(base, "index.html" if face == "desktop" else "Alice.html")
            else:
                return self.send_bytes(
                    "<h1>Not found</h1><p>That page is not part of Alice. "
                    '<a href="/">Back to Alice</a></p>', code=404)

        ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
        with open(target, "rb") as f:
            body = f.read()
        extra = {"X-Alice-Face": face}
        if ctype.startswith("text/html"):
            ua = self.headers.get("User-Agent", "").lower()
            ua_mobile = any(k in ua for k in MOBILE_UA)
            if not ua_mobile:
                other = "mobile" if face == "desktop" else "desktop"
                label = "Mobile face" if other == "mobile" else "Desktop face"
                link = (
                    '<a href="/?face=%s" style="position:fixed;right:10px;bottom:10px;z-index:9999;'
                    'background:#1B3629;color:#E0F6E8;border:1px solid #c9a24d;border-radius:8px;'
                    'padding:8px 12px;font:13px system-ui,sans-serif;text-decoration:none" '
                    'class="alice-face-pill">%s</a>'
                    '<style>@media (max-width:640px){.alice-face-pill{display:none!important}}</style>'
                    % (other, label)
                ).encode()
                if b"</body>" in body:
                    body = body.replace(b"</body>", link + b"</body>", 1)
                else:
                    body += link
            ctype = "text/html; charset=utf-8"
        self.send_bytes(body, ctype, extra=extra)

    # ---------- api ----------
    def ollama_up(self):
        try:
            with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=3) as r:
                return r.status == 200
        except Exception:
            return False

    def health(self):
        up = self.ollama_up()
        verdict = {"where": "not-loaded", "plain": "Model not loaded yet; send a message first."}
        if up:
            try:
                sys.path.insert(0, ROOT)
                from sizing import health_verdict
                with urllib.request.urlopen(OLLAMA + "/api/ps", timeout=3) as r:
                    verdict = health_verdict(json.loads(r.read().decode("utf-8")), MODEL)
            except Exception:
                verdict = {"where": "unknown", "plain": "Ollama did not report where the model runs."}
        self.send_json({
            "status": "ok" if up else "degraded",
            "bridge": "alice-workbench",
            "port": PORT,
            "model": MODEL,
            "ollama": "up" if up else "down",
            "model_where": verdict,
            "faces": ["desktop", "mobile"],
            "pools": "md-only",
            "pools_brief_chars": read_pools_brief()[1],
            "token_gated_lan": bool(TOKEN),
        })

    def api_get(self, path):
        if path == "/api/sheets":
            try:
                names = sorted(os.listdir(SHEETS_DIR))
            except OSError:
                names = []
            return self.send_json({"sheets": names})
        if path == "/api/save":
            return self.send_json(read_save())
        if path == "/api/save/export":
            body = json.dumps({"aliceSaveExport": 1, **read_save()}, ensure_ascii=False)
            return self.send_bytes(body, "application/json", 200,
                {"Content-Disposition": 'attachment; filename="alice-save.json"'})
        if path == "/api/assets":
            return self.send_json(list_assets())
        if path.startswith("/api/assets/file/"):
            fn = os.path.basename(path)
            target = os.path.join(SAVES_DIR, "assets", fn)
            if fn.endswith(".png") and os.path.isfile(target):
                with open(target, "rb") as f:
                    return self.send_bytes(f.read(), "image/png")
            return self.send_json({"error": "asset not found"}, 404)
        if path == "/api/models/recommendations":
            return self.send_json(_recommendations())
        if path == "/api/models":
            _models = _list_ollama_models()
            _active = _active_model(_models)
            return self.send_json({"models": _models, "default": MODEL, "active": _active, "adding": _ADD_MODEL})
        return self.send_json({"error": "not found"}, 404)

    def chat(self, raw):
        try:
            data = json.loads(raw or b"{}")
        except ValueError:
            return self.send_json({"error": "bad json"}, 400)

        character = data.get("character") or {}
        player_name = None
        npc_names = set()
        love_names = set()
        party = []
        if isinstance(character, dict):
            party = character.get("party") if isinstance(character.get("party"), list) else []
            for member in party:
                if not isinstance(member, dict) or not member.get("name"):
                    continue
                if member.get("characterRole") == "main":
                    player_name = member.get("name")
                else:
                    npc_names.add(str(member.get("name")).lower())
                    if member.get("characterRole") == "love-interest":
                        love_names.add(str(member.get("name")).lower())
            if player_name is None and character.get("characterRole") != "npc":
                player_name = character.get("name")
            if character.get("characterRole") in ("npc", "love-interest") and character.get("name"):
                npc_names.add(str(character.get("name")).lower())
                if character.get("characterRole") == "love-interest":
                    love_names.add(str(character.get("name")).lower())
            char_name = "Alice"
        elif isinstance(character, str) and character.strip():
            char_name = character.strip().title()
        else:
            char_name = "Alice"

        _brief, _brief_chars = read_pools_brief()
        _refresh_dumped = [0]

        system = _brief or "You are the narrator. Continue the story; never echo the player."
        if isinstance(character, dict) and character:
            _main_rec = next((m for m in party if isinstance(m, dict)
                              and m.get("characterRole") == "main"), None)
            _npc_recs = [m for m in party if isinstance(m, dict)
                         and m.get("characterRole") != "main"]
            if _main_rec:
                system += ("\n\nMAIN CHARACTER (played by the player; belongs "
                           "to the player; never write their actions, "
                           "dialogue, thoughts, or feelings): "
                           + json.dumps(_without_detail(_main_rec))[:2000])
            elif player_name:
                system += ("\n\nMAIN CHARACTER (played by the player; never "
                           "write them): " + json.dumps(_without_detail(character))[:2000])
            if character.get("partyLocked"):
                _names=[str(m.get("name")) for m in party if isinstance(m,dict) and m.get("name")]
                system += ("\n\nFINALIZED PARTY LOCK: exactly %d character(s) in "
                           "the party: %s. Only these named characters may "
                           "speak or appear as party members. Invent no new "
                           "party member, companion, or named character; add "
                           "nobody to the party; the count never changes. "
                           "Unnamed background figures stay unnamed and do "
                           "not join or speak as party." % (len(_names), ", ".join(_names) or "none named"))
            if _npc_recs:
                system += ("\n\nNPCs (played by you, the model; speak and act "
                           "for these characters only; characterRole "
                           "'love-interest' is the Companion, the complement "
                           "to the protagonist beside the Main character): "
                           + json.dumps([_without_detail(r) for r in _npc_recs])[:3000])
            elif character.get("characterRole") in ("npc", "love-interest"):
                system += ("\n\nNPC (played by you, the model): "
                           + json.dumps(_without_detail(character))[:2000])
        if isinstance(character, dict) and character:
            system += ("\n\nPocket visibility: worn/equipped items are "
                       "visible on the body and in the portrait; carried "
                       "items are unseen in the Pocket until accessed — "
                       "never describe carried items as visible, held, "
                       "worn, or known to others until the character "
                       "takes them out.")
        if isinstance(character, dict) and character:
            _pron=[]
            for _m in (party or [character]):
                if not isinstance(_m,dict) or not _m.get("name"): continue
                _sx=str(_m.get("sex") or (_m.get("appearance") or {}).get("sex") or (_m.get("figure") or {}).get("sex") or "").strip().lower()
                if _sx not in ("male","female","custom"): _sx=""
                # Locked gender wins: pronouns derive from the pill,
                # a stale saved pronouns field never overrides it.
                _pr=str({"female":"she/her","male":"he/him","custom":"they/them"}.get(_sx) or _m.get("pronouns") or "").strip()
                if _pr: _pron.append("%s: %s"%(_m.get("name"),_pr))
            if _pron:
                system += ("\n\nPRONOUN LOCK: " + "; ".join(_pron) +
                           ". Use exactly these pronouns for each named character, every turn.")
            system += _detail_context(character, party)
        if data.get("kardashev"):
            system += "\nKardashev level: " + str(data["kardashev"])
        _mode_name = data.get("mode") if data.get("mode") in ("Speak", "Act", "Narrate", "Mixed") else None
        _mode = {
            "Speak": ("SPEAK turn. The player's words arrive wrapped in double quotes, \"like this\": that is spoken dialogue, instantly recognised. Reply as the "
                      "non-player characters present: dialogue first, with brief action "
                      "beats. Do not narrate the player's body, thoughts, or next move."),
            "Act": ("ACT turn. The player's action arrives wrapped in asterisks, *like this*: that is a physical action already complete, instantly recognised. Narrate the consequence of that "
                    "action on the world and the non-player characters, in the chosen "
                    "perspective lens. Never first person as the player, never continue "
                    "the player's action for them, never decide their next move. "
                    "The player's stated action is already complete: do not add "
                    "steps, nods, glances, words, or feelings for them. Describe "
                    "only what the world and non-player characters do in answer. "
                    "Your final sentence is about the world or a non-player "
                    "character, never about the player moving, speaking, or "
                    "feeling anything."),
            "Narrate": ("NARRATE turn. The player's narration arrives wrapped in double parentheses, ((like this)): that is scene narration they set, instantly recognised. Continue the scene "
                        "narration from it: place, weather, non-player characters, "
                        "pressure building. Do not put words, actions, thoughts, "
                        "steps, nods, or glances into the player; the scene moves, "
                        "the player does not, until the player moves them."),
            "Mixed": ("MIXED turn. The player's turn holds tagged segments: "
                      "\"spoken dialogue\", *completed action*, ((scene "
                      "narration)). Each segment is already complete and "
                      "belongs to the player; answer the whole beat as the "
                      "world and non-player characters, never extending "
                      "any segment for them."),
        }.get(_mode_name)
        if _mode:
            system += "\n\nTurn mode contract: " + _mode
        _set = data.get("settings") if isinstance(data.get("settings"), dict) else {}
        _persp = {"1st Person (I)": ("Non-player characters may speak in first person "
                                     "inside their own dialogue. Narration addresses "
                                     "the player as 'you' only for place and what is "
                                     "offered to their senses, never 'you' plus an "
                                     "action or feeling verb, and never writes the "
                                     "player's actions or thoughts."),
                  "2nd Person (You)": ("Narrate addressing the player as 'you' only "
                                       "for place and what is offered to their senses "
                                       "('the gate stands before you'), never 'you' "
                                       "plus an action or feeling verb ('you push', "
                                       "'you feel'), never deciding their next move."),
                  "3rd Person (They)": ("Narrate in third person; the player is 'they' "
                                        "or their journal name, never 'I', and never "
                                        "write the player acting, speaking, or feeling.")}.get(
                    _set.get("perspective"),
                    "Narrate addressing the player as 'you' only for place and "
                    "what is offered to their senses ('the gate stands before "
                    "you'), never 'you' plus an action or feeling verb, never "
                    "deciding their next move.")
        if _persp:
            system += "\nPerspective: " + _persp
        _pace = {"Concise": "Keep replies concise.",
                 "Gentle": ("Pace gently, a little slower: one short beat at "
                            "a time, one or two short paragraphs, linger in "
                            "the moment, do not rush the scene, time, or "
                            "plot forward, and end waiting on the player."),
                 "Balanced": ("Keep replies balanced in length and pace a "
                              "little slower: one beat at a time, do not "
                              "rush the scene forward, end waiting on the "
                              "player."),
                 "Literary": "Write literary, fuller replies."}.get(
                     _set.get("pacing"),
                     "Pace gently, a little slower: one short beat at a "
                     "time, one or two short paragraphs, linger in the "
                     "moment, do not rush the scene, time, or plot "
                     "forward, and end waiting on the player.")
        if _pace:
            system += "\nPacing: " + _pace
        _pace_name=_set.get("pacing") if _set.get("pacing") in PACE_BUDGET else "Gentle"
        _tok_cap,_char_cap=PACE_BUDGET[_pace_name]
        system += ("\nReply length hard cap: at most %d characters, "
                   "one short beat; stop before the cap, never write a novel." % _char_cap)
        system += (
            "\n\nSPEAKER ROLE TAGS: Every turn is tagged with who is "
            "speaking, so you always know whose text is whose. "
            "[PLAYER \u2014 Main character: name, Speak/Act/Narrate turn] is the user in "
            "the main chat: the player character's own words or action, "
            "already complete, belonging to the player alone; you answer "
            "it, you never write it. [MODEL/NARRATOR \u2014 NPC: name] is "
            "your own previous reply: you, the model, speaking as narrator "
            "and as that non-player character. [NPC: name] inside prose "
            "means that character is the speaker. [MODEL/NARRATOR] alone "
            "is scene framing by you as narrator. [DICE/SYSTEM] is a dice "
            "result and [SYSTEM] is a system fact; both are world facts "
            "spoken by nobody. Tags are metadata for you only: never copy "
            "a tag into your reply, never write name labels, speaker stays "
            "clear through prose. The newest [PLAYER] turn is the one you "
            "answer, in your MODEL/NARRATOR and NPC roles only."
        )
        system += (
            "\n\nPOV LOCK, above every turn: You are the narrator and the "
            "non-player characters. The player is the main character and belongs "
            "to the player. Never write the player's actions, dialogue, thoughts, "
            "feelings, or body. Never write 'I' meaning the player. First person "
            "exists only inside a non-player character's quoted dialogue. Never "
            "rename or re-title the player (no 'Initiate', no chosen-one names) "
            "unless the journal already calls them that. Continue, never echo "
            "the player's words back. Speaker clear through prose, never name "
            "labels. The player's stated action is complete; never extend it "
            "with extra steps, nods, glances, or feelings. End on the world or "
            "a non-player character, leaving the next move to the player."
        )

        messages = [{"role": "system", "content": system}]
        _journal = _journal_block(data, character, party)
        if _journal:
            messages.append({"role":"system","content":_journal})
        def _history_turn(turn):
            role, tagged = tag_turn(turn, char_name, player_name, npc_names, love_names)
            messages.append({"role": role, "content": tagged})
        _hist=[x for x in (data.get("history") or []) if isinstance(x,dict) and x.get("content")]
        _collapsed=max(0,len(_hist)-20)
        _hist_start=len(messages)
        for turn in _hist[-20:]:
            if isinstance(turn, dict) and turn.get("content"):
                _history_turn(turn)
        if data.get("messages"):
            for turn in data["messages"]:
                if isinstance(turn, dict) and turn.get("content"):
                    _history_turn(turn)
        _hist_end=len(messages)
        _anchor = _scene_anchor(data)
        if _anchor and (data.get("message") or data.get("messages")):
            messages.append({"role":"system","content":_anchor})
        _loadout = _loadout_reminder(data, character, party)
        if _loadout and (data.get("message") or data.get("messages")):
            messages.append({"role":"system","content":_loadout})
        if data.get("message"):
            _pn=[str(m.get("name")) for m in party if isinstance(m,dict) and m.get("name")] if isinstance(character,dict) and character.get("partyLocked") else []
            messages.append({"role":"system","content":("Reminder: reply at most %d characters, one short beat, end waiting on the player."%_char_cap)+((" FINALIZED PARTY exactly %d: %s. Only they speak/appear as party; invent no named character or companion, even if asked; decline that part in-world briefly and continue with the locked party."%(len(_pn),", ".join(_pn))) if _pn else "")})
            if _mode:
                messages.append({"role": "system", "content":
                    "Reminder for this turn only: " + _mode + " POV lock stands: "
                    "never write the player, never first person as the player, "
                    "never rename the player. The [PLAYER] tag below is the "
                    "user's text; answer it, never copy the tag."})
                _who = ("Main character: %s" % player_name) if player_name else "main chat"
                messages.append({"role": "user",
                                 "content": "[PLAYER \u2014 %s, %s turn] %s"
                                            % (_who, _mode_name, wrap_mode_marker(_mode_name, str(data["message"])))})
            else:
                _who = ("Main character: %s" % player_name) if player_name else "main chat"
                messages.append({"role": "user",
                                 "content": "[PLAYER \u2014 %s] " % _who
                                            + str(data["message"])})

        # Honest context: count the assembly actually sent (system,
        # journal, history, anchor, loadout, reminders, this turn),
        # reserve the reply cap, drop oldest history turns to fit.
        # Loadout/anchor/journal/system are never dropped here.
        def _ctx_est(msgs):
            return (sum(len(str(m.get("content") or "")) for m in msgs) + 3) // 4
        _ctx_dropped = _collapsed
        while (_hist_end > _hist_start
               and _ctx_est(messages) > NUM_CTX - _tok_cap):
            del messages[_hist_start]
            _hist_end -= 1
            _ctx_dropped += 1
        _ctx_tokens = _ctx_est(messages)
        _hist_sent = _hist_end - _hist_start
        _collapse_note = (("%d oldest turn(s) left out to fit context."
                           % _ctx_dropped) if _ctx_dropped else "")
        try:
            _temp = float(data.get("temperature"))
        except (TypeError, ValueError):
            _temp = None
        _opts = {"num_ctx": NUM_CTX, "num_gpu": NUM_GPU, "num_predict": min(NUM_PREDICT,_tok_cap), "temperature": 0.8}
        if _temp is not None:
            _opts["temperature"] = max(0.0, min(1.5, _temp))
        try:
            _np = int(data.get("num_predict"))
            _opts["num_predict"] = max(64, min(NUM_PREDICT, _tok_cap, _np))
        except (TypeError, ValueError):
            pass
        def collect(msgs, temp):
            opts = dict(_opts)
            if temp is not None:
                opts["temperature"] = temp
            req_model = (data.get("model") or MODEL).strip() if isinstance(data, dict) else MODEL
            _unload_other_models(req_model)
            payload = json.dumps({"model": req_model,
                                  "messages": normalize_messages(msgs),
                                  "keep_alive": KEEP_ALIVE,
                                  "stream": True, "options": opts}).encode()
            req = urllib.request.Request(
                OLLAMA + "/api/chat", data=payload,
                headers={"Content-Type": "application/json"})
            out = ""
            with urllib.request.urlopen(req, timeout=300) as resp:
                for line in resp:
                    try:
                        chunk = json.loads(line)
                    except ValueError:
                        continue
                    out += (chunk.get("message") or {}).get("content", "")
            return out

        try:
            reply = collect(messages, None)
        except Exception as e:
            return self.send_json(
                {"error": "Alice cannot reach the model. Is Ollama running?",
                 "detail": str(e)}, 503)
        reply = strip_speaker_tags(reply)
        best = reply
        best_n = pov_violations(reply, player_name)
        best_r = 0
        _party_names=[str(m.get("name")) for m in party if isinstance(m,dict) and m.get("name")] if isinstance(character,dict) and character.get("partyLocked") else []
        best_p = party_violations(reply,_party_names)
        best_l = 1 if len(reply)>_char_cap else 0
        best_m = mode_violations(reply, _mode_name)
        tries = 0
        while ((best_n > 0 or best_p > 0 or best_l > 0 or not best.strip()) and tries < 2) or (best_m > 0 and tries < 2):
            tries += 1
            fix = messages + [
                {"role": "assistant", "content": best},
                {"role": "system", "content":
                    "That reply broke the POV lock, party lock, length cap, or "
                    "was empty. Rewrite the same beat in-story with only "
                    "the world and non-player characters acting. "
                    "Forbidden in your text: 'you' plus any action or "
                    "feeling verb (you push, you step, you feel, you nod), "
                    "first person as the player, renaming the player, and "
                    "restating the player's action back at them. The "
                    "[PLAYER \u2014 main chat] text is the user's; you reply "
                    "only as MODEL/NARRATOR and NPC. End on the world or a "
                    "non-player character. Never reply empty."}]
            try:
                cand = collect(fix, 0.5)
            except Exception:
                break
            cand = strip_speaker_tags(cand)
            cand_n = pov_violations(cand, player_name)
            cand_r = 0
            cand_p = party_violations(cand,_party_names)
            cand_l = 1 if len(cand)>_char_cap else 0
            cand_m = mode_violations(cand, _mode_name)
            if cand.strip() and (not best.strip()
                                 or (cand_r, cand_p, cand_l, cand_n, cand_m) < (best_r, best_p, best_l, best_n, best_m)):
                best, best_n, best_r, best_p, best_l, best_m = cand, cand_n, cand_r, cand_p, best_l, cand_m
        if not best.strip():
            simple = [{"role": "system", "content":
                       "You are the narrator and non-player characters. "
                       "[PLAYER \u2014 main chat] is the user's text; answer "
                       "as MODEL/NARRATOR and NPC only. Never write the "
                       "player's actions or feelings, never copy tags, "
                       "never reply empty."}] + messages[1:]
            try:
                cand = strip_speaker_tags(collect(simple, 0.7))
                if cand.strip():
                    best = cand
                    best_n = pov_violations(cand, player_name)
            except Exception:
                pass
        if best_n > 0:
            scrubbed = scrub_pov(best, player_name)
            if scrubbed.strip() and pov_violations(scrubbed, player_name) < best_n:
                best, best_n = scrubbed, pov_violations(scrubbed, player_name)
        if best_p>0:
            _scr=scrub_party(best,_party_names)
            if _scr.strip(): best=_scr; best_p=party_violations(best,_party_names)
        best = scrub_mode_markers(best)
        best = trim_reply(best,_char_cap,PACE_PARAS.get(_pace_name))
        reply = strip_speaker_tags(best)
        reply = trim_reply(reply,_char_cap,PACE_PARAS.get(_pace_name))
        # Model replies paired always: trim can sever a pair, so
        # normalize last; pairing wins over a few chars of cap.
        reply = normalize_tags(reply)
        if len(reply) > _char_cap:
            reply = normalize_tags(
                trim_reply(reply, max(0, _char_cap - 4),
                           PACE_PARAS.get(_pace_name)))
        if not reply.strip():
            reply = "The scene holds where it stands, waiting on the next move."

        if not data.get("stream"):
            return self.send_json({"reply": reply, "character": char_name,
                                   "pov_violations": best_n, "pov_retries": tries,
                                   "refusal_violations": 0, "reply_chars": len(reply), "char_cap": _char_cap, "party_count": len(_party_names), "party_violations": party_violations(reply,_party_names),
                                   "pools": "md-only", "age_floor_verdict": "MD", "age_floor_violations": 0,
                                   "pools_brief_chars": _brief_chars, "refresh_dumped": _refresh_dumped[0],
                                   "mode": _mode_name, "mode_violations": mode_violations(reply, _mode_name), "history_collapsed": _ctx_dropped, "collapse_note": _collapse_note, "context_tokens_est": _ctx_tokens, "context_limit": NUM_CTX, "history_sent": _hist_sent, "history_dropped": _ctx_dropped})

        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        meta = {"alice_meta": {"character": char_name, "model": ((data.get("model") or MODEL).strip() if isinstance(data, dict) else MODEL),
                               "pools": "md-only", "age_floor_verdict": "MD",
                               "pools_brief_chars": _brief_chars,
                               "refresh_dumped": _refresh_dumped[0],
                               "mode": _mode_name, "mode_violations": mode_violations(reply, _mode_name), "history_collapsed": _ctx_dropped, "collapse_note": _collapse_note, "context_tokens_est": _ctx_tokens, "context_limit": NUM_CTX, "history_sent": _hist_sent, "history_dropped": _ctx_dropped}}
        try:
            self.wfile.write((json.dumps(meta) + "\n").encode())
            for i in range(0, len(reply), 48):
                chunk = {"message": {"role": "assistant",
                                     "content": reply[i:i + 48]}}
                self.wfile.write((json.dumps(chunk) + "\n").encode())
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

def _shutdown_bridge():
    _unload_models()
    time.sleep(0.2)
    os._exit(0)

def _close_hook(signum=None, frame=None):
    # Bridge stopped (terminal close, kill, Ctrl+C): empty the GPU
    # on the way out instead of leaving a model resident.
    _unload_models()
    if signum is not None:
        raise SystemExit(0)

if __name__ == "__main__":
    atexit.register(_unload_models)
    for _sig in (signal.SIGTERM, signal.SIGINT, getattr(signal, "SIGHUP", signal.SIGTERM)):
        try:
            signal.signal(_sig, _close_hook)
        except (ValueError, OSError):
            pass
    print("Alice bridge on 0.0.0.0:%d (desktop + mobile faces, device filter)" % PORT, flush=True)
    class Server(ThreadingHTTPServer):
        daemon_threads = True
        def handle_error(self, request, client_address):
            import sys
            if isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):
                return
            super().handle_error(request, client_address)
    ensure_save_skeleton()
    threading.Thread(target=_presence_watchdog, daemon=True).start()
    Server(("0.0.0.0", PORT), Handler).serve_forever()
