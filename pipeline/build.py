#!/usr/bin/env python3
"""Build site/index.html from terminal/template.html + live data.

Injects:
  __SERIES__        terminal/series.json
  const REC = ...   record label + how many earlier records, from team/data/registry.csv
  const TR = ...    track record per tracker, from team/data/verdict_track_record.csv
  const LAUNCH = .. open backlog items and what blocks each, from team/data/backlog.csv
  const ASOF        newest raw observation date per ring (terminal/asof.json)
  const REFRESH     date of the last data fetch (pipeline/stale.json) and page build time
  const STALE_IDS   ids whose last refresh failed, from pipeline/stale.json
Lines are replaced only if present, so the template can evolve independently.
"""
import csv, json, os, re, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
J = lambda o: json.dumps(o, separators=(",", ":"), ensure_ascii=False)

t = open(P("terminal", "template.html")).read()
t = t.replace("__SERIES__", J(json.load(open(P("terminal", "series.json")))))

tr_path = P("team", "data", "verdict_track_record.csv")
if os.path.exists(tr_path):
    tr = {}
    for r in csv.DictReader(open(tr_path)):
        k = "a" if r["verdict"] == "ALARMING" else "u"
        d = tr.setdefault(r["tracker_id"], {"a": [0, 0], "u": [0, 0]})
        d[k][0] += r["outcome"] == "HELD"; d[k][1] += 1
    t = re.sub(r"^const TR = .*;$", lambda m: "const TR = " + J(tr) + ";", t, count=1, flags=re.M)

reg_path = P("team", "data", "registry.csv")
if os.path.exists(reg_path):
    rec = {r["tracker_id"]: {"r": r["record"], "n": int(r["records_count"] or 0)}
           for r in csv.DictReader(open(reg_path)) if "records_count" in r}
    t = re.sub(r"^const REC = .*;$", lambda m: "const REC = " + J(rec) + ";", t, count=1, flags=re.M)

fc_path = P("terminal", "forecasts.json")
if os.path.exists(fc_path):
    t = re.sub(r"^const FC_AUTO = .*;$", lambda m: "const FC_AUTO = " + J(json.load(open(fc_path))) + ";", t, count=1, flags=re.M)

bl_path = P("team", "data", "backlog.csv")
if os.path.exists(bl_path):
    def blocker(r):
        if r["status"] == "speculative":
            return "Hypothesis: needs a test the fact checker accepts"
        if "event" in (r["history_months"] or ""):
            return "Event series: needs a past-event baseline, not a monthly one"
        m = re.search(r"\d+", r["history_months"] or "")
        if not m or int(m.group()) < 36:
            return "Needs 36+ periods of history"
        if r["fact_check"] != "PASS":
            return "Awaiting fact check"
        return "Needs more independent sightings"
    launch = [{"t": r["title"], "c": r["category"], "s": r["series_source"], "tier": r["source_tier"],
               "st": r["status"], "b": blocker(r)}
              for r in csv.DictReader(open(bl_path)) if r["status"] in ("backlog", "verifying", "speculative", "promoted")]
    t = re.sub(r"^const LAUNCH = .*;$", lambda m: "const LAUNCH = " + J(launch) + ";", t, count=1, flags=re.M)

stale, checked = [], ""
if os.path.exists(P("pipeline", "stale.json")):
    sj = json.load(open(P("pipeline", "stale.json")))
    stale, checked = [x["id"] for x in sj["stale"]], sj.get("checked", "")
ap = P("terminal", "asof.json")
asof = json.load(open(ap)) if os.path.exists(ap) else {}
t = re.sub(r"^const ASOF = .*;$", lambda m: "const ASOF = " + J(asof) + ";", t, count=1, flags=re.M)
import datetime
refresh = {"checked": checked, "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
t = re.sub(r"^const REFRESH = .*;$", lambda m: "const REFRESH = " + J(refresh) + ";", t, count=1, flags=re.M)
t = re.sub(r"^const TR = ", lambda m: "const STALE_IDS = " + J(stale) + ";\n" + m.group(0), t, count=1, flags=re.M)

os.makedirs(P("site", "data"), exist_ok=True)
open(P("site", "index.html"), "w").write(t)
for f in ("registry.csv", "backlog.csv", "verdict_track_record.csv"):
    if os.path.exists(P("team", "data", f)):
        shutil.copy(P("team", "data", f), P("site", "data", f))
print(f"built site/index.html ({len(stale)} stale)")
