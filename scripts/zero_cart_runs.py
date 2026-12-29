"""Print calendar runs from the bundled daily event aggregates as CSV."""

import csv
from glob import escape
from pathlib import Path
import sys

import duckdb

ROOT = Path(__file__).resolve().parents[1]
QUERY = ROOT / "diagnostics/zero_cart_runs.sql"
COVERAGE = ROOT / "reports/analysis/daily_coverage.csv"
TYPES = {
    "observed_date": "DATE",
    "event_rows": "BIGINT",
    "view_events": "BIGINT",
    "cart_events": "BIGINT",
    "checkout_events": "BIGINT",
    "purchase_events": "BIGINT",
    "has_records": "BOOLEAN",
    "flagged": "BOOLEAN",
}


def write_runs(source, output):
    with duckdb.connect(":memory:") as con:
        # DuckDB treats brackets in a file path as a glob, even for a single CSV.
        con.read_csv(escape(Path(source).as_posix()), header=True, dtype=TYPES).create_view("daily_coverage")
        rows, dates = con.execute(
            "SELECT count(*), count(DISTINCT observed_date) FROM daily_coverage"
        ).fetchone()
        if rows != dates:
            raise ValueError("Expected a unique non-null observed_date on each row")
        result = con.execute(QUERY.read_text(encoding="utf-8"))
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow([column[0] for column in result.description])
        writer.writerows(result.fetchall())


if __name__ == "__main__":
    write_runs(COVERAGE, sys.stdout)
