#!/usr/bin/env python3
"""Hindsight verdict for every tracker: is the latest reading common or alarming?

Usage: python3 -I verdict.py <series.json> <registry.csv>
series.json: list of {id, name, cat, v: [monthly values from 2021-01]} (None allowed).
Writes registry.csv (overwrites the verdict columns, keeps nothing else) and prints a table.

Two baselines, and the verdict uses the more conservative one (both must agree):
  seasonal z  = latest vs the same calendar month in up to 5 prior years (needs >= 3)
  rolling z   = latest vs the 36 months before it (needs >= 24)
records_count = how many earlier months also set a record: a "record high" that
happens every other month (nominal prices, indices) is routine, not news.
Bands on the conservative |z|:  < 1 STATUS QUO,  1-2 UNUSUAL,  >= 2 ALARMING.
ALARMING also needs persistence: the month before must be >= 1.5 on the same side,
or the latest must be a record for the whole history. Otherwise it is capped at UNUSUAL
and tagged "one-off?" so a single spike never reads as a trend.
"""
import csv, json, statistics as st, sys
from datetime import date

START_Y, START_M = 2021, 1


def month_label(i):
    y, m = divmod(START_M - 1 + i, 12)
    return f"{START_Y + y}-{m + 1:02d}"


def z(x, base):
    base = [b for b in base if b is not None]
    if len(base) < 3:
        return None
    sd = st.stdev(base)
    return None if sd == 0 else (x - st.mean(base)) / sd


def scores(v, i):
    x = v[i]
    if x is None:
        return None, None
    seas = z(x, [v[i - 12 * k] for k in range(1, 6) if i - 12 * k >= 0])
    roll_base = [b for b in v[max(0, i - 36):i] if b is not None]
    roll = z(x, roll_base) if len(roll_base) >= 24 else None
    return seas, roll


def conservative(a, b):
    vals = [s for s in (a, b) if s is not None]
    if not vals:
        return None
    if len(vals) == 2 and (vals[0] > 0) != (vals[1] > 0):
        return 0.0  # baselines disagree on direction: no signal
    return min(vals, key=abs)


def judge(v, i=None):
    if i is None:
        i = max(k for k, x in enumerate(v) if x is not None)
    seas, roll = scores(v, i)
    c = conservative(seas, roll)
    prev = conservative(*scores(v, i - 1)) if i >= 1 else None
    hist = [x for x in v[:i] if x is not None]
    if not hist:
        return dict(latest_month=month_label(i), latest_value=v[i], seasonal_z="", rolling36_z="",
                    conservative_z="", pctile_since_2021="", record="", records_count=0,
                    verdict="INSUFFICIENT HISTORY", flag="")
    rec = "high" if v[i] > max(hist) else "low" if v[i] < min(hist) else ""
    pct = round(100 * sum(h <= v[i] for h in hist) / len(hist))
    # How routine are records here? Months (after the first year) that set a new high or low.
    recs, mx, mn = 0, None, None
    for k, x in enumerate(v[:i]):
        if x is None:
            continue
        if mx is not None and k >= 12 and (x > mx or x < mn):
            recs += 1
        mx = x if mx is None else max(mx, x); mn = x if mn is None else min(mn, x)
    if c is None:
        verdict, tag = "INSUFFICIENT HISTORY", ""
    elif abs(c) < 1:
        verdict, tag = "STATUS QUO", ""
    elif abs(c) < 2:
        verdict, tag = "UNUSUAL", ""
    else:
        persisted = prev is not None and abs(prev) >= 1.5 and (prev > 0) == (c > 0)
        verdict, tag = ("ALARMING", "") if (persisted or rec) else ("UNUSUAL", "one-off?")
    r = lambda s: "" if s is None else round(s, 2)
    return dict(latest_month=month_label(i), latest_value=v[i], seasonal_z=r(seas),
                rolling36_z=r(roll), conservative_z=r(c), pctile_since_2021=pct,
                record=rec, records_count=recs, verdict=verdict, flag=tag)


def main(src, out):
    rows = []
    for s in json.load(open(src)):
        rows.append(dict(tracker_id=s["id"], name=s["name"], category=s["cat"],
                         source=s.get("src", ""), status="live", **judge(s["v"]),
                         reviewed=date.today().isoformat()))
    rows.sort(key=lambda r: -abs(r["conservative_z"] or 0))
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    for r in rows:
        print(f"{r['verdict']:<11} {str(r['conservative_z']):>6}  {r['name']:<34} {r['latest_month']} {r['flag']}{' record ' + r['record'] if r['record'] else ''}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
