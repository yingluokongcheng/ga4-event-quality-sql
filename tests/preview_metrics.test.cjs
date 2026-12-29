// Optional Node checks for the exact calculations used by the browser. No npm dependencies.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { peak, pathCounts, sessionRow, fraction, sum, windows, weekSeries } = require("../preview/metrics.js");
const bundle = fs.readFileSync(path.join(__dirname, "../preview/data/aggregates.js"), "utf8");
const data = JSON.parse(bundle.slice("window.GA4_DATA = ".length, -2));

test("both frozen periods have zero peak carts, not the minimum positive display scale", () => {
  const spans = windows(data.daily);
  assert.deepEqual(spans.map(rows => rows.length), [92, 14, 4]);
  assert.deepEqual(spans.map(rows => sum(rows, "purchase_events")), [5692, 655, 416]);
  assert.deepEqual(spans.map(rows => peak(rows, "cart_events")), [2135, 0, 0]);
  assert.deepEqual(spans.slice(1).map(rows => rows[0].observed_date), ["2020-11-02", "2020-11-21"]);
  assert.equal(peak([{ has_records: false, cart_events: 0 }], "cart_events"), null);
});

test("empty denominators remain unavailable, including cart-to-checkout on flagged dates", () => {
  assert.equal(fraction(0, 44), 0);
  assert.equal(fraction(0, 0), null);
  assert.equal(fraction(null, 4), null);
  const flagged = sessionRow(data.sessions, "touch", "ALL_DEVICES");
  assert.deepEqual(pathCounts(flagged, false).continuation, [null, 0, null, null]);
  assert.equal(pathCounts(flagged, true).incomplete, 1);
  assert.throws(() => sessionRow(data.sessions, "touch", "unknown"), /Missing session/);
});

test("changing the timestamp rule changes eligible paths, keeping the four classes intact", () => {
  for (const row of data.sessions) {
    const strict = pathCounts(row, false);
    const possible = pathCounts(row, true);
    assert.equal(strict.outside, row.purchase_outside_strict);
    assert.equal(possible.complete - strict.complete, row.tie_only);
    assert.equal(possible.outside, row.missing_prerequisite + row.all_present_not_ordered);
    assert.equal(strict.perView, row.strict_purchase / row.view_sessions);
    assert.equal(strict.incomplete, row.purchase_outside_strict / row.purchase_sessions);
    for (const rule of [strict, possible]) {
      assert.ok(rule.stages.every((v, i) => !i || v <= rule.stages[i - 1]));
      assert.equal(rule.stages[3], rule.complete);
    }
  }
  const all = sessionRow(data.sessions, "all", "ALL_DEVICES");
  assert.deepEqual(pathCounts(all, false).stages, [77020, 14380, 5187, 2778]);
  assert.deepEqual(pathCounts(all, true).stages, [77020, 15167, 5416, 2834]);
});

test("weekly totals reconcile for each device, with all 14 calendar bins retained", () => {
  for (const row of data.sessions.filter(r => r.device_group !== "ALL_DEVICES")) {
    const weeks = weekSeries(data.weekly, row.scope, row.device_group);
    assert.equal(weeks.length, 14);
    assert.equal(weeks[0].days, 1);
    assert.equal(weeks[0].partial, true);
    assert.equal(weeks[13].date, "2021-01-25");
    assert.equal(sum(weeks, "sessions"), row.sessions);
    assert.equal(sum(weeks, "purchases"), row.purchase_sessions);
    assert.equal(sum(weeks, "outside"), row.purchase_outside_strict);
    for (const week of weeks) {
      assert.equal(week.recorded, week.sessions ? week.purchases / week.sessions : null);
      assert.equal(week.missing, week.purchases ? week.outside / week.purchases : null);
    }
  }
  const touch = weekSeries(data.weekly, "touch", "desktop");
  assert.deepEqual([touch[0].recorded, touch[0].missing], [0, null]);
  assert.deepEqual([touch.at(-1).sessions, touch.at(-1).recorded], [null, null]);
});

test("a combined weekly rate uses counts and does not average subgroup rates", () => {
  const first = weekSeries(data.weekly, "all", "desktop")[0];
  assert.equal(first.recorded, 9 / (1524 + 4));
  assert.equal(first.missing, 1);
});
