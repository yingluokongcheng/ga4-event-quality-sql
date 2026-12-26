from pathlib import Path
import sys,unittest
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from streamlit.testing.v1 import AppTest
from dashboard import data

class DashboardChecks(unittest.TestCase):
    def app(self):return AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    def test_database_help_names_real_setup_files(self):
        with patch.object(data, "DB", ROOT / "missing-fixture.duckdb"):
            a = self.app()
        self.assertFalse(a.exception)
        for name in ("Setup.cmd", "scripts/setup_local.py"):
            self.assertTrue((ROOT / name).is_file())
            self.assertIn(name, a.error[0].value)

    def test_warning_tracks_selected_dates_and_devices(self):
        a = self.app()
        self.assertFalse(a.exception)
        self.assertIn("购买 1,071 次", a.warning[0].value)
        a.date_input(key="period").set_value((date(2020, 11, 21), date(2020, 11, 24))).run()
        self.assertIn("购买 416 次", a.warning[0].value)
        a.multiselect(key="devices").set_value(["desktop"]).run()
        self.assertFalse(a.exception)
        self.assertIn("购买 " + a.metric[3].value + " 次", a.warning[0].value)
        a.date_input(key="period").set_value((date(2020, 12, 1), date(2020, 12, 31))).run()
        self.assertFalse(a.exception)
        self.assertFalse(a.warning)
        self.assertTrue(any("没有固定异常日期" in x.value for x in a.caption))

    def test_no_records_are_not_zero_purchases(self):
        a = self.app()
        # Select a single flagged day and simulate missing device coverage.
        missing = data.daily("2020-11-02", "2020-11-02", [])
        a.date_input(key="period").set_value((date(2020, 11, 2), date(2020, 11, 2)))
        a.multiselect(key="devices").set_value(["tablet"])
        with patch.object(data, "daily", return_value=missing):
            a.run()
        self.assertFalse(a.exception)
        self.assertEqual([x.value for x in a.metric], ["—", "0", "1", "—"])
        self.assertTrue(any("无法判断" in x.value for x in a.info))
        self.assertFalse(a.warning)
    def test_quality_and_navigation_have_no_exceptions(self):
        a=self.app();self.assertEqual(len(a.exception),0)
        self.assertEqual(a.metric[0].value,'4,295,584')
        for page in ['观察到的购买路径','设备辅助比较']:
            a.radio(key='page').set_value(page).run();self.assertEqual(len(a.exception),0)
            self.assertEqual(a.metric[0].value,'1.35%')
    def test_flagged_group_keeps_purchases_and_zero_path(self):
        a=self.app();a.radio(key='page').set_value('观察到的购买路径').run()
        a.selectbox(key='scope').set_value('涉及异常日期').run()
        self.assertEqual(len(a.exception),0);self.assertEqual(a.metric[1].value,'0.00%');self.assertEqual(a.metric[2].value,'100.00%')
    def test_empty_filter_and_empty_group_do_not_fall_back(self):
        a=self.app();a.multiselect(key='devices').set_value([]).run()
        self.assertEqual(len(a.exception),0);self.assertEqual(len(a.metric),0);self.assertGreater(len(a.warning),0)
        a.multiselect(key='devices').set_value(['desktop']).run()
        a.radio(key='page').set_value('观察到的购买路径').run()
        a.date_input(key='period').set_value((date(2020,12,1),date(2020,12,31))).run()
        a.selectbox(key='scope').set_value('涉及异常日期').run()
        self.assertEqual(len(a.exception),0);self.assertEqual(len(a.metric),0);self.assertGreater(len(a.warning),0)

if __name__=='__main__':unittest.main()
