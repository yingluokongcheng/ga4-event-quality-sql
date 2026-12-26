"""Offline regression tests for read-only verification and cache restoration."""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import download


class DownloadTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.raw = self.root / "data/raw"
        self.manifest = self.root / "provenance/source_manifest.json"
        self.manifest.parent.mkdir()
        self.entry = dict(path="folder/part.parquet", size=3,
                          sha=hashlib.sha1(b"blob 3\0abc").hexdigest(),
                          sha256=hashlib.sha256(b"abc").hexdigest())
        self.manifest.write_text(json.dumps({"files": [self.entry]}), encoding="utf-8")
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(download, "ROOT", self.root))
        stack.enter_context(patch.object(sys, "argv", ["download.py", "--verify-only"]))
        self.urlopen = stack.enter_context(patch.object(
            download.urllib.request, "urlopen", side_effect=AssertionError("Unexpected download")))

    def restore(self):
        with patch.object(sys, "argv", ["download.py"]):
            download.main()

    def test_absent_cache_stays_absent(self):
        with self.assertRaisesRegex(ValueError, "Parquet"):
            download.main()
        self.assertFalse(self.raw.exists())

    def test_read_only_on_success_and_checksum_failure(self):
        self.raw.mkdir(parents=True)
        part = self.raw / "part.parquet"
        part.write_bytes(b"abc")
        original = self.manifest.read_bytes()
        with patch.object(Path, "write_text", side_effect=AssertionError("Unexpected write")):
            download.main()
        self.assertEqual(original, self.manifest.read_bytes())
        self.entry["sha256"] = "0" * 64
        bad = json.dumps({"files": [self.entry]}).encode()
        self.manifest.write_bytes(bad)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            download.main()
        self.assertEqual(bad, self.manifest.read_bytes())
        self.assertEqual(part.read_bytes(), b"abc")

    def test_unlisted_parquet_fails(self):
        self.raw.mkdir(parents=True)
        (self.raw / "part.parquet").write_bytes(b"abc")
        (self.raw / "extra.parquet").touch()
        with self.assertRaisesRegex(ValueError, "Parquet"):
            download.main()
        with self.assertRaisesRegex(ValueError, "Parquet"):
            self.restore()

    def test_download_then_reuse_verified_cache_without_rewriting_manifest(self):
        original = self.manifest.read_bytes()
        self.urlopen.side_effect = [io.BytesIO(b"abc")]
        self.restore()
        self.restore()
        self.urlopen.assert_called_once_with(
            f"https://raw.githubusercontent.com/{download.REPO}/{download.COMMIT}/folder/part.parquet",
            timeout=90)
        self.assertEqual((self.raw / "part.parquet").read_bytes(), b"abc")
        self.assertEqual(self.manifest.read_bytes(), original)

    def test_rejected_download_never_enters_cache(self):
        for content, error in [(b"ab", "Size"), (b"xyz", "Git blob"), (b"abc", "SHA-256")]:
            with self.subTest(error=error):
                if error == "SHA-256":
                    self.entry["sha256"] = "0" * 64
                    self.manifest.write_text(json.dumps({"files": [self.entry]}), encoding="utf-8")
                original = self.manifest.read_bytes()
                self.urlopen.side_effect = [io.BytesIO(content)]
                with self.assertRaisesRegex(ValueError, error):
                    self.restore()
                self.assertEqual(list(self.raw.iterdir()), [])
                self.assertEqual(self.manifest.read_bytes(), original)

    def test_only_verified_replacement_can_repair_corrupt_cache(self):
        self.raw.mkdir(parents=True)
        part = self.raw / "part.parquet"
        part.write_bytes(b"old")
        self.urlopen.side_effect = [io.BytesIO(b"bad"), io.BytesIO(b"abc"), io.BytesIO(b"abc")]
        with self.assertRaisesRegex(ValueError, "Git blob"):
            self.restore()
        self.assertEqual(part.read_bytes(), b"old")
        with patch.object(Path, "replace", side_effect=PermissionError("locked")):
            with self.assertRaises(PermissionError):
                self.restore()
        self.assertEqual(list(self.raw.iterdir()), [part])
        self.assertEqual(part.read_bytes(), b"old")
        self.restore()
        self.assertEqual(part.read_bytes(), b"abc")
        download.main()

    def test_incomplete_or_duplicate_pins_fail_before_download(self):
        unsigned = dict(self.entry)
        del unsigned["sha256"]
        for entries in ([], [unsigned], [self.entry, self.entry]):
            with self.subTest(entries=entries):
                self.manifest.write_text(json.dumps({"files": entries}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "manifest"):
                    self.restore()
                self.assertFalse(self.raw.exists())

    def test_bootstrap_pins_hash_after_verification(self):
        self.manifest.unlink()
        entry = dict(self.entry, path="ga4_data/fct/fact_events/part.parquet")
        del entry["sha256"]
        tree = json.dumps({"tree": [entry]}).encode()
        self.urlopen.side_effect = [io.BytesIO(tree), io.BytesIO(b"bad"),
                                    io.BytesIO(tree), io.BytesIO(b"abc")]
        with self.assertRaisesRegex(ValueError, "Git blob"):
            self.restore()
        self.assertFalse(self.manifest.exists())
        self.restore()
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        self.assertEqual(manifest["files"], [dict(entry, sha256=self.entry["sha256"])])
        download.main()
