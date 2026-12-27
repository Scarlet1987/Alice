#!/usr/bin/env python3
"""Identify the graphics card, plainly, on NVIDIA / AMD / Intel.

AMD/Intel VRAM measured too, discrete-first
ordering on every OS. Parsers take text so they can be tested with
mocked hardware IDs; detect() gathers the real text.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys


def vendor_from_name(text):
    lower = (text or "").lower()
    if any(k in lower for k in ("nvidia", "geforce", "quadro", "rtx ", "gtx ", "tesla")):
        return "Nvidia"
    if any(k in lower for k in ("amd", "radeon", "ati ", "firepro", "instinct")):
        return "AMD"
    if any(k in lower for k in ("intel", "iris", "uhd", "arc")):
        return "Intel"
    return "Unknown"


def _with_vendor(name, vendor):
    prefix = {"Nvidia": "NVIDIA", "AMD": "AMD", "Intel": "Intel"}.get(vendor)
    if prefix and prefix.lower() not in name.lower():
        return f"{prefix} {name}"
    return name


def _name_from_lspci_line(line):
    rest = line.split(":", 1)[1].strip() if ":" in line else ""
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
    return re.sub(r"\s+", " ", cleaned).strip() or "Unknown GPU"


def gpu_name_from_lspci(output):
    """Discrete card first: 3D controller, then a discrete VGA card,
    then Intel iGPU last — regardless of line order."""
    if not output:
        return "Unknown GPU"
    candidates = []  # (rank, name); lower rank wins
    for line in output.splitlines():
        if not any(k in line for k in ("3D controller", "VGA", "Display controller")):
            continue
        name = _name_from_lspci_line(line)
        vendor = vendor_from_name(name)
        if "3D controller" in line:
            rank = 0
        elif vendor in ("Nvidia", "AMD"):
            rank = 1
        elif vendor == "Intel":
            rank = 3
        else:
            rank = 2
        candidates.append((rank, name))
    if not candidates:
        return "Unknown GPU"
    candidates.sort(key=lambda c: c[0])
    return candidates[0][1]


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


def parse_rocm_smi(stdout):
    """AMD VRAM (MB) from `rocm-smi --showmeminfo vram` text."""
    best = 0
    for line in stdout.splitlines():
        m = re.search(r"VRAM Total Memory \(B\):\s*(\d+)", line)
        if m:
            best = max(best, int(m.group(1)) // (1024 * 1024))
    return best


def parse_sysfs_vram(text):
    """AMD VRAM (MB) from /sys/class/drm/card*/device/mem_info_vram_total."""
    try:
        return int(text.strip()) // (1024 * 1024)
    except (ValueError, AttributeError):
        return 0


def parse_windows_registry(json_text):
    """(name, vram_mb) from PowerShell JSON of DriverDesc + qwMemorySize.
    Discrete beats iGPU; among discrete, largest VRAM wins."""
    try:
        data = json.loads(json_text)
    except (ValueError, TypeError):
        return "Unknown GPU", 0
    if isinstance(data, dict):
        data = [data]
    best = None  # (rank, -vram_mb, name, vram_mb)
    for entry in data or []:
        name = (entry.get("DriverDesc") or "").strip()
        if not name:
            continue
        vram_mb = int(entry.get("qwMemorySize") or 0) // (1024 * 1024)
        vendor = vendor_from_name(name)
        rank = 0 if vendor in ("Nvidia", "AMD") else 1 if vendor == "Intel" else 2
        cand = (rank, -vram_mb, name, vram_mb)
        if best is None or cand < best:
            best = cand
    return (best[2], best[3]) if best else ("Unknown GPU", 0)


def _run(cmd):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return res.stdout if res.returncode == 0 else ""
    except Exception:
        return ""


def _amd_vram_mb():
    best = 0
    for path in glob.glob("/sys/class/drm/card*/device/mem_info_vram_total"):
        try:
            with open(path) as f:
                best = max(best, parse_sysfs_vram(f.read()))
        except OSError:
            pass
    if not best and shutil.which("rocm-smi"):
        best = parse_rocm_smi(_run(["rocm-smi", "--showmeminfo", "vram"]))
    return best


def detect():
    name, vram_mb = "Unknown GPU", 0
    smi = shutil.which("nvidia-smi")
    if not smi and sys.platform.startswith("win"):
        for path in (r"C:\Windows\System32\nvidia-smi.exe",
                     r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"):
            if os.path.exists(path):
                smi = path
                break
    if smi:
        name, vram_mb = parse_nvidia_smi(
            _run([smi, "--query-gpu=name,memory.total",
                  "--format=csv,noheader,nounits"]))
    if name == "Unknown GPU" and sys.platform.startswith("win"):
        out = _run(["powershell", "-command",
                    r"Get-ItemProperty 'HKLM:\SYSTEM\ControlSet001\Control\Class"
                    r"\{4d36e968-e325-11ce-bfc1-08002be10318}\*' "
                    r"-ErrorAction SilentlyContinue | "
                    r"Select-Object DriverDesc,qwMemorySize | ConvertTo-Json"])
        name, vram_mb = parse_windows_registry(out)
    if name == "Unknown GPU" and shutil.which("lspci"):
        name = gpu_name_from_lspci(_run(["lspci"]))
    if not vram_mb and vendor_from_name(name) == "AMD":
        vram_mb = _amd_vram_mb()
    return {"vendor": vendor_from_name(name), "gpuName": name, "vramMb": vram_mb}


if __name__ == "__main__":
    print(json.dumps(detect()))
