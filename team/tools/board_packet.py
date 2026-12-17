#!/usr/bin/env python3
"""Review board packet: what's trending, what's co-moving, what's calming down.

Usage: python3 -I board_packet.py <series.json> <signals.csv> <out.md>

Sections the board votes on:
  1. Calming down: live trackers where BOTH baselines have read |z| < 1 for 6+ months
     (vote: refresh less often) or 12+ months (vote: sunset to a link-only card).
     Core monitors are never sunset, only slowed.
  2. Heating up: |z| rose for 3 straight months and is now >= 1 (vote: refresh more often / feature it).
  3. Co-moving pairs: month-on-month % changes correlated |r| >= 0.6 over the last
     24 months, from different categories. Labelled "co-moving, not causal": shared
     drivers (oil, dollar, El Nino, seasonality) are the first suspect.
  4. Attention: backlog items with the most sightings in the last 30 days.
"""
import csv, json, os, statistics as st, sys
from collections import Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verdict import scores, conservative


def zpath(v):
    out = []
    for i in range(len(v)):
        out.append(conservative(*scores(v, i)) if v[i] is not None else None)
    return out


def loudest(v):
    """Largest |z| of the two baselines: quiet only if BOTH baselines say quiet."""
    out = []
    for i in range(len(v)):
        zs = [x for x in scores(v, i) if x is not None] if v[i] is not None else []
        out.append(max(map(abs, zs)) if zs else None)
    return out


def pct_changes(v, n):
    pairs = [(v[i - 1], v[i]) for i in range(len(v) - n, len(v))]
    return [None if a in (None, 0) or b is None else (b - a) / abs(a) for a, b in pairs]


def corr(a, b):
    xy = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(xy) < 18:
        return None
    xs, ys = zip(*xy)
    try:
        return st.correlation(xs, ys)
    except st.StatisticsError:
        return None


def main(src, signals, out):
    S = json.load(open(src))
    L = ["# Review board packet", f"Generated {date.today()}. Votes: one per role, majority wins, the fact checker can veto anything it can't verify.", ""]
    calm, hot = [], []
    for s in S:
        z = [x for x in zpath(s["v"]) if x is not None]
        if len(z) < 4:
            continue
        quiet = 0
        for x in reversed([x for x in loudest(s["v"]) if x is not None]):
            if x < 1: quiet += 1
            else: break
        if quiet >= 6:
            core = s["cat"] == "core"
            prop = "SUNSET to link-only" if quiet >= 12 and not core else "SLOW refresh one step" + (" (core: never sunset)" if core else "")
            calm.append((quiet, s["name"], prop))
        last4 = [abs(x) for x in z[-4:]]
        if all(b > a for a, b in zip(last4, last4[1:])) and last4[-1] >= 1:
            hot.append((round(z[-1], 2), s["name"]))
    L += ["## 1. Calming down (vote to slow or sunset)", ""]
    L += [f"- {n}: quiet {q} months -> proposed: {p}" for q, n, p in sorted(calm, reverse=True)] or ["- none"]
    L += ["", "## 2. Heating up (vote to feature or refresh more often)", ""]
    L += [f"- {n}: z now {z}, rising 3 months straight" for z, n in sorted(hot, key=lambda t: -abs(t[0]))] or ["- none"]
    L += ["", "## 3. Co-moving pairs, last 24 months (co-moving, not causal)", ""]
    ch = {s["id"]: (s, pct_changes(s["v"], 24)) for s in S if len(s["v"]) > 25}
    ids, pairs = list(ch), []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            sa, sb = ch[a][0], ch[b][0]
            if sa["cat"] == sb["cat"]:
                continue
            r = corr(ch[a][1], ch[b][1])
            if r is not None and abs(r) >= 0.6:
                pairs.append((round(r, 2), sa["name"], sb["name"]))
    L += [f"- {x} vs {y}: r = {r}. First suspect: a shared driver." for r, x, y in sorted(pairs, key=lambda t: -abs(t[0]))[:10]] or ["- none above 0.6"]
    L += ["", "## 4. Attention in the last 30 days (vote to host a visual)", ""]
    cut = date.today() - timedelta(30)
    cnt = Counter(r["item_id"] for r in csv.DictReader(open(signals)) if date.fromisoformat(r["seen_on"]) >= cut)
    L += [f"- {k}: {v} sightings" for k, v in cnt.most_common(8)] or ["- none"]
    L += ["", "## Votes", "", "| Item | Proposal | PM | Fact checker | FDE | Full-stack | Hound | Pitcher | Theorist | Result |", "|---|---|---|---|---|---|---|---|---|---|", ""]
    open(out, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
