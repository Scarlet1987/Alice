#!/usr/bin/env python3
"""Alice install — one path on Windows and Linux: gather, prep, install, fetch.

  python install_alice.py           install to ~/alice-workbench, fetch all
  python install_alice.py --check   gather + prep only, change nothing
  python install_alice.py --no-fetch  copy only, download nothing

Fetch-as-much-as-possible (Elaina 2026-12-27): Ollama portable build if
missing, VRAM-sized starter model, sd.cpp Vulkan engine (pinned release,
sha256-verified), SD1.5 starter image model (sha256-verified). Every
download is checksum-verified before use; a failed fetch is said plainly
and never blocks the copy. Saves and the door-password token are never
overwritten. Existing alice-text / alice-config.json are left as set.
"""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hardware_id import detect          # noqa: E402
from sizing import custom_fit, model_plan, ollama_env, recommended_models, sd_max_vram_gb  # noqa: E402

SRC = os.path.dirname(os.path.abspath(__file__))
DEST = os.environ.get("ALICE_HOME", os.path.join(os.path.expanduser("~"), "alice-workbench"))
EXCLUDE = {"saves", "__pycache__", ".alice_token", "ollama", "image"}
WIN = sys.platform.startswith("win")

# Pinned sd.cpp Vulkan release, verified 2026-12-27 via GitHub API digests.
SD_RELEASE = "master-1352-400a530"
SD_ASSETS = {
    "win": ("sd-master-400a530-bin-win-vulkan-x64.zip",
            "8deed846e8ca3d3aff009f64bbde37b23719b9484e8fd091382640bfecce694a"),
    "linux": ("sd-master-400a530-bin-Linux-Ubuntu-24.04-x86_64-vulkan.zip",
              "62a5d3f3913ec80cda499c2d2bd52e6d2e49eff6aa021dfbb2a5aa2bb8193d61"),
}
SD_URL = "https://github.com/leejet/stable-diffusion.cpp/releases/download/%s/%s"
# SD1.5 starter image model, CreativeML OpenRAIL-M, LFS sha256 verified 2026-12-27.
IMAGE_MODEL = {
    "name": "v1-5-pruned-emaonly.safetensors",
    "url": "https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5"
           "/resolve/main/v1-5-pruned-emaonly.safetensors",
    "sha256": "6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa",
    "approx_gb": 4.3,
}
OLLAMA_API = "https://api.github.com/repos/ollama/ollama/releases/latest"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest, sha256=None, label=""):
    """Download to dest.part, verify sha256 if given, then move into place.
    Already-present verified file is kept. Returns True on success."""
    if os.path.isfile(dest) and (not sha256 or sha256_file(dest) == sha256):
        print(f"   {label or os.path.basename(dest)}: already here, verified")
        return True
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    print(f"   downloading {label or os.path.basename(dest)} ...")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "alice-installer"})
        with urllib.request.urlopen(req, timeout=60) as r, open(part, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
    except Exception as e:
        print(f"   download failed ({e}); rerun install to retry")
        return False
    if sha256 and sha256_file(part) != sha256:
        print("   checksum mismatch — discarded, rerun install to retry")
        os.remove(part)
        return False
    os.replace(part, dest)
    print(f"   {label or os.path.basename(dest)}: done, checksum verified"
          if sha256 else f"   {label or os.path.basename(dest)}: done")
    return True


def safe_extract_zip(path, dest):
    os.makedirs(dest, exist_ok=True)
    root = os.path.realpath(dest)
    with zipfile.ZipFile(path) as z:
        for m in z.infolist():
            target = os.path.realpath(os.path.join(dest, m.filename))
            if target != root and not target.startswith(root + os.sep):
                raise ValueError(f"unsafe path in archive: {m.filename}")
        z.extractall(dest)


def ollama_asset():
    """(name, url, sha256) for the portable Ollama build, from GitHub latest."""
    req = urllib.request.Request(OLLAMA_API, headers={"User-Agent": "alice-installer"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    want = ("ollama-windows-amd64.zip" if WIN else
            "ollama-linux-arm64.tar.zst" if platform.machine() in ("aarch64", "arm64")
            else "ollama-linux-amd64.tar.zst")
    for a in data.get("assets", []):
        if a["name"] == want:
            digest = (a.get("digest") or "").removeprefix("sha256:")
            return want, a["browser_download_url"], digest or None
    return want, None, None


def fetch_ollama(dest):
    """Portable Ollama into dest/ollama if no ollama on PATH. Returns exe path."""
    exe_name = "ollama.exe" if WIN else "ollama"
    local = os.path.join(dest, "ollama", exe_name)
    if os.path.isfile(local):
        return local
    found = shutil.which("ollama")
    if found:
        return found
    try:
        name, url, sha = ollama_asset()
    except Exception as e:
        print(f"   ollama: could not reach GitHub ({e}); install from ollama.com")
        return None
    if not url:
        print("   ollama: no portable build for this platform; install from ollama.com")
        return None
    archive = os.path.join(dest, "ollama", name)
    if not download(url, archive, sha, f"Ollama ({name})"):
        return None
    try:
        if name.endswith(".zip"):
            safe_extract_zip(archive, os.path.join(dest, "ollama"))
        else:  # .tar.zst: python 3.14+ tarfile, else external tar/zstd
            try:
                with tarfile.open(archive, "r:zst") as t:
                    t.extractall(os.path.join(dest, "ollama"), filter="data")
            except Exception:
                subprocess.run(["tar", "--zstd", "-xf", archive, "-C",
                                os.path.join(dest, "ollama")], check=True)
    except Exception as e:
        print(f"   ollama: unpack failed ({e}); install from ollama.com")
        return None
    # Linux tarball nests bin/ollama; flatten a symlink-free copy pointer.
    nested = os.path.join(dest, "ollama", "bin", exe_name)
    if not os.path.isfile(local) and os.path.isfile(nested):
        shutil.copy2(nested, local)
    if not WIN and os.path.isfile(local):
        os.chmod(local, 0o755)
    return local if os.path.isfile(local) else None


def fetch_sd(dest):
    """Pinned sd.cpp Vulkan engine into dest/image/bin. Returns sd-cli path."""
    exe = os.path.join(dest, "image", "bin", "sd-cli.exe" if WIN else "sd-cli")
    if os.path.isfile(exe):
        return exe
    key = "win" if WIN else "linux"
    name, sha = SD_ASSETS[key]
    archive = os.path.join(dest, "image", name)
    if not download(SD_URL % (SD_RELEASE, name), archive, sha,
                    f"image engine sd.cpp Vulkan ({name})"):
        return None
    try:
        safe_extract_zip(archive, os.path.join(dest, "image", "bin"))
    except Exception as e:
        print(f"   image engine: unpack failed ({e})")
        return None
    # Release zips may nest the binary one folder deep; flatten.
    if not os.path.isfile(exe):
        for root, _dirs, files in os.walk(os.path.join(dest, "image", "bin")):
            if os.path.basename(exe) in files:
                shutil.copy2(os.path.join(root, os.path.basename(exe)), exe)
                break
    if not WIN and os.path.isfile(exe):
        os.chmod(exe, 0o755)
    return exe if os.path.isfile(exe) else None


def fetch_image_model(dest):
    path = os.path.join(dest, "image", "models", IMAGE_MODEL["name"])
    ok = download(IMAGE_MODEL["url"], path, IMAGE_MODEL["sha256"],
                  f"starter image model (about {IMAGE_MODEL['approx_gb']} GB)")
    return path if ok else None


def ollama_models():
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as r:
            return [m["name"] for m in json.loads(r.read())["models"]]
    except Exception:
        return None


def list_existing_models(models_dir):
    """Model names in an existing Ollama models folder (manifests layout)."""
    found = []
    root = os.path.join(models_dir or "", "manifests")
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            rel = os.path.relpath(os.path.join(dirpath, f), root).split(os.sep)
            # registry.ollama.ai/library/<model>/<tag> or .../<ns>/<model>/<tag>
            if len(rel) >= 3:
                found.append(":".join(["/".join(rel[2:-1]), rel[-1]]))
    return sorted(set(found))


def pull_model(ollama_exe, model, vendor, models_dir=None):
    """Start ollama serve if needed, pull the model, stop what we started."""
    started = None
    if ollama_models() is None:
        env = dict(os.environ, OLLAMA_HOST="127.0.0.1:11434", **ollama_env(vendor))
        if models_dir:
            env["OLLAMA_MODELS"] = models_dir
        kwargs = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                      stdin=subprocess.DEVNULL, env=env)
        if WIN:
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | 0x00000008
        else:
            kwargs["start_new_session"] = True
        started = subprocess.Popen([ollama_exe, "serve"], **kwargs)
        for _ in range(60):
            if ollama_models() is not None:
                break
            time.sleep(0.5)
    try:
        return subprocess.run([ollama_exe, "pull", model]).returncode == 0
    finally:
        if started:
            started.terminate()


def choose_flow(dest, models_dir, existing_dir, model_arg, interactive):
    """Elaina flow 2026-12-27: 1 location, 2 hardware identifier,
    3 recommendations pop up -> pick, or point at existing models folder.
    Returns dict(models_dir, existing, model, hw, plan, recs)."""
    print("1. Choose where models live")
    if existing_dir:
        models_dir, existing = existing_dir, True
    elif models_dir:
        existing = False
    elif interactive:
        print(f"   [Enter] download into {os.path.join(dest, 'models')}")
        print("   or type a folder: new download location, or your existing Ollama models folder")
        typed = input("   models folder: ").strip()
        if typed:
            models_dir = os.path.expanduser(typed)
            existing = bool(list_existing_models(models_dir))
            print("   existing models found there" if existing else "   new download location")
        else:
            models_dir, existing = os.path.join(dest, "models"), False
    else:
        models_dir, existing = os.path.join(dest, "models"), False
    print(f"   models: {models_dir}" + (" (existing folder)" if existing else ""))
    found = list_existing_models(models_dir) if existing else []
    if found:
        print("   already there: " + ", ".join(found))

    print("2. Hardware identifier")
    hw = detect()
    print(f"   graphics: {hw['gpuName']} ({hw['vendor']}, {hw['vramMb']} MB VRAM)")
    plan = model_plan(hw["vramMb"], hw["vendor"])
    recs = recommended_models(hw["vramMb"], hw["vendor"])
    print(f"   {plan['plain']}")

    print("3. Recommended models")
    for i, r in enumerate(recs, 1):
        print(f"   {i}. {r['label']} — {r['model']}, about {r['approx_gb']} GB, "
              f"window {r['num_ctx']}. {r['plain']}")
    if found:
        print(f"   {len(recs)+1}. Use a model already in that folder")
    model = model_arg
    if not model and interactive:
        pick = input("   pick number, type a custom Ollama model name, or Enter for recommended: ").strip()
        if pick.isdigit() and 1 <= int(pick) <= len(recs):
            model = recs[int(pick) - 1]["model"]
        elif pick.isdigit() and found and int(pick) == len(recs) + 1:
            for i, name in enumerate(found, 1):
                print(f"   {i}. {name}")
            n = input("   which one? ").strip()
            model = found[int(n) - 1] if n.isdigit() and 1 <= int(n) <= len(found) else found[0]
        elif pick:
            model = pick
            print("   " + custom_fit(model, hw["vramMb"])["plain"])
    if not model:
        model = found[0] if (existing and found) else recs[0]["model"]
    chosen = next((r for r in recs if r["model"] == model), None)
    if chosen:
        plan = {**plan, "model": model, "num_ctx": chosen["num_ctx"],
                "num_gpu": chosen["num_gpu"], "approx_gb": chosen["approx_gb"]}
    else:
        plan = {**plan, "model": model}
    print(f"   chosen model: {model}")
    return dict(models_dir=models_dir, existing=existing, found=found,
                model=model, hw=hw, plan=plan, recs=recs)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--gui" in argv:
        import install_gui
        return install_gui.main()
    check_only = "--check" in argv
    no_fetch = "--no-fetch" in argv
    interactive = sys.stdin.isatty() and "--yes" not in argv and not check_only
    dest = DEST
    opts = {}
    add_model = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--dest", "--models-dir", "--existing-models-dir", "--model") and i + 1 < len(argv):
            opts[a] = argv[i + 1]; i += 2; continue
        if a == "--add-model":
            add_model = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else ""
            i += 2 if add_model else 1; continue
        i += 1
    dest = opts.get("--dest", dest)

    flow = choose_flow(dest, opts.get("--models-dir"),
                       opts.get("--existing-models-dir"),
                       add_model or opts.get("--model"), interactive)
    hw, plan, model = flow["hw"], flow["plan"], flow["model"]
    models_dir = flow["models_dir"]
    ollama = shutil.which("ollama")
    print("   ollama: ok" if ollama else
          "   ollama: not found — installer will fetch the portable build")
    installed = ollama_models() or []
    have_model = model in installed or model in flow["found"] or \
        any(m.startswith("alice-text") for m in installed) and model.startswith("alice-text")
    print(f"   model: {model}" + (" (already here)" if have_model else
          f" (will download, about {plan.get('approx_gb', '?')} GB)"))
    print("   image engine: sd.cpp Vulkan, pinned + checksum-verified"
          f" ({'already here' if os.path.isfile(os.path.join(dest,'image','bin','sd-cli.exe' if WIN else 'sd-cli')) else 'will download'})")
    print(f"   starter image model: {IMAGE_MODEL['name']}"
          f" (about {IMAGE_MODEL['approx_gb']} GB, will download if missing)")

    if add_model is not None:
        # Later door: download only the new model; saves/settings untouched,
        # old model stays installed. Config model switches to the new pick.
        if check_only:
            print("Check only — nothing changed."); return 0
        os.makedirs(dest, exist_ok=True)
        ollama = fetch_ollama(dest) or ollama
        if not ollama:
            print("   ollama unavailable — install Ollama, then rerun --add-model"); return 1
        if not have_model and not pull_model(ollama, model, hw["vendor"], models_dir):
            print("   model download failed; rerun --add-model to retry"); return 1
        cfg_path = os.path.join(dest, "alice-config.json")
        cfg = {}
        try:
            cfg = json.load(open(cfg_path))
        except (OSError, ValueError):
            pass
        cfg.update(model=model, num_ctx=plan["num_ctx"], num_gpu=plan["num_gpu"],
                   models_dir=models_dir, vendor=hw["vendor"])
        with open(cfg_path, "w") as f:
            json.dump(cfg, f, indent=2)
        print(f"Done. {model} added; previous models kept. Start Alice and pick it in Model.")
        return 0

    print("4. Prep — where Alice will live")
    print(f"   {dest} (your saves and password file are never overwritten)")
    if check_only:
        print("Check only — nothing changed.")
        return 0

    print("5. Install — copy the workbench")
    os.makedirs(dest, exist_ok=True)
    for root, dirs, files in os.walk(SRC):
        dirs[:] = [d for d in dirs if d not in EXCLUDE]
        rel = os.path.relpath(root, SRC)
        for f in files:
            if f in EXCLUDE or f.endswith(".log"):
                continue
            target = os.path.join(dest, rel, f)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(os.path.join(root, f), target)

    config = {"model": model, "num_ctx": plan["num_ctx"],
              "num_gpu": plan["num_gpu"], "vendor": hw["vendor"],
              "models_dir": models_dir,
              "sd_max_vram_gb": sd_max_vram_gb(hw["vramMb"])}

    if not no_fetch:
        print("6. Fetch — everything Alice needs, checksum-verified")
        ollama = fetch_ollama(dest) or ollama
        if ollama:
            config["ollama_path"] = ollama
            if not have_model:
                print(f"   model {model} — one-time download into {models_dir}")
                if not pull_model(ollama, model, hw["vendor"], models_dir):
                    print("   model download failed; rerun install to retry")
        else:
            print("   ollama unavailable — model downloads after Ollama is installed")
        sd_cli = fetch_sd(dest)
        if sd_cli:
            config["sd_cli"] = sd_cli
        sd_model = fetch_image_model(dest)
        if sd_model:
            config["sd_model"] = sd_model

    config_path = os.path.join(dest, "alice-config.json")
    if not os.path.exists(config_path):
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)
        print(f"   wrote {config_path}")
    else:
        # Fill in fetched paths without touching choices already set.
        try:
            with open(config_path) as f:
                existing = json.load(f)
        except (OSError, ValueError):
            existing = {}
        added = {k: v for k, v in config.items() if k not in existing}
        if added:
            existing.update(added)
            with open(config_path, "w") as f:
                json.dump(existing, f, indent=2)
            print(f"   alice-config.json: added {', '.join(sorted(added))}, choices kept")
        else:
            print("   alice-config.json already exists — left as you set it")

    launch = "launch-alice.bat" if WIN else "./launch-alice.sh"
    print(f"Done. Start Alice:  {os.path.join(dest, launch)}")
    print("Then open:          http://127.0.0.1:8081")
    return 0


if __name__ == "__main__":
    sys.exit(main())
