#!/usr/bin/env python3
"""Backlog reviewer: should anything move from backlog to the forefront?

Usage: python3 -I promote.py <backlog.csv> <signals.csv> [YYYY-MM-DD]
Prints one recommendation per open item. It never edits the backlog; the
project manager applies the call after reading it.

Rules (data first, one-offs stay parked):
  PROMOTE  fact_check = PASS, a candidate series from an official or specialist
           source with >= 36 periods of history, and attention that is more than
           a one-off: >= 3 sightings from >= 2 distinct domains in the last 30 days
           (an official alert plus one independent domain also counts).
  VERIFY   attention clears the bar but fact check or data is missing: send to the
           fact checker and the FDE.
  ARCHIVE  no sighting in 90 days.
  HOLD     everything else (including every speculative item without a PASS).
"""
import csv, re, sys
from datetime import date, timedelta

OPEN = {"backlog", "verifying", "speculative"}


def months(h):
    m = re.search(r"\d+", h or "")
    return int(m.group()) if m else 0


def main(backlog, signals, today=None):
    today = date.fromisoformat(today) if today else date.today()
    sig = list(csv.DictReader(open(signals)))
    for it in csv.DictReader(open(backlog)):
        if it["status"] not in OPEN:
            continue
        mine = [s for s in sig if s["item_id"] == it["item_id"]]
        recent = [s for s in mine if date.fromisoformat(s["seen_on"]) >= today - timedelta(30)]
        last = max([date.fromisoformat(s["seen_on"]) for s in mine] + [date.fromisoformat(it["first_seen"])])
        domains = {s["domain"] for s in recent}
        official = any(s["source_tier"] == "official" for s in recent)
        attention = len(domains) >= 2 and (len(recent) >= 3 or official)
        data_ok = it["source_tier"] in ("official", "specialist") and months(it["history_months"]) >= 36
        checked = it["fact_check"] == "PASS"
        if (today - last).days > 90:
            call = "ARCHIVE"
        elif attention and data_ok and checked:
            call = "PROMOTE"
        elif attention and it["status"] != "speculative":
            need = [n for n, ok in (("fact check", checked), ("36+ periods of data", data_ok)) if not ok]
            call = "VERIFY (" + ", ".join(need) + ")"
        else:
            call = "HOLD"
        print(f"{it['item_id']}  {call:<40} {len(recent)} sightings/{len(domains)} domains  {it['title']}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
