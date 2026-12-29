"""Read-only local GA4 dashboard. All metrics come from the shared SQL views."""
from datetime import date
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from dashboard import data, i18n


def update_url():
    st.query_params["lang"] = "en" if st.session_state.language == "English" else "zh"


if "language" not in st.session_state:
    st.session_state.language = "English" if st.query_params.get("lang") == "en" else "中文"
lang = "en" if st.session_state.language == "English" else "zh"
copy = i18n.labels(i18n.COPY, lang)
columns = i18n.labels(i18n.COLUMNS, lang)
pages = i18n.labels(i18n.PAGES, lang)
cohorts = i18n.labels(i18n.COHORTS, lang)
device_names = i18n.labels(i18n.DEVICES, lang)
classes = i18n.labels(i18n.CLASSES, lang)
rules = i18n.labels(i18n.RULES, lang)
st.set_page_config(page_title=f"{copy['title']} | GA4", page_icon="◈", layout="wide")
st.html("""
<style>
[data-testid="stMainBlockContainer"] {padding:3.7rem clamp(1rem, 4vw, 4rem) 2.5rem; max-width:1440px}
[data-testid="stSidebar"] {border-right:1px solid #dce6eb}
[data-testid="stSidebarContent"] > div {padding-top:2.5rem}
[data-testid="stMain"] h1 {font-size:clamp(1.6rem, 3vw, 2.2rem); letter-spacing:-.034em; padding:.15rem 0}
[data-testid="stMain"] h3 {font-size:1.16rem; letter-spacing:-.015em; padding:.3rem 0}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *
    {color:#3f596c!important; opacity:1!important; line-height:1.45}
[data-testid="stMetricValue"] {font-size:clamp(1.5rem, 2.5vw, 2rem); color:#10374a; font-weight:650;
    font-variant-numeric:tabular-nums; letter-spacing:-.025em}
[data-testid="stMetricLabel"] p {color:#476273; font-size:.86rem}
.ga4-brand {font-weight:750; letter-spacing:.13em; font-size:.77rem; color:#146779; padding:.4rem 0}
.ga4-brand::before {content:""; display:inline-block; vertical-align:-1px; width:4px; height:12px;
    margin-right:.6rem; background:#118477; box-shadow:5px -4px #e2a84e}
.st-key-toolbar [data-testid="stHorizontalBlock"] {align-items:center}
.st-key-page [role="radiogroup"], .st-key-language [role="radiogroup"], .st-key-rule [role="radiogroup"]
    {gap:.35rem; flex-wrap:wrap}
:is(.st-key-page,.st-key-language,.st-key-rule) [role="radiogroup"] label
    {border:1px solid #d4e1e5; background:#fff; padding:.37rem .74rem; border-radius:8px; margin:0}
:is(.st-key-page,.st-key-language,.st-key-rule) [role="radiogroup"] label:has(input:checked)
    {background:#115d68; border-color:#115d68; color:#fff!important}
:is(.st-key-page,.st-key-language,.st-key-rule) [role="radiogroup"] label:has(input:checked) *
    {color:#fff!important; -webkit-text-fill-color:#fff!important}
:is(.st-key-page,.st-key-language,.st-key-rule) [role="radiogroup"] label:focus-within
    {outline:2px solid #127c87; outline-offset:2px}
:is(.st-key-page,.st-key-language,.st-key-rule) [role="radiogroup"] label > div:first-child
    {position:absolute; width:1px; height:1px; overflow:hidden; opacity:0}
:is(.st-key-page,.st-key-language,.st-key-rule) [role="radiogroup"] label p {font-weight:600;font-size:.88rem}
.st-key-events,.st-key-session {container-type:inline-size}
:is(.st-key-events,.st-key-session) [data-testid="stHorizontalBlock"]
    {display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.75rem}
.st-key-session [data-testid="stHorizontalBlock"] {grid-template-columns:repeat(3,minmax(0,1fr))}
:is(.st-key-events,.st-key-session) [data-testid="stColumn"]
    {width:100%!important; min-width:0!important; background:white; border:1px solid #dce6eb; border-radius:12px;
     padding:.85rem 1rem; overflow:hidden}
.st-key-events [data-testid="stColumn"]:nth-child(3) [data-testid="stMetricValue"] {color:#995607}
.st-key-coverage,.st-key-breakdown,.st-key-device_chart,.st-key-weekly {background:white; border-color:#dce6eb; border-radius:12px}
@container (max-width:720px) {
  .st-key-events [data-testid="stHorizontalBlock"] {grid-template-columns:repeat(2,minmax(0,1fr))}
  .st-key-session [data-testid="stHorizontalBlock"] {grid-template-columns:minmax(0,1fr)}
}
@container (max-width:320px) {
  .st-key-events [data-testid="stHorizontalBlock"] {grid-template-columns:minmax(0,1fr)}
}
</style>
""")


