# Explore the purchase journey

[Project overview](../README.md) · [中文使用说明](../README.zh-CN.md#交互案例) · [One-page business case](BUSINESS_CASE.md) · [Metric definitions](METRICS.md)

**Decision under review** — Should a team change checkout based on the missing steps? Start by checking whether observed events give a reliable picture of the journey. All 92 dates remain in the data.

## Pick a view

| | Interactive case | Full dashboard |
|---|---|---|
| Open | Open `preview/index.html` in a local copy | [Start Streamlit](../README.md#run-locally) with a built DuckDB database |
| Language | English by default, 中文 in the header | 中文 by default, English via the language control or `?lang=en` |
| Event coverage | All devices, full window or either flagged period | Custom date range and device selection |
| Paths | Full-period counts for three session groups and four device choices | Custom dates, multi-device filters, session examples and CSV exports |
| Weekly view | Counts and ratios for the selected device and group | Weekly purchase-session counts by device and the original detail table |
| 24-hour check | Fixed, all devices and all checkout anchors | Follows device and anchor-date filters independently of the session group |

## Two-minute walkthrough

1. Open **Overview** and select **Nov 21–24**. All four days have other records but zero recorded additions to cart. Move the slider with the arrow keys or point at a bar. The event panel counts 416 purchases for those dates. Select **All 92 days** to restore the full chart. The session comparison below always uses the full period.
2. Select **Purchase paths**. Under **Strict order**, open **Stage counts and denominators**. Of the 77,020 sessions with an item view, 2,778 have a complete strict path. The headline gap uses a different denominator, 2,070 incomplete paths among 4,848 purchase sessions. Switch to **Allow ties** and the stage panel shows 2,834 / 77,020. The 56 additional sequences have ambiguous order. The four evidence classes and strict comparison stay fixed.
3. Choose **Touches flagged days**. The 815 purchase sessions in this group have no complete strict paths. A session can span dates or contain several purchase events. Counting purchases on flagged dates gives 1,071 events across the two windows. The difference between these counts cannot measure lost customers.
4. Under **Devices**, choose a group, then a device and a weekly measure. **Weekly counts and denominators** shows the counts behind each ratio. A dash indicates an absent group or unavailable denominator. A zero with observations remains zero. The first calendar week contains only November 1.

The team could reconcile cart-event collection and export transformations with release records for both windows. The data alone cannot identify a failure, customer intent, device causality or the impact of a redesign.

## Run without a database

Keep the complete [preview directory](../preview/) together. It includes all scripts, styling and aggregate data. Open the HTML file locally with JavaScript enabled. To serve the case over loopback instead, run the following command from the repository root.

```sh
python -m http.server 8778 --bind 127.0.0.1 --directory preview
```

Open [the local case](http://127.0.0.1:8778/) while the server runs. Only links to further reading need internet access. The GitHub source view displays code. It does not run the app.

## Verify the data

The [builder](../scripts/build_preview.py) checks four frozen CSV files and copies only the required columns. It accepts no network inputs. The page contains no raw event records, individual session examples, analytics trackers or external runtime dependencies.

| Source | Rows | Scope |
|---|---:|---|
| [Daily coverage](../reports/analysis/daily_coverage.csv) | 92 | Calendar days across devices |
| [Session comparisons](../reports/analysis/session_comparisons.csv) | 12 | Three cohorts × four device choices |
| [Weekly device counts](../reports/analysis/weekly_device.csv) | 50 | Observed week, device and flag groups |
| [Follow-up](../reports/analysis/followup.csv) | 3 | Pseudo-users grouped by observation window and anchor flags |

Check the saved preview with the Python standard library. Run from the repository root.

```sh
python -B scripts/build_preview.py --check
python -B -m unittest discover -s tests -p test_preview_data.py -v
```

To regenerate just the browser data from the original CSV files, run `python -B scripts/build_preview.py`. No SQL, report or historical screenshot is rewritten. An input hash mismatch calls for checking the original files before a rebuild.

For optional [JavaScript metric tests](../tests/preview_metrics.test.cjs), use a recent Node.js version with the built-in test runner. No npm packages are required.

```sh
node --test tests/preview_metrics.test.cjs
```

The [full verification](../README.md#rebuild-and-validate) also covers the Streamlit dashboard and regenerates the 35 original exports in isolation. See [source limitations](../provenance/SOURCE_NOTES.md) for what these checks can establish.
