"""Failure modes of the cache-only runner. No real data or third-party packages needed."""

import hashlib
from importlib import metadata
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_reproduction as verifier


class ReproductionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_no_missing_extra_or_changed_report_can_pass(self):
        folder = self.root / "reports"
        folder.mkdir()
        expected = {"reports/a.csv": hashlib.sha256(b"original").hexdigest()}
        with self.assertRaisesRegex(ValueError, "1 missing"):
            verifier.compare(self.root, expected)
        output = folder / "a.csv"
        output.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "differs"):
            verifier.compare(self.root, expected)
        output.write_bytes(b"original")
        verifier.compare(self.root, expected)
        (folder / "extra.csv").touch()
        with self.assertRaisesRegex(ValueError, "1 unexpected"):
            verifier.compare(self.root, expected)

    def test_excludes_retained_verification_and_requires_full_inventory(self):
        names = {f"reports/analysis/{i}.csv": True for i in range(35)}
        names[verifier.RETAINED.replace("/", "\\")] = True
        inventory = {"fresh_database_rebuild": {"byte_identical_exports": names}}
        files = verifier.reference_files(inventory)
        self.assertEqual(len(files), 35)
        self.assertNotIn(verifier.RETAINED, files)
        names["reports/analysis/1.csv"] = False
        with self.assertRaises(ValueError):
            verifier.reference_files(inventory)

    def test_copy_excludes_existing_reports_and_unlisted_files(self):
        source = self.root / "source"
        dest = self.root / "scratch"
        (source / "reports").mkdir(parents=True)
        (source / "reports/prior.csv").touch()
        (source / "other.txt").touch()
        (source / "app.py").touch()
        (source / "part.parquet").write_bytes(b"fixture")
        package = {"app.py": verifier.sha(source / "app.py"), "reports/prior.csv": ""}
        verifier.prepare(source, dest, source, package, {"part.parquet"})
        actual = {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}
        self.assertEqual(actual, {"app.py", "data/raw/part.parquet"})

    def test_partial_cache_and_unlisted_files_fail_closed(self):
        items = [dict(path=f"{n}.parquet") for n in range(114)]
        manifest = dict(commit=verifier.COMMIT, files=items)
        (self.root / "unexpected.parquet").touch()
        with self.assertRaisesRegex(ValueError, "114 missing, 1 unexpected"):
            verifier.cache_files(self.root, manifest)
        items[1]["path"] = items[0]["path"]
        with self.assertRaisesRegex(ValueError, "114 distinct"):
            verifier.cache_files(self.root, manifest)

    def test_version_mismatch_or_missing_package_explained(self):
        with patch.object(metadata, "version", side_effect=["1.0", metadata.PackageNotFoundError()]):
            with self.assertRaisesRegex(ValueError, "alpha needs 2.0.*beta needs 1.0.*missing"):
                verifier.check_versions("alpha==2.0\nbeta==1.0\n")

    def test_preflight_only_does_not_run_builds(self):
        with patch.object(verifier, "preflight", return_value=({}, {"one"}, {"input"})), \
                patch.object(verifier, "run", side_effect=AssertionError("unexpected subprocess")):
            result = verifier.reproduce(self.root, self.root, check_only=True)
        self.assertEqual(result, dict(preflight_passed=True, verified_inputs=1, reference_outputs=1))

    def test_incomplete_test_runs_cannot_pass(self):
        self.assertEqual(verifier.passed_tests("Ran 40 tests in 1s\n\nOK\n"), 40)
        for log in ("", "Ran 0 tests in 0s\nOK", "Ran 4 tests in 1s\nOK (skipped=1)",
                    "Ran 4 tests in 1s\nFAILED"):
            with self.subTest(log=log), self.assertRaises(ValueError):
                verifier.passed_tests(log)

    def test_audit_errors_keep_codes_and_last_phase_without_raw_text(self):
        for error, line, code in (("FileExistsError", 159, "[WinError 183]"),
                                  ("_duckdb.IOException", 160, "[Errno 13]"),
                                  ("_duckdb.OutOfMemoryException", 165, "")):
            stderr = f'  File "fixture/scripts/audit.py", line {line}, in main\n{error}: {code} private-row'
            child = subprocess.CompletedProcess([], 1, "Built 01_stage.sql\nBuilt 02_paths.sql\n", stderr)
            with self.subTest(error=error), patch.object(subprocess, "run", return_value=child) as run:
                with self.assertRaises(ValueError) as caught:
                    verifier.run(self.root, "scripts/audit.py")
                run.assert_called_once()
                message = str(caught.exception)
                for field in ("exit=1", "type=" + error, f"audit_line={line}", "last_built=02_paths"):
                    self.assertIn(field, message)
                if code:
                    self.assertIn(code[1:-1].replace(" ", "="), message)
                self.assertNotIn("fixture", message)
                self.assertNotIn("private-row", message)

    def test_native_exit_and_unrecognized_text_do_not_fake_a_stage(self):
        child = subprocess.CompletedProcess([], 17, "Built private.sql\n", "PrivateError: private")
        self.assertEqual(verifier.audit_failure(child), "exit=17, type=other, last_built=none_reported")
        child.stderr = ""
        self.assertEqual(verifier.audit_failure(child), "exit=17, last_built=none_reported")


if __name__ == "__main__":
    unittest.main()
