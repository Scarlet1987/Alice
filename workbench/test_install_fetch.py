#!/usr/bin/env python3
"""Mock tests: fetch verification, safe extract, pinned assets."""
import hashlib
import os
import tempfile
import unittest
import zipfile
from unittest import mock

import install_alice as ia


class FetchTest(unittest.TestCase):
    def test_pinned_sd_assets_have_sha256(self):
        for name, sha in ia.SD_ASSETS.values():
            self.assertIn("vulkan", name)
            self.assertEqual(len(sha), 64)
        self.assertEqual(len(ia.IMAGE_MODEL["sha256"]), 64)

    def test_download_rejects_bad_checksum(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "f.bin")
            fake = mock.MagicMock()
            fake.__enter__ = lambda s: mock.Mock(read=lambda n=-1: b"")
            # copyfileobj needs a readable; use a real temp source via urlopen mock
            import io
            ctx = mock.MagicMock()
            ctx.__enter__.return_value = io.BytesIO(b"hello")
            with mock.patch.object(ia.urllib.request, "urlopen", return_value=ctx):
                ok = ia.download("https://example.invalid/f", dest,
                                 hashlib.sha256(b"other").hexdigest(), "f")
            self.assertFalse(ok)
            self.assertFalse(os.path.exists(dest))

    def test_download_keeps_verified_existing(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "f.bin")
            with open(dest, "wb") as f:
                f.write(b"hello")
            self.assertTrue(ia.download(
                "https://example.invalid/f", dest,
                hashlib.sha256(b"hello").hexdigest(), "f"))

    def test_safe_extract_blocks_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            zpath = os.path.join(d, "evil.zip")
            with zipfile.ZipFile(zpath, "w") as z:
                z.writestr("../evil.txt", "x")
            with self.assertRaises(ValueError):
                ia.safe_extract_zip(zpath, os.path.join(d, "out"))

    def test_ollama_asset_name_by_platform(self):
        payload = {"assets": [
            {"name": "ollama-windows-amd64.zip", "browser_download_url": "u1",
             "digest": "sha256:" + "a" * 64},
            {"name": "ollama-linux-amd64.tar.zst", "browser_download_url": "u2",
             "digest": "sha256:" + "b" * 64}]}
        import io, json
        ctx = mock.MagicMock()
        ctx.__enter__.return_value = io.BytesIO(json.dumps(payload).encode())
        with mock.patch.object(ia.urllib.request, "urlopen", return_value=ctx):
            name, url, sha = ia.ollama_asset()
        self.assertIn(name, ("ollama-windows-amd64.zip", "ollama-linux-amd64.tar.zst"))
        self.assertEqual(len(sha), 64)


if __name__ == "__main__":
    unittest.main()
