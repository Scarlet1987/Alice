#!/usr/bin/env python3
"""Identify the graphics card, plainly, on NVIDIA / AMD / Intel.

Parsers take text so they can be tested with mocked hardware IDs;
detect() gathers the real text (nvidia-smi, lspci, Windows registry).
"""
import json
import re
import shutil
import subprocess
import sys


def vendor_from_name(text):
    lower = text.lower()
    if any(k in lower for k in ("nvidia", "geforce", "quadro", "rtx ", "gtx ", "tesla")):
        return "Nvidia"
    if any(k in lower for k in ("amd", "radeon", "ati ", "firepro", "instinct")):
        return "AMD"
    if any(k in lower for k in ("intel", "iris", "uhd", "arc")):
        return "Intel"
    return "Unknown"


def _with_vendor(name, vendor):
    lower = name.lower()
    prefix = {"Nvidia": "NVIDIA", "AMD": "AMD", "Intel": "Intel"}.get(vendor)
    if prefix and prefix.lower() not in lower:
        return f"{prefix} {name}"
    return name


def gpu_name_from_lspci(output):
    """Discrete card first (3D controller), bracketed marketing name wins."""
    if not output:
        return "Unknown GPU"
    three_d = vga = display = None
    for line in output.splitlines():
        if "3D controller" in line:
            three_d = three_d or line
        elif "VGA" in line:
            vga = vga or line
        elif "Display controller" in line:
            display = display or line
    line = three_d or vga or display
    if not line or ":" not in line:
        return "Unknown GPU"
    rest = line.split(":", 1)[1].strip()
    if ":" in rest:
        rest = rest.split(":", 1)[1].strip()
    if not rest:
        return "Unknown GPU"
    vendor = vendor_from_name(rest)
    for bracket in re.findall(r"\[([^\]]+)\]", rest):
        bracket = bracket.strip()
        if vendor_from_name(bracket) != "Unknown" and "amd/ati" not in bracket.lower():
            return _with_vendor(bracket, vendor)
    cleaned = re.sub(r"\[.*?\]", "", rest)
    cleaned = re.sub(r"\(rev [^)]*\)", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "Unknown GPU"


def pick_driver_desc(descs):
    """Windows registry DriverDesc lines: discrete beats Intel iGPU."""
    intel = other = None
    for raw in descs:
        desc = raw.strip()
        if not desc:
            continue
        vendor = vendor_from_name(desc)
        if vendor in ("Nvidia", "AMD"):
            return desc
        if vendor == "Intel":
            intel = intel or desc
        else:
            other = other or desc
    return intel or other


def parse_nvidia_smi(stdout):
    """Largest card's (name, vram_mb) from name,memory.total CSV."""
    best_name, best_vram = "Unknown GPU", 0
    for line in stdout.splitlines():
        if "," not in line:
            continue
        name, _, rest = line.partition(",")
        name = name.strip()
        if not name:
            continue
        digits = re.search(r"(\d+)", rest)
        vram = int(digits.group(1)) if digits else 0
        if vram > best_vram or best_name == "Unknown GPU":
            best_name = name
            best_vram = max(best_vram, vram)
    return best_name, best_vram


def _run(cmd):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return res.stdout if res.returncode == 0 else ""
    except Exception:
        return ""


def detect():
    name, vram_mb = "Unknown GPU", 0
    smi = shutil.which("nvidia-smi")
    if not smi and sys.platform.startswith("win"):
        for path in (
            r"C:\Windows\System32\nvidia-smi.exe",
            r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe",
        ):
            if shutil.os.path.exists(path):
                smi = path
                break
    if smi:
        name, vram_mb = parse_nvidia_smi(
            _run([smi, "--query-gpu=name,memory.total",
                  "--format=csv,noheader,nounits"]))
    if name == "Unknown GPU" and shutil.which("lspci"):
        name = gpu_name_from_lspci(_run(["lspci"]))
    if name == "Unknown GPU" and sys.platform.startswith("win"):
        out = _run(["powershell", "-command",
                    r"Get-ItemProperty 'HKLM:\SYSTEM\ControlSet001\Control\Class"
                    r"\{4d36e968-e325-11ce-bfc1-08002be10318}\*' "
                    r"-ErrorAction SilentlyContinue | "
                    r"Select-Object -ExpandProperty DriverDesc"])
        name = pick_driver_desc(out.splitlines()) or name
    return {"vendor": vendor_from_name(name), "gpuName": name, "vramMb": vram_mb}


if __name__ == "__main__":
    print(json.dumps(detect()))
