"""End-to-end checks against the same fixed local database as test_app.py."""
from datetime import date
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dashboard import data


class BilingualDashboard(unittest.TestCase):
    def app(self, lang="en"):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
        if lang:
            app.query_params["lang"] = lang
        app.run()
        self.assertFalse(app.exception)
        return app

    @staticmethod
    def values(app):
        return [metric.value for metric in app.metric]

    def test_chinese_default_and_english_entry(self):
        self.assertEqual(self.app(None).title[0].value, "事件覆盖与质量")
        app = self.app()
        self.assertEqual(app.title[0].value, "Event quality")
        self.assertEqual(self.values(app), ["4,295,584", "92", "18", "5,692"])
        self.assertIn("1,071 purchase events", app.warning[0].value)
        self.assertEqual(app.dataframe[0].value["Add to cart"].sum(), 0)
        self.assertEqual(len(app.dataframe[0].value), 18)
        app.date_input(key="period").set_value((date(2020, 11, 21), date(2020, 11, 24))).run()
        self.assertIn("416 purchase events", app.warning[0].value)
        self.assertEqual(self.values(app)[2:], ["4", "416"])

    def test_english_surfaces_and_localized_tables(self):
        app = self.app()
        for page in ("Event quality", "Purchase paths", "Device comparison"):
            app.radio(key="page").set_value(page).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.title[0].value, page)
            for kind in ("caption", "info", "warning", "title", "subheader", "markdown"):
                for text in app.get(kind):
                    self.assertNotRegex(text.value, r"[\u4e00-\u9fff]")
            for frame in app.dataframe:
                self.assertNotRegex(" ".join(frame.value.columns), r"_|[\u4e00-\u9fff]")
                self.assertNotRegex(frame.value.to_string(), r"[\u4e00-\u9fff]")
                self.assertFalse({"user_pseudo_id", "ga_session_id"} & set(frame.value.columns))
            charts = app.get("arrow_vega_lite_chart")
            self.assertTrue(charts)
            for chart in charts:
                spec = json.loads(chart.proto.spec)
                for layer in spec.get("layer", [spec]):
                    for tooltip in layer["encoding"]["tooltip"]:
                        self.assertNotRegex(tooltip["title"], r"_|[\u4e00-\u9fff]")

    def test_toggle_preserves_filters_and_timestamp_rule(self):
        app = self.app()
        period = (date(2020, 11, 1), date(2020, 11, 30))
        app.radio(key="page").set_value("Purchase paths").run()
        app.date_input(key="period").set_value(period)
        app.multiselect(key="devices").set_value(["mobile", "desktop"])
        app.selectbox(key="scope").set_value("Touching flagged dates")
        app.radio(key="rule").set_value("Allow timestamp ties").run()
        expected = self.values(app)
        self.assertEqual(expected[1:], ["0.00%", "100.00%"])
        for language, code, page, cohort, rule in [
            ("中文", "zh", "观察到的购买路径", "涉及异常日期", "允许同刻"),
            ("English", "en", "Purchase paths", "Touching flagged dates", "Allow timestamp ties"),
        ]:
            app.radio(key="language").set_value(language).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.query_params["lang"], [code])
            self.assertEqual(app.radio(key="page").value, page)
            self.assertEqual(app.selectbox(key="scope").value, cohort)
            self.assertEqual(app.radio(key="rule").value, rule)
            self.assertEqual(app.date_input(key="period").value, period)
            self.assertEqual(app.multiselect(key="devices").value, ["mobile", "desktop"])
            self.assertEqual(self.values(app), expected)

    def test_ties_do_not_overwrite_strict_metrics_or_classes(self):
        app = self.app()
        app.radio(key="page").set_value("Purchase paths").run()
        expected = ["1.35%", "3.61%", "42.70%"]
        self.assertEqual(self.values(app), expected)
        self.assertIn("**2,778** strict", " ".join(x.value for x in app.markdown))
        app.radio(key="rule").set_value("Allow timestamp ties").run()
        self.assertFalse(app.exception)
        self.assertIn("**2,834** compatible paths, including **56**", " ".join(x.value for x in app.markdown))
        self.assertEqual(self.values(app), expected)
        self.assertEqual(list(app.dataframe[1].value["Sessions"]), [2778, 56, 14, 2000])
        groups = app.dataframe[0].value
        self.assertEqual(groups.columns[1], "Incomplete share")
        self.assertEqual(list(groups["Incomplete share"]), ["42.70%", "100.00%", "31.12%"])
        self.assertEqual(list(groups["Purchase sessions"]), [4848, 815, 4033])
        followup = app.dataframe[-1].value
        app.selectbox(key="scope").set_value("Outside flagged dates").run()
        self.assertEqual(self.values(app)[2], "31.12%")
        self.assertTrue(app.dataframe[-1].value.equals(followup))
        app.radio(key="page").set_value("Device comparison").run()
        self.assertEqual(self.values(app)[2], "31.12%")
        self.assertEqual(set(app.dataframe[-1].value["Touches flagged dates"]), {"No"})

    def test_language_does_not_translate_or_change_csv(self):
        with patch.object(st, "download_button", wraps=st.download_button) as download:
            app = self.app()
            for page, name, frame in [
                ("Event quality", "daily_filtered.csv", data.daily()),
                ("Purchase paths", "session_comparisons_filtered.csv", data.summary()),
            ]:
                app.radio(key="page").set_value(page).run()
                expected = frame.to_csv(index=False).encode("utf-8-sig")
                for lang in ("中文", "English"):
                    app.radio(key="language").set_value(lang).run()
                    self.assertFalse(app.exception)
                    self.assertEqual(download.call_args.kwargs["file_name"], name)
                    self.assertEqual(download.call_args.args[1], expected)

    def test_empty_filters_and_zero_denominator(self):
        app = self.app()
        app.multiselect(key="devices").set_value([]).run()
        app.radio(key="language").set_value("中文").run()
        self.assertEqual(self.values(app), [])
        self.assertEqual(app.multiselect(key="devices").value, [])
        app.radio(key="language").set_value("English").run()
        self.assertIn("at least one device", app.warning[0].value)
        app.multiselect(key="devices").set_value(["tablet"])
        app.radio(key="page").set_value("Purchase paths")
        app.date_input(key="period").set_value((date(2020, 11, 1), date(2020, 11, 1))).run()
        self.assertFalse(app.exception)
        self.assertEqual(self.values(app), ["0.00%", "0.00%", "—"])
        app.date_input(key="period").set_value((date(2020, 12, 1), date(2020, 12, 31)))
        app.selectbox(key="scope").set_value("Touching flagged dates").run()
        self.assertIn("No sessions match", app.warning[0].value)
        self.assertEqual(self.values(app), [])
        self.assertIn("Checkout pseudo-users", app.dataframe[-1].value.columns)

    def test_weekly_chart_marks_partial_weeks_and_preserves_empty_bins(self):
        app = self.app()
        app.radio(key="page").set_value("Device comparison").run()
        app.selectbox(key="scope").set_value("Touching flagged dates").run()
        self.assertFalse(app.exception)
        chart = app.get("arrow_vega_lite_chart")[-1]
        weeks = json.loads(chart.proto.spec)["encoding"]["x"]["scale"]["domain"]
        self.assertEqual((len(weeks), weeks[0], weeks[-1]), (14, "10/26*", "01/25"))
        details = app.dataframe[-1].value
        self.assertEqual(details["Purchase sessions"].sum(), 815)
        self.assertEqual(set(details["Touches flagged dates"]), {"Yes"})
        self.assertLess(details["Week of"].nunique(), len(weeks))

    def test_missing_database_english_help(self):
        with patch.object(data, "DB", ROOT / "missing-fixture.duckdb"):
            app = self.app()
        self.assertIn("Local database unavailable", app.error[0].value)
        self.assertIn("scripts/setup_local.py", app.error[0].value)
        self.assertIn("Setup.cmd", app.error[0].value)


if __name__ == "__main__":
    unittest.main()
