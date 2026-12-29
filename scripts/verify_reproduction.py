"""Rebuild the fixed GA4 snapshot from a local cache in a disposable workspace."""

import argparse
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

if __package__:
    from .download import COMMIT, verify
else:
    from download import COMMIT, verify

ROOT = Path(__file__).resolve().parents[1]
RETAINED = "reports/audit_v1/reproduction_check.json"
BUILD = ("scripts/audit.py", "scripts/build_analysis.py", "scripts/report_analysis.py")
REQUIRED_TESTS = {"test_app.py", "test_reporting.py", "test_semantics.py",
                  "test_verify_only.py", "test_zero_cart_runs.py", "test_saved_sessions.py",
                  "test_reproduction.py"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def regular(root, name):
    path = PurePosixPath(name)
    if not path.parts or path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
        raise ValueError("Invalid file name in inventory")
    item = root / name
    if not item.is_file() or item.is_symlink() or not item.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Expected a local file: {name}")
    return item


def check_versions(lock):
    problems = []
    for pin in lock.splitlines():
        if not pin.strip():
            continue
        name, required = pin.split("==")
        try:
            actual = metadata.version(name)
        except metadata.PackageNotFoundError:
            actual = "missing"
        if actual != required:
            problems.append(f"{name} needs {required} (found {actual})")
    if problems:
        raise ValueError("Check the Python environment: " + ", ".join(problems))


def reference_files(inventory):
    records = inventory["fresh_database_rebuild"]["byte_identical_exports"]
    files = {name.replace("\\", "/") for name, ok in records.items() if ok is True}
    if len(records) != 36 or len(files) != 36 or RETAINED not in files:
        raise ValueError("Expected 35 generated files and one historical verification record")
    files.remove(RETAINED)
    if any(not name.startswith(("reports/audit_v1/", "reports/analysis/")) for name in files):
        raise ValueError("Unexpected output location")
    return files


def cache_files(cache, manifest):
    entries = manifest["files"]
    names = {Path(entry["path"]).name for entry in entries}
    if manifest["commit"] != COMMIT or len(entries) != 114 or len(names) != 114:
        raise ValueError("Expected 114 distinct inputs from the pinned commit")
    found = {path.name for path in cache.glob("*.parquet")}
    if found != names:
        raise ValueError(f"Local Parquet cache: {len(names - found)} missing, "
                         f"{len(found - names)} unexpected. Check --cache. No download attempted.")
    for entry in entries:
        name = Path(entry["path"]).name
        if not name.endswith(".parquet") or not entry.get("sha256"):
            raise ValueError("Missing SHA-256 in the source inventory")
        verify(entry, regular(cache, name).read_bytes(), name)
    return names


def preflight(root, cache):
    if not __debug__:
        raise ValueError("Run without -O to keep the audit checks enabled")
    package = json.loads((root / "package_manifest.json").read_bytes())
    for name, digest in package.items():
        if sha(regular(root, name)) != digest:
            raise ValueError(f"Changed package file: {name}")
    required = {*BUILD, "scripts/download.py", "scripts/verify_reproduction.py",
                "reports/verification.json", "provenance/source_manifest.json",
                "requirements-lock.txt", "app.py", "scripts/plot_coverage.py",
                *("tests/" + name for name in REQUIRED_TESTS)}
    if not required.issubset(package):
        raise ValueError("Incomplete package manifest")
    references = reference_files(json.loads((root / "reports/verification.json").read_bytes()))
    if not (references | {RETAINED}).issubset(package):
        raise ValueError("Missing reference digests")
    if os.linesep != "\r\n":
        raise ValueError("The archived reports use Windows CRLF. See README for aggregate checks.")
    check_versions((root / "requirements-lock.txt").read_text(encoding="utf-8"))
    inputs = cache_files(cache, json.loads((root / "provenance/source_manifest.json").read_bytes()))
    return package, references, inputs


def prepare(root, dest, cache, package, inputs):
    # Copy only listed source files. No exports, prior database, environment or extra cache files.
    for name in package:
        if name.startswith("reports/"):
            continue
        output = dest / name
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(regular(root, name), output)
        if sha(output) != package[name]:
            raise ValueError(f"Source changed while copying: {name}")
    raw = dest / "data/raw"
    raw.mkdir(parents=True)
    for name in inputs:
        shutil.copyfile(regular(cache, name), raw / name)


def compare(dest, expected):
    files = {p.relative_to(dest).as_posix() for p in (dest / "reports").rglob("*") if p.is_file()}
    if files != set(expected):
        raise ValueError(f"Rebuild produced {len(set(expected) - files)} missing and "
                         f"{len(files - set(expected))} unexpected files")
    for name, digest in expected.items():
        if sha(regular(dest, name)) != digest:
            raise ValueError(f"Rebuilt file differs from the original: {name}")


def audit_failure(child):
    """Report only bounded metadata. Paths, SQL text and row values stay private."""
    details = [f"exit={child.returncode}"]
    kinds = re.findall(r"(?m)^([\w.]+(?:Error|Exception))(?::|$)", child.stderr)
    known = {"FileExistsError", "PermissionError", "FileNotFoundError", "OSError",
             "MemoryError", "AssertionError", "RuntimeError", "ModuleNotFoundError",
             "_duckdb.IOException", "_duckdb.OutOfMemoryException",
             "_duckdb.ParserException", "_duckdb.BinderException", "_duckdb.InvalidInputException"}
    if kinds:
        details.append("type=" + (kinds[-1] if kinds[-1] in known else "other"))
    code = re.findall(r"\[(WinError|Errno) (\d{1,10})\]", child.stderr)
    if code:
        details.append("=".join(code[-1]))
    lines = re.findall(r'(?m)^\s*File "[^"\n]*[\\/]audit\.py", line (\d{1,6})\b', child.stderr)
    if lines:
        details.append("audit_line=" + lines[-1])
    built = re.findall(r"(?m)^Built (01_stage|02_paths|03_quality)\.sql$", child.stdout)
    details.append("last_built=" + (built[-1] if built else "none_reported"))
    return ", ".join(details)


def run(dest, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONOPTIMIZE="0",
               PYTHONDONTWRITEBYTECODE="1", STREAMLIT_BROWSER_GATHER_USAGE_STATS="false")
    child = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=dest,
                           capture_output=True, text=True, encoding="utf-8", env=env)
    if child.returncode:
        if args[0] == "scripts/audit.py":
            raise ValueError(f"Failed step: scripts/audit.py ({audit_failure(child)})")
        errors = re.findall(r"(?m)^([\w.]+(?:Error|Exception)):", child.stderr)
        reason = errors[-1] if errors else "exit " + str(child.returncode)
        raise ValueError(f"Failed step: {' '.join(args)} ({reason}). Check this step in a disposable copy.")
    return child.stdout + child.stderr


