"""Exercise the aggregate-only SQL with synthetic CSVs and the saved audit."""

import csv
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.zero_cart_runs import COVERAGE, write_runs


def read_runs(path):
    output = StringIO()
    write_runs(path, output)
    return list(csv.DictReader(StringIO(output.getvalue())))


def day(when, carts=0, *, rows=10, records=True, flag=False, purchases=1):
    return (when, rows, 3, carts, 2, purchases, records, flag)


def fixture(*days):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "daily.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow([
                "observed_date", "event_rows", "view_events", "cart_events",
                "checkout_events", "purchase_events", "has_records", "flagged",
            ])
            writer.writerows(days)
        return read_runs(path)


class ZeroCartRuns(unittest.TestCase):
    def test_brackets_do_not_select_a_neighboring_csv(self):
        with TemporaryDirectory() as directory:
            for name, carts in (("copy [ab]", 0), ("copy a", 3)):
                folder = Path(directory) / name
                folder.mkdir()
                with (folder / "daily.csv").open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["observed_date", "event_rows", "view_events", "cart_events",
                                     "checkout_events", "purchase_events", "has_records", "flagged"])
                    writer.writerow(day("2020-11-01", carts))
            rows = read_runs(Path(directory) / "copy [ab]" / "daily.csv")
            self.assertEqual([r["finding"] for r in rows], ["zero_cart"])

    def test_calendar_order_crosses_year_and_flag_changes(self):
        runs = fixture(
            day("2021-01-01", flag=True),
            day("2020-12-31", flag=None),
            day("2020-12-30"),
        )
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0], {
            "finding": "zero_cart", "start_date": "2020-12-30", "end_date": "2021-01-01",
            "days": "3", "flagged_days": "1", "unflagged_days": "1", "unknown_flag_days": "1",
            "event_rows": "30", "view_events": "9", "checkout_events": "6", "purchase_events": "3",
        })

    def test_gaps_and_unknown_coverage_break_runs(self):
        for middle in (
            [], [day("2020-11-02", 1)], [day("2020-11-02", None)],
            [day("2020-11-02", records=False)], [day("2020-11-02", records=None)],
            [day("2020-11-02", rows=0)], [day("2020-11-02", rows=None)],
        ):
            with self.subTest(middle=middle):
                runs = fixture(day("2020-11-01"), *middle, day("2020-11-03"))
                self.assertEqual([(r["start_date"], r["days"]) for r in runs],
                                 [("2020-11-01", "1"), ("2020-11-03", "1")])

    def test_flags_do_not_force_a_zero(self):
        runs = fixture(day("2020-11-01", 3, flag=True), day("2020-11-02", None, flag=True),
                       day("2020-11-03", flag=False))
        self.assertEqual([r["finding"] for r in runs],
                         ["flagged_with_cart", "flagged_unknown", "zero_cart"])

    def test_unknown_purchase_count_suppresses_subtotal(self):
        runs = fixture(day("2020-11-01"), day("2020-11-02", purchases=None))
        self.assertEqual(runs[0]["purchase_events"], "")
        self.assertEqual(runs[0]["event_rows"], "20")

    def test_no_zero_or_flag_returns_no_findings(self):
        self.assertEqual(fixture(day("2020-11-01", 2)), [])

    def test_rejects_duplicate_or_null_date(self):
        for invalid_date in ("2020-11-01", None):
            with self.subTest(invalid_date=invalid_date):
                with self.assertRaisesRegex(ValueError, "unique non-null"):
                    fixture(day("2020-11-01"), day(invalid_date))

    def test_bundled_runs_reconcile_with_original_audit(self):
        runs = read_runs(COVERAGE)
        self.assertEqual([(r["days"], r["purchase_events"]) for r in runs],
                         [("14", "655"), ("4", "416")])
        with (ROOT / "reports/audit_v1/cart_zero_days.csv").open(encoding="utf-8-sig") as f:
            audit = {date.fromisoformat(row["observed_date"]): row for row in csv.DictReader(f)}
        found = set()
        for run in runs:
            self.assertEqual(run["finding"], "zero_cart")
            self.assertEqual(run["days"], run["flagged_days"])
            start = date.fromisoformat(run["start_date"])
            dates = [start + timedelta(days=i) for i in range(int(run["days"]))]
            self.assertEqual(dates[-1].isoformat(), run["end_date"])
            for metric in ("event_rows", "view_events", "checkout_events", "purchase_events"):
                self.assertEqual(int(run[metric]), sum(int(audit[d][metric]) for d in dates))
            found.update(dates)
        self.assertEqual(found, set(audit))
