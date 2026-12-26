-- Input: daily_coverage, one row per observed_date. Use the existing audit flag
-- only for comparison. A zero-cart run can span dates with different flags.
WITH classified AS (
    SELECT *,
        CASE
            WHEN has_records AND event_rows > 0 AND cart_events = 0 THEN 'zero_cart'
            WHEN flagged AND has_records AND event_rows > 0 AND cart_events > 0
                THEN 'flagged_with_cart'
            WHEN flagged THEN 'flagged_unknown'
        END AS finding
    FROM daily_coverage
), gaps AS (
    -- Filtering first is safe because we measure elapsed calendar days.
    -- A dropped date or a date of another kind leaves a gap of at least two.
    SELECT *,
        observed_date - lag(observed_date) OVER (
            PARTITION BY finding ORDER BY observed_date
        ) AS days_since_previous
    FROM classified
    WHERE finding IS NOT NULL
), runs AS (
    SELECT *,
        sum(CASE WHEN days_since_previous = 1 THEN 0 ELSE 1 END) OVER (
            PARTITION BY finding ORDER BY observed_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS run_id
    FROM gaps
)
SELECT finding,
    min(observed_date) AS start_date,
    max(observed_date) AS end_date,
    count(*) AS days,
    count(*) FILTER (WHERE flagged) AS flagged_days,
    count(*) FILTER (WHERE NOT flagged) AS unflagged_days,
    count(*) FILTER (WHERE flagged IS NULL) AS unknown_flag_days,
    -- Never present a subtotal of known dates as a complete event total.
    CASE WHEN count(event_rows) = count(*) THEN sum(event_rows) END AS event_rows,
    CASE WHEN count(view_events) = count(*) THEN sum(view_events) END AS view_events,
    CASE WHEN count(checkout_events) = count(*) THEN sum(checkout_events) END AS checkout_events,
    CASE WHEN count(purchase_events) = count(*) THEN sum(purchase_events) END AS purchase_events
FROM runs
GROUP BY finding, run_id
ORDER BY start_date;
