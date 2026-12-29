/* Pure calculations on published counts. Dates are ISO calendar dates, never local instants. */
"use strict";
const auditMetrics = (() => {
  const sum = (rows, key) => rows.reduce((total, row) => total + row[key], 0);
  const fraction = (part, whole) => whole > 0 && part != null ? part / whole : null;

  function peak(rows, field) {
    const values = rows.filter(r => r.has_records && r[field] != null).map(r => r[field]);
    return values.length ? Math.max(...values) : null;
  }

  function sessionRow(rows, scope, device) {
    const result = rows.find(row => row.scope === scope && row.device_group === device);
    if (!result) throw new Error("Missing session group");
    return result;
  }

  function pathCounts(row, allowTies) {
    const prefix = allowTies ? "upper_" : "strict_";
    const stages = [row.strict_view, row[prefix + "cart"], row[prefix + "checkout"], row[prefix + "purchase"]];
    const complete = stages[3];
    return {
      stages, complete,
      perView: fraction(complete, row.view_sessions),
      outside: row.purchase_sessions - complete,
      incomplete: fraction(row.purchase_sessions - complete, row.purchase_sessions),
      continuation: stages.map((count, i) => i === 0 ? null : fraction(count, stages[i - 1]))
    };
  }

  // Follow the frozen audit flags, without reclassifying dates from the selected slice.
  function windows(daily) {
    const spans = [];
    daily.forEach((row, i) => {
      if (!row.flagged) return;
      if (!daily[i - 1]?.flagged) spans.push([]);
      spans[spans.length - 1].push(row);
    });
    return [daily, ...spans];
  }

  function weekSeries(rows, scope, device) {
    const starts = [...new Set(rows.map(row => row.week_start))].sort();
    return starts.map(date => {
      const matching = rows.filter(row => row.week_start === date && row.device === device &&
        (scope === "all" || row.touches_flagged_date === (scope === "touch")));
      const first = rows.find(row => row.week_start === date);
      // The weekly export omits empty groups. Keep calendar gaps and use ratios of totals.
      const count = key => matching.length ? sum(matching, key) : null;
      const sessions = count("sessions");
      const purchases = count("purchase_sessions");
      const outside = count("purchase_outside_strict");
      return {
        date, sessions, purchases, outside, partial: first.partial_week, days: first.selected_calendar_days,
        recorded: fraction(purchases, sessions), missing: fraction(outside, purchases)
      };
    });
  }

  return { sum, fraction, peak, sessionRow, pathCounts, windows, weekSeries };
})();
if (typeof module === "object" && module.exports) module.exports = auditMetrics;
