"""Verification must leave the pinned manifest and local input cache untouched."""
import hashlib
import json
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import download


class VerifyOnlyTests(unittest.TestCase):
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
        stack.enter_context(patch.object(download.urllib.request, "urlopen",
                                         side_effect=AssertionError("Unexpected download")))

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
