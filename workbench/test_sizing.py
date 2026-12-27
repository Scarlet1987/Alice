#!/usr/bin/env python3
"""Mock tests: hardware ID + sizing/health. No real GPU needed."""
import json
import unittest

from hardware_id import (gpu_name_from_lspci, parse_nvidia_smi,
                         parse_rocm_smi, parse_sysfs_vram,
                         parse_windows_registry, pick_driver_desc,
                         vendor_from_name)
from sizing import health_verdict, model_plan, ollama_env, sd_max_vram_gb


class HardwareIdV2Test(unittest.TestCase):
    def test_vendor(self):
        self.assertEqual(vendor_from_name("NVIDIA GeForce RTX 3050"), "Nvidia")
        self.assertEqual(vendor_from_name("AMD Radeon RX 580"), "AMD")
        self.assertEqual(vendor_from_name("Intel UHD Graphics 630"), "Intel")

    def test_lspci_igpu_first_amd_wins(self):  # the old first-VGA bug
        lspci = ("00:02.0 VGA compatible controller: Intel Corporation UHD Graphics 630 (rev 02)\n"
                 "05:00.0 VGA compatible controller: Advanced Micro Devices, Inc. "
                 "[AMD/ATI] Ellesmere [Radeon RX 580] (rev e7)\n")
        self.assertEqual(gpu_name_from_lspci(lspci), "AMD Radeon RX 580")

    def test_lspci_rtx_3050(self):
        lspci = ("00:02.0 VGA compatible controller: Intel Corporation UHD Graphics 630\n"
                 "01:00.0 3D controller: NVIDIA Corporation GA107M [GeForce RTX 3050 Mobile]\n")
        self.assertEqual(gpu_name_from_lspci(lspci), "NVIDIA GeForce RTX 3050 Mobile")

    def test_windows_amd_desc_and_vram(self):
        reg = json.dumps([
            {"DriverDesc": "Intel(R) UHD Graphics 630", "qwMemorySize": 1073741824},
            {"DriverDesc": "AMD Radeon RX 580", "qwMemorySize": 8589934592}])
        self.assertEqual(parse_windows_registry(reg), ("AMD Radeon RX 580", 8192))

    def test_windows_dual_nvidia_largest_wins(self):
        reg = json.dumps([
            {"DriverDesc": "NVIDIA GeForce RTX 3050", "qwMemorySize": 6442450944},
            {"DriverDesc": "NVIDIA GeForce RTX 4070", "qwMemorySize": 12884901888}])
        self.assertEqual(parse_windows_registry(reg), ("NVIDIA GeForce RTX 4070", 12288))

    def test_amd_vram_parsers(self):
        self.assertEqual(parse_sysfs_vram("8589934592\n"), 8192)
        self.assertEqual(parse_sysfs_vram("junk"), 0)
        self.assertEqual(parse_rocm_smi(
            "GPU[0] : VRAM Total Memory (B): 8589934592\n"), 8192)

    def test_nvidia_smi_dual_largest(self):
        self.assertEqual(parse_nvidia_smi(
            "NVIDIA GeForce RTX 3050, 6144\nNVIDIA GeForce RTX 4070, 12288\n"),
            ("NVIDIA GeForce RTX 4070", 12288))

    def test_pick_driver_desc(self):
        self.assertEqual(pick_driver_desc(
            ["Intel(R) UHD Graphics 630", "AMD Radeon RX 580"]), "AMD Radeon RX 580")


class SizingTest(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual(model_plan(4096)["model"], "qwen3:4b")          # 4 GB
        p6 = model_plan(6144)                                             # RTX 3050 6 GB
        self.assertEqual((p6["model"], p6["num_ctx"]), ("qwen3:8b", 4096))
        p8 = model_plan(8192)                                             # RX 580 8 GB
        self.assertEqual((p8["model"], p8["num_ctx"], p8["num_gpu"]),
                         ("qwen3:8b", 10240, 999))
        self.assertEqual(model_plan(16384)["num_ctx"], 10240)             # 16 GB
        self.assertEqual(model_plan(2048)["num_gpu"], 0)                  # CPU, said plainly
        self.assertIn("Your card has 6.0 GB", p6["plain"])

    def test_health_verdict(self):
        ps = lambda size, vram: {"models": [{"name": "qwen3:8b", "size": size, "size_vram": vram}]}
        self.assertEqual(health_verdict(ps(100, 100), "qwen3:8b")["where"], "gpu")
        self.assertEqual(health_verdict(ps(100, 0), "qwen3:8b")["where"], "cpu")
        self.assertEqual(health_verdict(ps(100, 60), "qwen3:8b")["where"], "partial")
        self.assertEqual(health_verdict({"models": []}, "qwen3:8b")["where"], "not-loaded")

    def test_sd_cap_and_env(self):
        self.assertEqual([sd_max_vram_gb(m) for m in (4096, 6144, 8192, 12288, 16384, 0)],
                         [2, 4, 6, 10, 12, 4])
        self.assertEqual(ollama_env("AMD"), {"OLLAMA_VULKAN": "1"})
        self.assertEqual(ollama_env("Nvidia"), {})


if __name__ == "__main__":
    unittest.main()
