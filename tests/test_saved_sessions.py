"""Reconcile the published aggregates without raw events, a database or packages."""

import csv
import json
import unittest
from pathlib import Path


REPORTS = Path(__file__).resolve().parents[1] / "reports"
DEVICES = ("desktop", "mobile", "tablet")
CLASSES = ("strict_purchase", "tie_only", "all_present_not_ordered", "missing_prerequisite")
COUNTS = (
    "sessions", "purchase_sessions", "view_sessions", "cart_sessions", "checkout_sessions",
    "strict_view", "strict_cart", "strict_checkout", "upper_cart", "upper_checkout",
    "upper_purchase", "purchase_outside_strict", "touches_flagged", *CLASSES,
)
# Sessions, purchase sessions, then the four mutually exclusive purchase classes.
COHORTS = {
    "all": (360129, 4848, 2778, 56, 14, 2000),
    "touch": (61771, 815, 0, 0, 0, 815),
    "not_touch": (298358, 4033, 2778, 56, 14, 1185),
}


def read_csv(name):
    with (REPORTS / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class SavedSessions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = REPORTS / "analysis/analysis_results.json"
        cls.tables = json.loads(path.read_text(encoding="utf-8"))["tables"]
        cls.csv_rows = read_csv("analysis/session_comparisons.csv")
        cls.rows = {(r["scope"], r["device_group"]): r for r in cls.tables["session_comparisons"]}

    def test_event_totals_by_date(self):
        # Daily purchase events and whole sessions touching those dates use different units.
        days = self.tables["daily_coverage"]
        flagged = [d for d in days if d["flagged"]]
        self.assertEqual((len(days), len(flagged)), (92, 18))
        self.assertEqual(sum(d["event_rows"] for d in days), 4295584)
        self.assertEqual(sum(d["purchase_events"] for d in days), 5692)
        self.assertEqual(sum(d["purchase_events"] for d in flagged), 1071)

    def test_csv_and_json_agree_by_scope_and_device(self):
        keys = [(s, d) for s in COHORTS for d in ("ALL_DEVICES", *DEVICES)]
        for rows in (self.csv_rows, self.tables["session_comparisons"]):
            self.assertCountEqual([(r["scope"], r["device_group"]) for r in rows], keys)
        for record in self.csv_rows:
            key = record["scope"], record["device_group"]
            for field in COUNTS:
                with self.subTest(group=key, field=field):
                    self.assertEqual(int(record[field]), self.rows[key][field])

    def test_audit_coverage_and_ordering_bounds(self):
        coverage, = read_csv("audit_v1/funnel_coverage.csv")
        bounds, = read_csv("audit_v1/ordering_bounds.csv")
        row = self.rows["all", "ALL_DEVICES"]
        self.assertEqual(int(coverage["sessions"]), row["sessions"])
        outside = int(coverage["purchase_outside_strict_path"])
        self.assertEqual(outside, row["purchase_outside_strict"])
        for stage in ("view", "cart", "checkout", "purchase"):
            self.assertEqual(int(coverage[f"any_{stage}"]), row[f"{stage}_sessions"])
            self.assertEqual(int(coverage[f"strict_{stage}"]), row[f"strict_{stage}"])
        self.assertEqual(int(bounds["view_sessions"]), row["view_sessions"])
        self.assertEqual(int(bounds["cart_upper_bound"]), row["upper_cart"])
        self.assertEqual(int(bounds["checkout_upper_bound"]), row["upper_checkout"])
        self.assertEqual(int(bounds["complete_upper_bound"]), row["upper_purchase"])
        all_present = row["upper_purchase"] + row["all_present_not_ordered"]
        self.assertEqual(int(bounds["all_four_present"]), all_present)

    def test_frozen_cohorts_and_purchase_classes(self):
        for scope, expected in COHORTS.items():
            with self.subTest(scope=scope):
                row = self.rows[scope, "ALL_DEVICES"]
                fields = ("sessions", "purchase_sessions", *CLASSES)
                self.assertEqual(tuple(row[k] for k in fields), expected)

    def test_purchase_partition_and_tie_bound(self):
        for key, row in self.rows.items():
            with self.subTest(group=key):
                self.assertEqual(sum(row[k] for k in CLASSES), row["purchase_sessions"])
                self.assertEqual(row["upper_purchase"] - row["strict_purchase"], row["tie_only"])
                outside = row["purchase_sessions"] - row["strict_purchase"]
                self.assertEqual(outside, row["purchase_outside_strict"])

    def test_rate_denominators(self):
        for row in [*self.csv_rows, *self.tables["session_comparisons"]]:
            with self.subTest(scope=row["scope"], device=row["device_group"]):
                purchases = int(row["purchase_sessions"])
                # The two formats round to different decimal precision.
                self.assertAlmostEqual(
                    float(row["purchase_record_rate"]), purchases / int(row["sessions"]), delta=1e-12
                )
                self.assertAlmostEqual(
                    float(row["incomplete_purchase_path_rate"]),
                    int(row["purchase_outside_strict"]) / purchases, delta=1e-12,
                )

    def test_scope_and_device_subtotals(self):
        for field in COUNTS:
            with self.subTest(field=field):
                for scope in COHORTS:
                    total = sum(self.rows[scope, d][field] for d in DEVICES)
                    self.assertEqual(self.rows[scope, "ALL_DEVICES"][field], total)
                for device in ("ALL_DEVICES", *DEVICES):
                    total = sum(self.rows[s, device][field] for s in ("touch", "not_touch"))
                    self.assertEqual(self.rows["all", device][field], total)


if __name__ == "__main__":
    unittest.main()