def passed_tests(log):
    count = re.search(r"^Ran (\d+) tests? in ", log, re.MULTILINE)
    if not count or int(count[1]) < 1 or not log.rstrip().endswith("\nOK"):
        raise ValueError("Expected a complete, successful test run without skips")
    return int(count[1])


def reproduce(root, cache, check_only=False):
    package, references, inputs = preflight(root, cache)
    info = dict(preflight_passed=True, verified_inputs=len(inputs), reference_outputs=len(references))
    if check_only:
        return info
    expected = {name: package[name] for name in references}
    with tempfile.TemporaryDirectory(prefix="ga4-check-") as tmp:
        dest = Path(tmp)
        if dest.resolve().is_relative_to(root.resolve()):
            raise ValueError("Choose a system temporary directory outside the project")
        prepare(root, dest, cache, package, inputs)
        run(dest, "scripts/download.py", "--verify-only")
        for script in BUILD:
            run(dest, script)
        compare(dest, expected)
        run(dest, "scripts/plot_coverage.py", "--check")
        tests = passed_tests(run(dest, "-m", "unittest", "discover", "-s", "tests", "-v"))
        compare(dest, expected)
    return dict(**info, tests_passed=tests, regenerated_identical=len(expected),
                chart_matches=True, historical_record_excluded=RETAINED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/raw",
                        help="Folder with all 114 local Parquet files")
    parser.add_argument("--preflight-only", action="store_true",
                        help="Check package, environment and local inputs without building")
    args = parser.parse_args()
    try:
        print(json.dumps(reproduce(ROOT, args.cache, args.preflight_only)))
    except ValueError as exc:
        parser.error(str(exc))
    except (OSError, KeyError, TypeError) as exc:
        parser.error(f"Cannot verify files ({type(exc).__name__}). Check local inputs and free space.")


if __name__ == "__main__":
    main()
