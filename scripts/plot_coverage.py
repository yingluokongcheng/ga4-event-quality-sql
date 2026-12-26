"""Render the README chart from the fixed daily aggregate, without a database."""

import argparse
import csv
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
COVERAGE = ROOT / "reports/analysis/daily_coverage.csv"
OUTPUT = ROOT / "docs/coverage.svg"
START, END = date(2020, 11, 1), date(2021, 1, 31)
DATES = tuple(START + timedelta(days=i) for i in range((END - START).days + 1))
# November day numbers, inclusive, frozen in sql/marts/04_reporting.sql.
WINDOWS = ((2, 15), (21, 24))
FLAGGED = {date(2020, 11, d) for a, b in WINDOWS for d in range(a, b + 1)}


def read_counts(source):
    """Reject incomplete observations rather than showing missing days as zeros."""
    counts = {}
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        fields = {"observed_date", "has_records", "event_rows", "flagged",
                  "cart_events", "purchase_events"}
        names = rows.fieldnames or []
        if not fields.issubset(names) or len(set(names)) != len(names):
            raise ValueError("Missing or duplicate daily coverage columns")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"Malformed row at line {rows.line_num}")
            day = date.fromisoformat(row["observed_date"])
            if day in counts or not START <= day <= END:
                raise ValueError(f"Duplicate or out-of-range date {day}")
            total, cart, purchase = (int(row[key]) for key in
                                     ("event_rows", "cart_events", "purchase_events"))
            if row["has_records"] != "True" or total <= 0:
                raise ValueError(f"No confirmed records on {day}")
            if min(cart, purchase) < 0 or cart + purchase > total:
                raise ValueError(f"Invalid event counts on {day}")
            if row["flagged"] != str(day in FLAGGED) or (cart == 0) != (day in FLAGGED):
                raise ValueError(f"Expected fixed flags and zero-cart dates to agree on {day}")
            if day in FLAGGED and not purchase:
                raise ValueError(f"Missing purchase activity on flagged date {day}")
            counts[day] = cart, purchase
    if len(counts) != len(DATES):
        raise ValueError(f"Expected all {len(DATES)} calendar dates")
    return counts


def render(counts):
    left, step = 80, 8.5
    right = left + step * len(DATES)
    ink, muted, amber = "#142D40", "#486074", "#984500"
    headline = f"{len(FLAGGED)} days with no recorded add-to-cart events"
    purchases = sum(counts[d][1] for d in FLAGGED)
    subtitle = (f"The extract records purchases on every one of those days, "
                f"with {purchases:,} purchase events in total.")
    periods = " and ".join(f"Nov {a}–{b}" for a, b in WINDOWS)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="496" '
        'viewBox="0 0 900 496" role="img" aria-labelledby="title desc" '
        'font-family="Arial, Helvetica, sans-serif">',
        f'<title id="title">{headline}</title>',
        f'<desc id="desc">Daily event counts from {START} to {END} on separate scales. '
        f'The shaded dates ({periods}, 2020) have zero add-to-cart events. {subtitle}</desc>',
        '<rect width="900" height="496" fill="#FFFFFF"/>',
    ]

    def label(x, y, value, size=14, color=muted, weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>')

    def x(day):
        return left + ((day - START).days + 0.5) * step

    label(32, 32, "GA4   /   DAILY EVENT COVERAGE", 14, "#116A70", 700)
    label(866, 32, f"Nov 2020 – Jan 2021   ·   {len(DATES)} days", 15, anchor="end")
    label(32, 69, headline, 28, ink, 700)
    label(32, 96, subtitle, 17, muted)
    svg.append('<path d="M32 117 H868" stroke="#D6E0E7"/>')

    # Both panels use identical day centers. Shading spans the full day bins.
    panels = [
        ("Add-to-cart events per day", "#126D77", 182, 2400),
        ("Purchase events per day", "#3456A0", 346, 180),
    ]
    height = 104
    for index, (name, color, top, limit) in enumerate(panels):
        if max(pair[index] for pair in counts.values()) > limit:
            raise ValueError(f"{name} exceed the chart scale")
        label(32, top - 35, name, 19, color, 700)
        total = sum(counts[d][index] for d in FLAGGED)
        label(866, top - 35, f"{total:,} events on highlighted dates", 16, amber, 700, "end")
        for a, b in WINDOWS:
            start = x(date(2020, 11, a)) - step / 2
            width = (b - a + 1) * step
            svg.append(f'<rect x="{start}" y="{top}" width="{width}" height="{height}" '
                       'fill="#FFE6C3"/>')
            if index == 0:
                label(start + width / 2, top - 8, f"Nov {a}–{b}", 14, amber, 700, "middle")
        for tick in (0, limit // 2, limit):
            y = top + height * (1 - tick / limit)
            label(left - 12, y + 5, f"{tick:,}", anchor="end")
            svg.append(f'<path d="M{left} {y} H{right}" stroke="#CFDBE3"/>')

        points = []
        markers = []
        for day in DATES:
            count = counts[day][index]
            y = top + height * (1 - count / limit)
            points.append(f"{x(day)},{y:.3f}")
            fill = amber if day in FLAGGED else color
            markers.append(f'<circle cx="{x(day)}" cy="{y:.3f}" r="2.7" fill="{fill}">'
                           f'<title>{day} · {name} · {count:,}</title></circle>')
        svg.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" '
                   'stroke-width="2.2" stroke-linejoin="round"/>')
        svg.extend(markers)

    for day in DATES:
        if day.day in (1, 15) or day == END:
            month = {11: "Nov", 12: "Dec", 1: "Jan"}[day.month]
            svg.append(f'<path d="M{x(day)} 455 v5" stroke="{muted}"/>')
            label(x(day), 479, f"{month} {day.day}", 14, anchor="middle")
    return "\n".join(svg + ["</svg>", ""]).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the SVG is missing or stale")
    args = parser.parse_args()
    try:
        expected = render(read_counts(COVERAGE))
        if args.check:
            if not OUTPUT.is_file() or OUTPUT.read_bytes() != expected:
                parser.error("Missing or stale docs/coverage.svg. Run python scripts/plot_coverage.py")
        else:
            OUTPUT.write_bytes(expected)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
