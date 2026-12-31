# GA4 Event Quality & Observed Purchase Paths

**A local SQL analytics project investigating what an ecommerce funnel can reveal when event coverage and timestamp ordering are incomplete.**

DuckDB · SQL · Parquet · Python · Streamlit

[Open interactive case](https://yingluokongcheng.github.io/ga4-event-quality-sql/) · [English dashboard](#local-dashboard) · [Business case](docs/BUSINESS_CASE.md) · [中文说明](README.zh-CN.md) · [SQL walkthrough](docs/SQL_WALKTHROUGH.md) · [Metric contracts](docs/METRICS.md) · [Results & history](reports/README.md)

> [Public repository](https://github.com/yingluokongcheng/ga4-event-quality-sql) · [Earlier snapshot](https://github.com/yingluokongcheng/ga4-event-quality-sql/tree/f1670184685df756224764c3f6f942a53ac8d525). The analysis retains all 92 dates, the 18 flagged dates, timestamp ties and unfavorable findings.

## Research question

**How do event coverage gaps and ambiguous event order affect observed purchase paths?**

A missing step in a funnel is not automatically a lost customer. This project separates stage presence, strict event sequences and timestamp-compatible sequences before interpreting funnel differences. Device comparisons are supplementary.

The analysis uses a pinned **third-party flattened GA4-derived extract**, not an export independently verified against Google's original tables. It covers **4,295,584 event rows, 360,129 identifiable sessions and 92 dates** from November 1, 2020 to January 31, 2021.

## Interactive case

**2,070 of 4,848 purchase sessions (42.70%) lacked a strictly ordered path.** Check how cart events were collected and exported before recommending changes to checkout.

[![The case opens with the 42.70% gap and its denominator.](docs/images/case-en.jpg)](https://yingluokongcheng.github.io/ga4-event-quality-sql/)

Open `preview/index.html` from a local copy with the whole [preview folder](preview/) intact. The case starts in English and supports 中文. It works with the four saved aggregate tables, without a database or a cloud account. [Two-minute walkthrough and verification](docs/PREVIEW.md).

- Select **Nov 21–24** to see 416 purchase events alongside zero recorded cart events. Date presets apply only to event coverage.
- Open **Purchase paths** and switch to **Allow ties**. Compare the 56 additional compatible paths with the 2,000 sessions missing a prerequisite.
- Select **Devices** to inspect counts, denominators and weekly coverage for each device. Empty groups stay visible as gaps.

## When are add-to-cart events missing?

![Daily cart and purchase event counts. Purchases continue across both zero-cart periods.](docs/coverage.svg)

**Start with the event logs for November 2–15 and 21–24.** The two periods contain 655 and 416 purchase events respectively. Check collection and export changes against those dates before proposing a checkout redesign. The daily totals alone cannot identify a cause.

Run `python scripts/zero_cart_runs.py` with DuckDB 1.4.3 to reproduce the [two windows and flag checks](docs/ZERO_CART_RUNS.md) from the bundled [daily counts](reports/analysis/daily_coverage.csv). No raw download or database is needed. The 1,071 purchase **events on those dates** and 815 purchase **sessions touching those dates** have different units and time filters. A session can include multiple purchases or span midnight.

## Main findings

| Session cohort | Sessions | Sessions with purchase records | Strict complete paths | Incomplete strict paths / purchase sessions |
|---|---:|---:|---:|---:|
| All | 360,129 | 4,848 | 2,778 | 42.70% |
| Touches fixed flagged dates | 61,771 | 815 | 0 | 100.00% |
| Does not touch flagged dates | 298,358 | 4,033 | 2,778 | 31.12% |

A session touches the flagged period if **any of its events** falls on November 2–15 or November 21–24, 2020. Flags were frozen after the audit and before follow-up comparisons. They are not recalculated after filtering. The unflagged cohort is not assumed to be normal or complete.

- **Incomplete paths are not failed purchases.** The flagged cohort contains 815 sessions with purchase records, yet none has the full view → cart → checkout → purchase path.
- **The 18 dates do not explain every incomplete path.** Outside that cohort, 1,255 of 4,033 purchase sessions still lack a complete strict path.
- **Timestamp ambiguity explains only a small part of the observed gap.** Allowing equal timestamps raises possible complete paths from 2,778 to 2,834. The additional 56 paths do not establish actual event order.
- **Device differences remain descriptive.** Recorded purchase-session rates are 1.39% for mobile and 1.32% for desktop. No causal UX or commercial improvement is established.

All 4,848 purchase sessions partition into **2,778 strict complete**, **56 only tie-compatible**, **14 all stages present but not ordered even allowing ties**, and **2,000 missing prerequisites**. These classify observed records, not customer intent.

[Comparison CSV](reports/analysis/session_comparisons.csv) · [Machine-readable results](reports/analysis/analysis_results.json)

## My analytical decisions

I asked for a data audit and specified that a missing purchase record alone could not establish churn. I agreed to focus on event quality and observed purchase paths, with device comparisons as a secondary question. I asked to keep the 18 flagged days and tied timestamps visible in the dashboard.

The [session counts](reports/analysis/session_comparisons.csv) explain the recommendation to check tracking first. Of 2,070 incomplete paths, 2,000 lacked a prerequisite event. Allowing ties added just 56 possible paths. Codex assisted with the [SQL](sql/02_paths.sql), dashboards, tests and documentation.

## SQL skills demonstrated

| Capability | Implementation and review entry point |
|---|---|
| Detect gaps with window functions | [Calendar runs](diagnostics/zero_cart_runs.sql) uses `LAG` and a cumulative `SUM` to group adjacent dates. Unknown coverage and missing days interrupt runs. |
| Define event/session grain | Preserve source rows; validate identifiers; aggregate using the composite `(user_pseudo_id, ga_session_id)` key without splitting at midnight. [01_stage.sql](sql/01_stage.sql) |
| Find an ordered subsequence | Chained CTEs and inequality joins select each earliest eligible next stage, allowing repeated stages instead of comparing only each stage's first timestamp. [02_paths.sql](sql/02_paths.sql) |
| Diagnose sequence uncertainty | Separate `>` and `>=` matching; conditional aggregation of tied stages; correlated `EXISTS` checks for purchase prerequisites and 24-hour follow-up. [02_paths.sql](sql/02_paths.sql) |
| Build analytical marts | Complete-history flags, `BOOL_OR`, explicit path classes and joins create reusable session and daily tables. [04_reporting.sql](sql/marts/04_reporting.sql) |
| Keep denominators explicit | Fixed cohort/device expansion, `FILTER` counts, `NULLIF` denominators and a calendar spine distinguish missing records from zero events. [summary.sql](sql/marts/summary.sql), [data.py](dashboard/data.py) |
| Validate business semantics | Partition reconciliation and tests of repeated events, ties, cross-date sessions, missing stages, empty filters and censoring. [tests/](tests/) |

SQL performs aggregation, path construction and metric calculations. Python orchestrates ingestion, validation, reporting and the dashboard. Some parameterized reporting SQL lives in `dashboard/data.py`; audit export queries live in `scripts/audit.py`.

This is a DuckDB implementation. It does not claim BigQuery, dbt, Spark, production ETL or measured query-performance improvements.

## Analysis flow

```text
Pinned Parquet files + hash manifest
    → source-preserving events and composite-key sessions
    → strict paths / tie-compatible paths / quality audit
    → fixed session and daily reporting marts
    → parameterized SQL → CSV/JSON + local Streamlit dashboard
```

1. **Audit first:** inspect coverage, identity, session boundaries, repeated keys, transaction fields and timestamp ties.
2. **Freeze scope:** retain all dates, flag the 18 zero-cart dates and suspend unsupported revenue/attribution questions.
3. **Build full-history paths before filtering:** session-date filters cannot truncate an event sequence.
4. **Compare records:** show all three cohorts and the four purchase-path classes together.
5. **Validate and preserve:** retain audit and follow-up results, including limitations.

[Fixed protocol](docs/PROTOCOL.md) · [SQL decisions and examples](docs/SQL_WALKTHROUGH.md)

## Local dashboard

The full Streamlit dashboard queries DuckDB locally. Once it is running, open [English](http://127.0.0.1:8501/?lang=en) or [中文](http://127.0.0.1:8501/), the original default. Switch languages on any page while retaining the current filters. The CSV files keep their original field names and values.

![English event quality dashboard with four daily series and both flagged periods](docs/images/quality-en.jpg)

[English purchase paths and denominators](docs/images/paths-en.jpg) · [Original Chinese event coverage](reports/screenshots/quality.png) · [Original device comparison](reports/screenshots/device-comparison.png)

All three pages support custom date and device filters. Event charts use event dates. Session panels use first-observed session dates after full-history construction. The separate follow-up uses each pseudo-user’s first checkout anchor. Its results do not change with the session group. The **Allow timestamp ties** control changes the sensitivity readout while the three headline metrics retain the strict definition.

<details>
<summary>Original Chinese dashboard screenshot</summary>


![Observed purchase paths: four evidence classes](reports/screenshots/purchase-paths.png)

</details>

On the quality page, select November 21–24 with all devices to see 416 purchase events across four flagged dates. Switch to December to see a period without fixed flags. Days with no records for the selected devices remain unknown. The original flags stay fixed across filters.

## Run locally

Choose the check that fits the files you have. Run commands from the repository root. No Google Cloud account, billing or credentials are needed.

### Saved reports only

These checks use only the Python standard library. They verify the chart against daily counts and reconcile the saved session tables with the audit. They do not rebuild events.

```sh
python -B scripts/build_preview.py --check
python -B scripts/plot_coverage.py --check
python -B -m unittest discover -s tests -p test_saved_sessions.py -v
```

With DuckDB 1.4.3 in the same Python environment, also run `python scripts/zero_cart_runs.py` and `python -m unittest discover -s tests -p test_zero_cart_runs.py -v`. For an existing project environment on Windows, replace `python` with `.\.venv\Scripts\python.exe`. The [session checks](tests/test_saved_sessions.py) distinguish 2,778 strict paths from the 2,834 tie-compatible upper bound. The [daily query](docs/ZERO_CART_RUNS.md) counts events on flagged days.

## Rebuild and validate

### Existing environment and cached data

Use the Windows Python interpreter with the [locked packages](requirements-lock.txt). The example assumes a project `.venv`. A different existing interpreter works if it has the same packages. Keep the original reports and [package manifest](package_manifest.json) together.

```powershell
.\.venv\Scripts\python.exe -B scripts/verify_reproduction.py --preflight-only
.\.venv\Scripts\python.exe -B scripts/verify_reproduction.py
```

Both commands read the 114 files in `data/raw/`. To use a separate cache, append `--cache "../ga4-cache"` to both commands, pointing directly to the Parquet folder. Neither command installs packages or downloads files.

- **Preflight** checks the package hashes, pinned versions and the exact cache inventory. It checks size, Git blob ID and SHA-256 for every input. Missing or changed files stop the run.
- **Full verification** repeats preflight, copies the verified inputs into a private temporary directory, creates a new DuckDB database, rebuilds the audit and follow-up reports, checks the chart and runs the Python suite including Streamlit AppTest and preview reconciliation. The optional JavaScript checks run separately with `node --test tests/preview_metrics.test.cjs`. The generated output set must contain exactly the 35 expected files with identical bytes. Look for `regenerated_identical` equal to 35 and `tests_passed` in the JSON summary.
- **Preservation** keeps the source database and reports untouched. The old audit HTML and `reproduction_check.json` are historical evidence. Neither counts as regenerated. Temporary data and the database are removed on normal exit. Allow at least 2 GB of free local space. The verifier does not launch a live dashboard.

The reference run used Windows, Python 3.12.14 and DuckDB 1.4.3. The strict check expects Windows CRLF text output and normal Python without `-O`. On other systems use the saved-report checks. A mismatch calls for checking the environment and original files before interpreting a result. Do not refresh the reference hashes to make a check pass.

If the audit fails, keep the short diagnostic and the package manifest. The diagnostic includes the exit code, the last SQL stage reported and, when available, the error type and script line. An earlier run retained only the step name, so its cause is unknown. This version treats square brackets in directory names literally when reading Parquet and the daily CSV. The historical [packaging hashes](reports/packaging_verification.json) describe an earlier snapshot. Use the root manifest for this version.

### First setup and interactive dashboard

Only use this step if you want a persistent local database and dashboard. Run it in a separate working copy because setup installs dependencies, can download about 274 MB of inputs, and rebuilds reports in place. It depends on upstream availability. Use Python 3.12 on Windows, with at least 2 GB of free disk space.

```powershell
python scripts/setup_local.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Alternatively, double-click `Setup.cmd` then `Start_dashboard.cmd`. When the Windows `py` launcher is present, `Setup.cmd` requests Python 3.12. The setup script reuses verified cache files and verifies each replacement before replacing a damaged file. For a read-only cache check use `python scripts/download.py --verify-only`.

Open **http://127.0.0.1:8501**. The service binds to loopback with usage collection disabled. Use `--server.port=8502` if the port is occupied. Stop it with Ctrl+C before rebuilding. For a manual in-place build in an existing environment, run `scripts/audit.py`, `scripts/build_analysis.py` and `scripts/report_analysis.py` in that order with the same interpreter. The original audit instructions in `docs/AUDIT_V1_README.md` refer to an older layout.

The original implementation milestone passed **14 tests**. Its [verification inventory](reports/verification.json) recorded **36 byte-identical files** (35 generated exports and one retained audit verification record) with Python socket connection/DNS methods blocked; this was not an operating-system firewall test. The original audit's 47 files remained unchanged. These checks validate local reproducibility and implemented semantics, not original-data completeness.

[Historical verification](reports/verification.json) · [Packaging review](docs/RELEASE_REVIEW.md)

## Limitations

- **Source lineage:** the upstream extraction notebook and stored schema do not fully agree. Hash verification fixes the input version; it does not verify completeness against Google.
- **Behavior:** missing purchase records cannot distinguish nonpurchase from tracking gaps, export transformations, obfuscation, identity changes or observation boundaries. No true churn estimate is made.
- **Units:** pseudo-users are not necessarily people; events are not verified orders; a session path need not be a same-item or same-cart journey.
- **Order:** tie-compatible counts are possible observed-sequence counts, not confidence intervals or bounds on true behavior. Step ratios use different denominators and are not interval bounds.
- **Unsupported outcomes:** missing item/currency/revenue fields and transaction inconsistencies prevent defensible revenue, AOV and category analysis. First acquisition is not current-session attribution.
- **Inference:** no hypothesis test, causal device comparison, production deployment or business uplift is claimed. The flagged dates describe an observed anomaly; they do not identify its cause.

## Repository guide

```text
README.md / README.zh-CN.md    English homepage and Chinese explanation
diagnostics/                  independent SQL over saved daily totals
sql/                          event/session contracts, paths, audit and marts
dashboard/data.py             shared read-only parameterized SQL
app.py / dashboard/i18n.py     bilingual Streamlit interface and labels
preview/                      self-contained interactive case on saved aggregates
scripts/                      pinned download, isolated verification, build and setup
tests/                        semantic, reporting and UI checks
docs/                         protocol, metrics, SQL walkthrough and review notes
reports/audit_v1/              original audit CSV/JSON/Chinese HTML and checks
reports/analysis/              fixed follow-up CSV/JSON/Chinese HTML
reports/screenshots/           dashboard evidence
provenance/                   pinned hashes, source notes and upstream notices
requirements*.txt              dependency pins
Setup.cmd / Start_dashboard.cmd
```

[Detailed structure](docs/STRUCTURE.md) · [Results archive](reports/README.md)

The retained HTML reports describe the original local analysis. Their publication labels reflect that earlier milestone.

## Data attribution

Inputs come from [DavidKingGH/dbt_portfolio_project_1 at commit 41c4ee8](https://github.com/DavidKingGH/dbt_portfolio_project_1/tree/41c4ee829b7c18cdb52810686768edfa035a42e0/ga4_data/fct/fact_events). This project's SQL analysis and dashboard are separate from that repository's models and reported findings.

[Source limitations](provenance/SOURCE_NOTES.md) · [File manifest](provenance/source_manifest.json) · [Third-party notices](NOTICE.md)

Upstream code licensing does not establish redistribution rights to Google's underlying data. Raw data is not bundled. Historical evidence is retained without upgrading it into a claim of source completeness.