def choose(widget, label, options, key, **kwargs):
    """Remember a stable semantic key when Streamlit recreates localized controls."""
    state = st.session_state
    saved = f"_saved_{key}"
    if key not in state or state.get(f"_lang_{key}") != lang:
        state[key] = options[state.get(saved, next(iter(options)))]
    state[f"_lang_{key}"] = lang
    value = widget(label, list(options.values()), key=key, **kwargs)
    state[saved] = next(k for k, v in options.items() if v == value)
    return state[saved]


def integer(value):
    return "—" if pd.isna(value) else f"{int(value):,}"


def pct(value):
    return "—" if pd.isna(value) else f"{value:.2%}"


def table(frame, *, compact=False):
    """Translate display copies only. Preserve raw field names and codes for CSV."""
    display = frame.copy()
    for field, labels in [("device", device_names), ("device_group", device_names),
                          ("scope", cohorts), ("purchase_path_class", classes)]:
        if field in display:
            display[field] = display[field].map(labels)
    for field in ("purchase_record_rate", "incomplete_purchase_path_rate"):
        if field in display:
            display[field] = display[field].map(pct)
    for field in display.select_dtypes(include="bool"):
        display[field] = display[field].map({True: copy["yes"], False: copy["no"]})
    # Compact labels keep the group comparison readable beside the filter panel.
    # Hovering a header reveals the full metric label. SQL/CSV column names stay intact.
    config = None
    if compact:
        config = {
            columns[key]: st.column_config.Column(
                label=labels[1 if lang == "en" else 0], help=columns[key], width=width)
            for key, (labels, width) in i18n.GROUP_HEADERS.items()
        }
    st.dataframe(display.rename(columns=columns), column_config=config, hide_index=True, width="stretch")


def download(frame, label, key):
    st.download_button(
        label, frame.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{key}.csv", mime="text/csv", key=key,
    )


def plot(chart, height):
    styled = (chart.properties(height=height)
              .configure_view(stroke=None)
              .configure_axis(gridColor="#e7eef0", domain=False, ticks=False, labelPadding=7,
                              titleColor="#4b6272", labelColor="#4b6272", titlePadding=10))
    st.altair_chart(styled, use_container_width=True, theme=None)


@st.cache_data(show_spinner=False)
def load_summary(start, end, devices, version):
    return data.summary(start, end, devices)


@st.cache_data(show_spinner=False)
def load_daily(start, end, devices, version):
    return data.daily(start, end, devices)


with st.container(horizontal=True, horizontal_alignment="distribute",
                  vertical_alignment="center", key="toolbar"):
    st.markdown(f'<div class="ga4-brand">{escape(copy["eyebrow"])}</div>',
                unsafe_allow_html=True, width="content")
    st.radio("Language / 语言", ["English", "中文"], horizontal=True, key="language",
             label_visibility="collapsed", on_change=update_url)
page = choose(st.radio, copy["page"], pages, "page", horizontal=True, label_visibility="collapsed")

with st.sidebar:
    st.subheader(copy["filters"])
    st.caption(copy["source"])
    first, last = date.fromisoformat(data.START), date.fromisoformat(data.END)
    period = st.date_input(copy["period"], (first, last), min_value=first, max_value=last,
                           key="period", format="YYYY-MM-DD")
    if "devices" not in st.session_state or st.session_state.get("_device_lang") != lang:
        st.session_state.devices = st.session_state.get("devices", data.DEVICES)
    st.session_state._device_lang = lang
    devices = st.multiselect(copy["devices"], data.DEVICES, key="devices",
                             format_func=device_names.get, placeholder=copy["choose"])
    st.divider()
    st.markdown(f"**{copy['dates']}**")
    st.write(copy["ranges"])
    st.caption(copy["flag_help"])
    st.caption(copy["scope_note"])

st.title(pages[page], anchor=False)
if not data.DB.exists():
    st.error(copy["no_db"])
    st.stop()
if len(period) != 2:
    st.warning(copy["date_error"])
    st.stop()
if not devices:
    st.warning(copy["device_error"])
    st.stop()

