#!/usr/bin/env python3
"""Second hindsight pass: grade our own past verdicts against what happened next.

Usage: python3 -I hindsight_review.py <series.json> <out.csv> [horizon_months=3]

For every tracker and every month with a full baseline, replay verdict.py as if
it were that month (no peeking), then look `horizon` months ahead:
  HELD      still |z| >= 1 on the same side  -> the call was a real shift
  REVERTED  back inside |z| < 1               -> it was a blip
So each tracker gets a track record: when we said ALARMING, how often did it hold?
A tracker whose alarms mostly revert is noisy; the PM should widen its bands or
lengthen its baseline. Writes one row per call and prints a summary.
"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verdict import judge, scores, conservative, month_label


def main(src, out, horizon=3):
    horizon = int(horizon)
    rows, summary = [], []
    for s in json.load(open(src)):
        v = s["v"]
        tally = {"ALARMING": [0, 0], "UNUSUAL": [0, 0]}
        for i in range(36, len(v) - horizon):
            if v[i] is None:
                continue
            j = judge(v[:i + 1], i)
            if j["verdict"] not in tally or j["conservative_z"] == "":
                continue
            later = conservative(*scores(v, i + horizon)) if v[i + horizon] is not None else None
            if later is None:
                continue
            held = abs(later) >= 1 and (later > 0) == (j["conservative_z"] > 0)
            tally[j["verdict"]][0] += held; tally[j["verdict"]][1] += 1
            rows.append(dict(tracker_id=s["id"], name=s["name"], called_in=month_label(i),
                             verdict=j["verdict"], z_then=j["conservative_z"],
                             checked_in=month_label(i + horizon), z_later=round(later, 2),
                             outcome="HELD" if held else "REVERTED"))
        a, u = tally["ALARMING"], tally["UNUSUAL"]
        summary.append((s["name"], a, u))
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    fmt = lambda t: f"{t[0]}/{t[1]} held" if t[1] else "none"
    print(f"{'tracker':<34} {'ALARMING calls':<16} UNUSUAL calls")
    for n, a, u in sorted(summary, key=lambda r: -r[1][1]):
        print(f"{n:<34} {fmt(a):<16} {fmt(u)}")
    A = [sum(x) for x in zip(*[a for _, a, _ in summary])]
    U = [sum(x) for x in zip(*[u for _, _, u in summary])]
    print(f"\nAll trackers, {horizon}-month horizon: ALARMING held {A[0]}/{A[1]}, UNUSUAL held {U[0]}/{U[1]}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
