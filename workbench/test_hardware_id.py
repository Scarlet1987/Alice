#!/usr/bin/env python3
"""Mocked hardware-ID tests: NVIDIA RTX 3050, AMD, Intel. No real GPU needed."""
import unittest

from hardware_id import (
    gpu_name_from_lspci,
    parse_nvidia_smi,
    pick_driver_desc,
    vendor_from_name,
)


class HardwareIdTest(unittest.TestCase):
    def test_vendor_from_name(self):
        self.assertEqual(vendor_from_name("NVIDIA GeForce RTX 3050"), "Nvidia")
        self.assertEqual(vendor_from_name("AMD Radeon RX 580"), "AMD")
        self.assertEqual(vendor_from_name("Intel UHD Graphics 630"), "Intel")
        self.assertEqual(vendor_from_name("Microsoft Basic Display"), "Unknown")

    def test_lspci_prefers_discrete_rtx_3050(self):
        lspci = (
            "00:02.0 VGA compatible controller: Intel Corporation UHD Graphics 630 (rev 02)\n"
            "01:00.0 3D controller: NVIDIA Corporation GA107M "
            "[GeForce RTX 3050 Mobile] (rev a1)\n"
        )
        self.assertEqual(gpu_name_from_lspci(lspci), "NVIDIA GeForce RTX 3050 Mobile")

    def test_lspci_amd_bracketed_name(self):
        lspci = ("05:00.0 VGA compatible controller: Advanced Micro Devices, Inc. "
                 "[AMD/ATI] Ellesmere [Radeon RX 580] (rev e7)")
        self.assertEqual(gpu_name_from_lspci(lspci), "AMD Radeon RX 580")

    def test_windows_driver_desc_discrete_wins(self):
        self.assertEqual(
            pick_driver_desc(["Intel(R) UHD Graphics 630", "NVIDIA GeForce RTX 3050"]),
            "NVIDIA GeForce RTX 3050",
        )
        self.assertIsNone(pick_driver_desc(["", "  "]))

    def test_nvidia_smi_parse(self):
        name, vram = parse_nvidia_smi("NVIDIA GeForce RTX 3050, 6144 MiB\n")
        self.assertEqual((name, vram), ("NVIDIA GeForce RTX 3050", 6144))


if __name__ == "__main__":
    unittest.main()
