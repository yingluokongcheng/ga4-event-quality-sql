# Calendar runs with no recorded add-to-cart events

Which dates had event records but zero `add_to_cart` events, and do those dates agree with the [frozen audit flags](PROTOCOL.md)?

Run from the repository root with Python and DuckDB 1.4.3 installed.

```sh
python scripts/zero_cart_runs.py
python -m unittest discover -s tests -p test_zero_cart_runs.py -v
```

The [runner](../scripts/zero_cart_runs.py) reads [daily_coverage.csv](../reports/analysis/daily_coverage.csv) in memory and prints CSV to standard output. It requires no raw data, local database or dashboard. The query lives outside the original analysis pipeline so the published query hashes stay reproducible.

## Reading the output

| Inclusive dates in 2020 | Days | Flagged days | Event rows | View events | Checkout events | Purchase events |
|---|---:|---:|---:|---:|---:|---:|
| Nov 2–15 | 14 | 14 | 639,978 | 65,432 | 3,745 | 655 |
| Nov 21–24 | 4 | 4 | 194,241 | 19,645 | 983 | 416 |

Both runs match the [original audit](../reports/audit_v1/cart_zero_days.csv). These 1,071 purchase events occurred on the dates shown. The separate count of 815 purchase sessions uses a composite session key and includes sessions touching a flagged date at any stage. Several events can belong to one session, and a session can cross midnight. Neither measure identifies unique orders or explains why carts are absent.

## How the diagnostic works

- The runner rejects duplicate or null dates. The [SQL](../diagnostics/zero_cart_runs.sql) requires `has_records = true`, positive `event_rows` and exactly zero `cart_events` for a `zero_cart` finding.
- `LAG` measures the calendar gap between dates of the same kind. A running `SUM` starts a new run whenever the gap differs from one day. Missing dates, unknown cart coverage and positive cart counts all interrupt a zero-cart run. An absent CSV row has no flag to inspect.
- A change in `flagged` alone leaves a zero-cart run intact. Flagged, unflagged and unknown flag counts sum to the run length. A flagged date with positive carts produces `flagged_with_cart`. Insufficient evidence on a flagged date produces `flagged_unknown`. These findings leave the original flags untouched.
- If any date lacks a value for an event metric, the corresponding total is blank. The [tests](../tests/test_zero_cart_runs.py) reconcile each run's dates and totals with the archived audit and exercise mismatches on synthetic data.