start, end = period
selected_devices = (copy["all_devices"] if set(devices) == set(data.DEVICES)
                    else " / ".join(device_names[d] for d in devices))
st.caption(f"**{start} – {end}**　·　{selected_devices}　·　" +
           copy["by_event" if page == "quality" else "by_session"])
version = data.DB.stat().st_mtime_ns
summary = load_summary(start, end, devices, version)
combined = summary[summary.device_group == "ALL_DEVICES"]
stages = [columns[name] for name in ("view_events", "cart_events", "checkout_events", "purchase_events")]


def coverage_chart(daily, field, title):
    # An ordinal day per band keeps dates exact, including zero and missing days.
    days = daily.copy()
    days["date"] = days.observed_date.dt.strftime("%Y-%m-%d")
    days["tick"] = days.observed_date.dt.strftime("%m/%d")
    days["count"] = days[field].map(integer).where(days.has_records, copy["missing"])
    days["status"] = days.flagged.map({True: copy["yes"], False: copy["no"]})
    ticks = days.tick.tolist()
    shown = ticks[::max(1, (len(ticks) + 4) // 5)]
    base = alt.Chart(days).encode(
        x=alt.X("tick:O", sort=ticks, title=None, axis=alt.Axis(values=shown, labelAngle=0),
                scale=alt.Scale(paddingInner=0, paddingOuter=0)),
        tooltip=[alt.Tooltip("date:N", title=columns["observed_date"]),
                 alt.Tooltip("count:N", title=title),
                 alt.Tooltip("status:N", title=columns["flagged"])],
    )
    background = base.mark_rect().encode(
        color=alt.when("!datum.has_records").then(alt.value("#cbd4dd"))
                 .when("datum.flagged").then(alt.value("#ffe8bf")).otherwise(alt.value("#ffffff")))
    bars = base.mark_bar(color="#157b80", width=alt.RelativeBandSize(band=0.77)).encode(
        y=alt.Y(f"{field}:Q", title=None, axis=alt.Axis(format=",d", tickMinStep=1, tickCount=4)))
    plot((background + bars).properties(title=title), 158)


def quality():
    daily = load_daily(start, end, devices, version)
    stats = [("events", daily.event_rows.sum(min_count=1)), ("covered", daily.has_records.sum()),
             ("marked", daily.flagged.sum()), ("buys", daily.purchase_events.sum(min_count=1))]
    with st.container(key="events"):
        for card, (label, value) in zip(st.columns(4), stats):
            card.metric(copy[label], integer(value))
    with st.container(key="coverage", border=True):
        st.subheader(copy["coverage"], anchor=False)
        st.caption(copy["legend"])
        fields = ["view_events", "cart_events", "checkout_events", "purchase_events"]
        for j, (field, label) in enumerate(zip(fields, stages)):
            if j % 2 == 0:
                pair = st.columns(2)
            with pair[j % 2]:
                coverage_chart(daily, field, label)
    st.subheader(copy["flag_details"], anchor=False)
    selected = daily[daily.flagged]
    observed = selected[selected.has_records]
    if selected.empty:
        st.caption(copy["no_flags"])
    elif observed.empty:
        st.info(copy["no_coverage"])
    else:
        st.warning(copy["flag_summary"].format(
            n=len(selected), covered=len(observed), missing=len(selected) - len(observed),
            carts=integer(observed.cart_events.sum(skipna=False)),
            checkouts=integer(observed.checkout_events.sum(skipna=False)),
            purchases=integer(observed.purchase_events.sum(skipna=False)),
        ))
    table(selected)
    with st.expander(copy["details"]):
        table(data.query(
            """SELECT * FROM daily_device WHERE observed_date BETWEEN ?::DATE AND ?::DATE
            AND device IN (SELECT unnest(?)) ORDER BY 1,2""", [str(start), str(end), devices]))
    download(daily, copy["daily_download"], "daily_filtered")
    st.subheader(copy["session_quality"], anchor=False)
    st.caption(copy["counts_note"])
    group = combined[combined.scope == "all"]
    if not group.empty:
        row = group.iloc[0]
        st.write(copy["issues"].format(none=integer(row.no_session_start),
                 multiple=integer(row.multiple_session_start),
                 cross=integer(row.cross_date), long=integer(row.over_24h)))
    st.write(copy["revenue"])


def evidence(row, scope):
    with st.container(key="breakdown", border=True):
        st.subheader(copy["evidence"], anchor=False)
        mode = choose(st.radio, copy["rule"], rules, "rule", horizontal=True)
        st.markdown(copy[f"{mode}_count"].format(
            count=integer(row[f"{mode}_purchase"]), ties=integer(row.tie_only)))
        evidence_counts = pd.DataFrame({
            "purchase_path_class": list(classes),
            "sessions": [int(row.strict_purchase), int(row.tie_only),
                         int(row.all_present_not_ordered), int(row.missing_prerequisite)],
        })
        chart = alt.Chart(evidence_counts.assign(category=list(classes.values()))).encode(
            y=alt.Y("category:N", title=None, sort=list(classes.values()),
                    axis=alt.Axis(labelLimit=150, labelFontSize=11)),
            x=alt.X("sessions:Q", title=None, axis=None, scale=alt.Scale(zero=True)),
            tooltip=[alt.Tooltip("category:N", title=columns["purchase_path_class"]),
                     alt.Tooltip("sessions:Q", title=columns["sessions"], format=",.0f")])
        bars = chart.mark_bar(size=16, cornerRadiusEnd=3).encode(
            color=alt.Color("category:N", legend=None,
                            scale=alt.Scale(domain=list(classes.values()),
                                            range=["#157b80", "#c4790e", "#657798", "#a4b3c5"])))
        numbers = chart.mark_text(dx=6, align="left", fontSize=12, color="#183b50").encode(
            text=alt.Text("sessions:Q", format=",.0f"))
        plot((bars + numbers).properties(padding={"right": 48}), 140)
        st.caption(copy["ordering_note"])
        table(evidence_counts)
    st.subheader(copy["stages"], anchor=False)
    table(pd.DataFrame({
        "stage": stages,
        "present": [row.view_sessions, row.cart_sessions, row.checkout_sessions, row.purchase_sessions],
        "strict": [row.strict_view, row.strict_cart, row.strict_checkout, row.strict_purchase],
        "upper": [row.strict_view, row.upper_cart, row.upper_checkout, row.upper_purchase],
    }))
    with st.expander(copy["step_rates"]):
        steps = []
        for rule, label in rules.items():
            counts = [row.strict_view, row[f"{rule}_cart"], row[f"{rule}_checkout"], row[f"{rule}_purchase"]]
            for i, step in enumerate(("view_cart", "cart_checkout", "checkout_purchase")):
                steps.append([label, f"{stages[i]} → {stages[i+1]}", int(counts[i+1]),
                              int(counts[i]), pct(row[f"{rule}_{step}_rate"])])
        table(pd.DataFrame(steps, columns=["rule", "step", "numerator", "denominator", "continuation"]))
        st.caption(copy["step_note"])
    with st.expander(copy["examples"]):
        st.caption(copy["example_help"])
        table(data.purchase_examples(start, end, devices, scope))


def followup():
    # Date and device filters apply here even when the chosen session group is empty.
    with st.expander(copy["followup"]):
        st.caption(copy["anchor"])
        table(data.followup(start, end, devices))
        st.caption(copy["followup_note"])


def weekly_chart(frame):
    # The two flag groups are mutually exclusive. Sum counts, never percentages.
    grouped = (frame.groupby(["week_start", "device", "partial_week", "selected_calendar_days"],
                             as_index=False)[["sessions", "purchase_sessions"]].sum())
    grouped["week"] = grouped.week_start.dt.strftime("%m/%d") + grouped.partial_week.map(
        {True: "*", False: ""})
    grouped["label"] = grouped.device.map(device_names)
    grouped["date"] = grouped.week_start.dt.strftime("%Y-%m-%d")
    calendar = pd.date_range(start=pd.Timestamp(start) - pd.Timedelta(days=start.weekday()),
                             end=end, freq="W-MON")
    weeks = [day.strftime("%m/%d") + ("*" if day.date() < start or
             (day + pd.Timedelta(days=6)).date() > end else "") for day in calendar]
    shown = [device_names[d] for d in data.DEVICES if d in devices]
    palette = dict(zip(device_names.values(), ["#126872", "#409e95", "#7889ad"]))
    chart = alt.Chart(grouped).mark_bar(cornerRadiusEnd=2).encode(
        x=alt.X("week:N", title=None, scale=alt.Scale(domain=weeks),
                axis=alt.Axis(labelAngle=-40, labelOverlap="greedy")),
        xOffset=alt.XOffset("label:N", sort=shown),
        y=alt.Y("purchase_sessions:Q", title=columns["purchase_sessions"],
                axis=alt.Axis(format=",d", tickMinStep=1, tickCount=4)),
        color=alt.Color("label:N", title=None, legend=alt.Legend(orient="bottom"),
                        scale=alt.Scale(domain=shown, range=[palette[name] for name in shown])),
        tooltip=[alt.Tooltip("date:N", title=columns["week_start"]),
                 alt.Tooltip("label:N", title=columns["device"]),
                 alt.Tooltip("selected_calendar_days:Q", title=columns["selected_calendar_days"]),
                 alt.Tooltip("sessions:Q", title=columns["sessions"], format=",.0f"),
                 alt.Tooltip("purchase_sessions:Q", title=columns["purchase_sessions"], format=",.0f")])
    with st.container(key="weekly", border=True):
        st.subheader(copy["weekly_title"], anchor=False)
        plot(chart, 176)
        st.caption(copy["week_legend"])


def comparison(scope):
    by_device = summary[(summary.scope == scope) & (summary.device_group != "ALL_DEVICES")].copy()
    with st.container(key="device_chart", border=True):
        st.subheader(copy["by_device"], anchor=False)
        st.caption(copy["device_note"])
        by_device["label"] = by_device.device_group.map(device_names)
        chart = alt.Chart(by_device).encode(
            x=alt.X("label:N", title=None, sort=list(device_names.values()),
                    axis=alt.Axis(labelAngle=0)),
            y=alt.Y("purchase_record_rate:Q", title=columns["purchase_record_rate"],
                    axis=alt.Axis(format=".1%", tickCount=4), scale=alt.Scale(zero=True)),
            tooltip=[alt.Tooltip("label:N", title=columns["device"]),
                     alt.Tooltip("sessions:Q", title=columns["sessions"], format=",.0f"),
                     alt.Tooltip("purchase_sessions:Q", title=columns["purchase_sessions"], format=",.0f"),
                     alt.Tooltip("purchase_record_rate:Q", title=columns["purchase_record_rate"], format=".2%")])
        bars = chart.mark_bar(color="#157b80", size=52, cornerRadiusEnd=4)
        rates = chart.mark_text(dy=-10, color="#183b50", fontWeight="bold").encode(
            text=alt.Text("purchase_record_rate:Q", format=".2%"))
        plot(bars + rates, 192)
        table(by_device[["device_group", "sessions", "purchase_sessions", "purchase_record_rate",
                         "strict_purchase", "upper_purchase", "purchase_outside_strict",
                         "incomplete_purchase_path_rate", "touches_flagged", "sessions_with_ties"]])
    weekly = data.weekly(start, end, devices)
    if scope != "all":
        weekly = weekly[weekly.touches_flagged_date == (scope == "touch")]
    weekly_chart(weekly)
    st.subheader(copy["weekly"], anchor=False)
    st.caption(copy["week_note"])
    table(weekly)


def session_view():
    scope = choose(st.selectbox, copy["cohort"], cohorts, "scope", width=360)
    selected = combined[combined.scope == scope]
    if selected.empty:
        st.warning(copy["no_rows"])
    else:
        row = selected.iloc[0]
        metrics = [
            (columns["purchase_record_rate"], row.purchase_record_rate, row.purchase_sessions, row.sessions),
            (copy["strict_rate"], row.strict_complete_per_view, row.strict_purchase, row.view_sessions),
            (copy["incomplete"], row.incomplete_purchase_path_rate, row.purchase_outside_strict, row.purchase_sessions),
        ]
        with st.container(key="session"):
            for card, (label, value, n, d) in zip(st.columns(3, gap="small"), metrics):
                card.metric(label, pct(value))
                card.caption(copy["sessions_unit"].format(n=integer(n), d=integer(d)))
    st.subheader(copy["cohorts"], anchor=False)
    ordered = combined.sort_values("scope", key=lambda values: values.map(
        {key: i for i, key in enumerate(cohorts)}))
    table(ordered[list(i18n.GROUP_HEADERS)], compact=True)
    st.caption(copy["groups_note"])
    if not selected.empty:
        if page == "paths":
            evidence(row, scope)
        else:
            comparison(scope)
    if page == "paths":
        followup()
    download(summary, copy["session_download"], "session_comparisons_filtered")


if page == "quality":
    quality()
else:
    session_view()

st.info(copy["source_note"])
with st.expander(copy["limits"]):
    st.markdown(copy["limits_text"])
st.caption(copy["footer"])
