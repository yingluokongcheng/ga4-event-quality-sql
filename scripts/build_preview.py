"""Build the offline case study from four frozen, public aggregate exports only."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports/analysis"
OUTPUT = ROOT / "preview/data/aggregates.js"

# Pin the audited input bytes, including the BOM and original CSV line endings.
# Explicit projections keep IDs, free text and pre-rounded ratios out of the site.
TABLES = {
    "daily": (
        "daily_coverage.csv",
        "bfeff3f4540cd5976a0b616a83948eb5ff9d73d84a5060f81a48c3c1a5692243",
        "observed_date event_rows view_events cart_events checkout_events purchase_events "
        "has_records flagged",
    ),
    "sessions": (
        "session_comparisons.csv",
        "38fcf6382057178827ac391aaf7250aa1c74a0fdf3e11e635aa70818ccc29adc",
        "scope device_group sessions purchase_sessions view_sessions strict_view strict_cart "
        "strict_checkout strict_purchase upper_cart upper_checkout upper_purchase tie_only "
        "all_present_not_ordered missing_prerequisite purchase_outside_strict",
    ),
    "weekly": (
        "weekly_device.csv",
        "f693c1f2ff11217bf43e6681156f22bad0773b8ff6904c471e23b655188a2e1b",
        "week_start device touches_flagged_date sessions purchase_sessions strict_purchase "
        "upper_purchase purchase_outside_strict selected_calendar_days partial_week",
    ),
    "followup": (
        "followup.csv",
        "37f541d520eae865eef2cefd4014dbb62291a4d2add32b0538b3e86ec6666157",
        "full_24h near_start ambiguous_anchor checkout_users recorded_purchase_users "
        "other_session_purchase_users",
    ),
}
TEXT = {"observed_date", "week_start", "scope", "device_group", "device"}
FLAGS = {"has_records", "flagged", "touches_flagged_date", "partial_week",
         "full_24h", "near_start", "ambiguous_anchor"}


def parse(field, value):
    if value == "":
        return None
    if field in TEXT:
        return value
    if field in FLAGS:
        if value not in ("True", "False"):
            raise ValueError(f"Invalid flag in {field}")
        return value == "True"
    return int(value)


def render(source):
    data = {}
    for key, (filename, digest, columns) in TABLES.items():
        raw = (source / filename).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Changed aggregate: {filename}. Check the original export.")
        rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        fields = columns.split()
        data[key] = [{field: parse(field, row[field]) for field in fields} for row in rows]

    payload = json.dumps(data, separators=(",", ":"), allow_nan=False)
    return f"window.GA4_DATA = {payload};\n".encode("utf-8")


def build(source, output, *, check=False):
    content = render(source)
    if check:
        if not output.is_file() or output.read_bytes() != content:
            raise ValueError("Missing or stale preview. Run python scripts/build_preview.py")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the preview without writing")
    args = parser.parse_args()
    try:
        build(SOURCE, OUTPUT, check=args.check)
    except ValueError as exc:
        sys.exit(str(exc))
    except OSError as exc:
        sys.exit(f"Could not access preview files ({type(exc).__name__})")
    print("Verified preview/data/aggregates.js" if args.check else "Built preview/data/aggregates.js")


if __name__ == "__main__":
    main()
