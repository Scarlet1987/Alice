#!/usr/bin/env python3
"""VRAM-aware sizing, health verdict, sd cap. Pure functions, mock-tested.

"""

def model_plan(vram_mb, vendor="Unknown"):
    """Pick a starter model + context that fits the card, plain words."""
    gb = (vram_mb or 0) / 1024
    if gb >= 11:
        plan = dict(model="qwen3:8b", approx_gb=5.2, num_ctx=10240, num_gpu=999,
                    note="room to spare; a 12B model is an option in the picker")
    elif gb >= 7:
        plan = dict(model="qwen3:8b", approx_gb=5.2, num_ctx=10240, num_gpu=999,
                    note="the 8 GB fit Alice is proven on")
    elif gb >= 5:
        plan = dict(model="qwen3:8b", approx_gb=5.2, num_ctx=4096, num_gpu=999,
                    note="tight: shorter memory window so the model fits the card")
    elif gb >= 3.5:
        plan = dict(model="qwen3:4b", approx_gb=2.5, num_ctx=4096, num_gpu=999,
                    note="smaller model, sized to the card")
    elif gb > 0:
        plan = dict(model="qwen3:4b", approx_gb=2.5, num_ctx=2048, num_gpu=0,
                    note="card too small for the model; runs on CPU, slower")
    else:
        plan = dict(model="qwen3:4b", approx_gb=2.5, num_ctx=4096, num_gpu=999,
                    note="VRAM unknown; safe starter, check health after first reply")
    plan["vram_gb"] = round(gb, 1)
    plan["plain"] = (
        f"Your card has {plan['vram_gb']} GB. Starter model {plan['model']} "
        f"(about {plan['approx_gb']} GB), memory window {plan['num_ctx']}. {plan['note']}."
        if gb else
        f"Could not measure VRAM. Starter model {plan['model']} "
        f"(about {plan['approx_gb']} GB), memory window {plan['num_ctx']}. {plan['note']}.")
    return plan


def health_verdict(ps_data, model):
    """GPU / CPU / partial / not-loaded from Ollama /api/ps size vs size_vram."""
    for m in (ps_data or {}).get("models", []):
        if m.get("name") == model or m.get("model") == model:
            size, vram = m.get("size") or 0, m.get("size_vram") or 0
            if not size:
                return {"where": "unknown", "plain": "Model loaded; Ollama did not report where."}
            ratio = vram / size
            if ratio >= 0.95:
                return {"where": "gpu", "vram_ratio": round(ratio, 2),
                        "plain": "Model is on the graphics card."}
            if ratio <= 0.01:
                return {"where": "cpu", "vram_ratio": 0,
                        "plain": "Model is running on CPU, not the graphics card — "
                                 "replies will be slow. Check the GPU backend "
                                 "(AMD: Vulkan; NVIDIA: CUDA driver)."}
            return {"where": "partial", "vram_ratio": round(ratio, 2),
                    "plain": f"Model is split: {round(ratio*100)}% on the graphics "
                             "card, the rest on CPU. A smaller model or shorter "
                             "memory window would fit fully."}
    return {"where": "not-loaded", "plain": "Model not loaded yet; send a message first."}


def sd_max_vram_gb(vram_mb):
    """sd-cli --max-vram from card size: leave ~2 GB for the desktop."""
    if not vram_mb:
        return 4
    return max(2, min(12, int(vram_mb / 1024) - 2))


def ollama_env(vendor):
    """Extra env for `ollama serve`. NVIDIA CUDA is automatic; AMD needs
    the Vulkan backend switched on (ROCm does not cover RX 580-class)."""
    if vendor == "AMD":
        return {"OLLAMA_VULKAN": "1"}
    return {}


CATALOG = [
    dict(model="qwen3:8b", approx_gb=5.2, label="Qwen3 8B — stronger writing"),
    dict(model="qwen3:4b", approx_gb=2.5, label="Qwen3 4B — lighter, longer window on small cards"),
]

def recommended_models(vram_mb, vendor="Unknown"):
    """Recommendation pop-up list for a card; first entry pre-picked."""
    plan = model_plan(vram_mb, vendor)
    gb = (vram_mb or 0) / 1024
    out = []
    for c in CATALOG:
        fits = gb == 0 or c["approx_gb"] + 0.8 <= gb
        ctx = 10240 if gb >= 7 else 4096
        if c["model"] == "qwen3:4b" and 5 <= gb < 7:
            ctx = 8192
        out.append({**c, "num_ctx": ctx, "num_gpu": plan["num_gpu"] if fits else 0,
                    "fits": fits, "recommended": c["model"] == plan["model"],
                    "plain": ("Recommended for your card." if c["model"] == plan["model"]
                              else "Fits your card." if fits else
                              "Too big for your card — would spill to CPU.")})
    out.sort(key=lambda r: not r["recommended"])
    return out

def custom_fit(model, vram_mb):
    """Plain fit warning for a typed Ollama name (size guessed from tag)."""
    import re
    m = re.search(r"(\d+(?:\.\d+)?)\s*b\b", (model or "").lower())
    gb = (vram_mb or 0) / 1024
    if not m or not gb:
        return {"fits": None, "plain": "Size unknown from the name; Alice will check health after first reply."}
    approx = float(m.group(1)) * 0.65
    fits = approx + 0.8 <= gb
    return {"fits": fits, "approx_gb": round(approx, 1),
            "plain": f"About {approx:.1f} GB — " + ("fits your card." if fits else "likely too big for your card; expect CPU spill.")}
