"""Conservation checks for the published, aggregate-only case study."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import build_preview as preview


class PreviewData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = preview.OUTPUT.read_bytes()
        cls.data = json.loads(raw.removeprefix(b"window.GA4_DATA = ").removesuffix(b";\n"))

    def test_generated_file_matches_frozen_sources(self):
        preview.build(preview.SOURCE, preview.OUTPUT, check=True)
        self.assertEqual({k: len(v) for k, v in self.data.items()},
                         {"daily": 92, "sessions": 12, "weekly": 50, "followup": 3})
        for key, rows in self.data.items():
            for row in rows:
                self.assertEqual(list(row), preview.TABLES[key][2].split())
                for field, value in row.items():
                    expected = str if field in preview.TEXT else bool if field in preview.FLAGS else int
                    self.assertIs(type(value), expected, field)
        self.assertIsNone(preview.parse("purchase_events", ""))
        self.assertEqual(preview.parse("purchase_events", "0"), 0)

    def test_coverage_is_by_event_date(self):
        daily = self.data["daily"]
        self.assertEqual(len({r["observed_date"] for r in daily}), 92)
        self.assertEqual(sum(r["event_rows"] for r in daily), 4_295_584)
        flagged = [r for r in daily if r["flagged"]]
        self.assertEqual(len(flagged), 18)
        self.assertTrue(all(r["has_records"] and r["cart_events"] == 0 for r in flagged))
        self.assertEqual(sum(r["purchase_events"] for r in flagged), 1_071)

    def test_path_classes_and_comparison_denominators(self):
        groups = {(r["scope"], r["device_group"]): r for r in self.data["sessions"]}
        totals = groups["all", "ALL_DEVICES"]
        self.assertEqual([totals[k] for k in ("sessions", "purchase_sessions", "view_sessions",
                         "strict_purchase", "tie_only", "all_present_not_ordered",
                         "missing_prerequisite")], [360129, 4848, 77020, 2778, 56, 14, 2000])
        self.assertEqual(groups["touch", "ALL_DEVICES"]["purchase_sessions"], 815)
        self.assertEqual(groups["not_touch", "ALL_DEVICES"]["purchase_outside_strict"], 1255)
        for (scope, device), row in groups.items():
            self.assertEqual(row["strict_view"], row["view_sessions"])
            self.assertEqual(row["strict_purchase"] + row["tie_only"], row["upper_purchase"])
            self.assertEqual(row["tie_only"] + row["all_present_not_ordered"]
                             + row["missing_prerequisite"], row["purchase_outside_strict"])
            self.assertEqual(row["strict_purchase"] + row["purchase_outside_strict"],
                             row["purchase_sessions"])
            for field in row.keys() - {"scope", "device_group"}:
                if device == "ALL_DEVICES":
                    self.assertEqual(row[field], sum(groups[scope, d][field]
                                     for d in ("desktop", "mobile", "tablet")))
                if scope == "all":
                    self.assertEqual(row[field], groups["touch", device][field]
                                     + groups["not_touch", device][field])

    def test_weekly_counts_roll_up_to_each_device_and_cohort(self):
        for row in self.data["sessions"]:
            scope, device = row["scope"], row["device_group"]
            weeks = [w for w in self.data["weekly"]
                     if (device == "ALL_DEVICES" or w["device"] == device)
                     and (scope == "all" or w["touches_flagged_date"] == (scope == "touch"))]
            for field in ("sessions", "purchase_sessions", "strict_purchase",
                          "upper_purchase", "purchase_outside_strict"):
                self.assertEqual(sum(w[field] for w in weeks), row[field], (scope, device, field))
        for w in self.data["weekly"]:
            self.assertEqual(w["partial_week"], w["selected_calendar_days"] < 7)

    def test_followup_preserves_partial_and_boundary_groups(self):
        groups = {(r["full_24h"], r["near_start"]): r["checkout_users"]
                  for r in self.data["followup"]}
        self.assertEqual(groups, {(False, False): 48, (True, False): 9576, (True, True): 91})

    def test_changed_source_and_stale_output_never_write_in_check_mode(self):
        output = Mock(spec=Path)
        output.is_file.return_value = True
        output.read_bytes.return_value = b"stale"
        with self.assertRaisesRegex(ValueError, "stale"):
            preview.build(preview.SOURCE, output, check=True)
        with patch.object(Path, "read_bytes", return_value=b"changed"):
            with self.assertRaisesRegex(ValueError, "Changed aggregate"):
                preview.build(preview.SOURCE, output)
        output.write_bytes.assert_not_called()


if __name__ == "__main__":
    unittest.main()
