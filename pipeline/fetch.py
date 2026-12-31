#!/usr/bin/env python3
"""Refresh terminal/series.json from the publishers. Runs on GitHub Actions.

- Every id in series.json is refreshed using pipeline/sources.json.
- Values are monthly (daily/weekly series averaged), from 2021-01, complete months only.
- If a source fails, the old values are kept and the id is listed in pipeline/stale.json,
  so one broken feed never blanks the page.
"""
import csv, io, json, os, sys, time, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = (2021, 1)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Accept": "text/csv,application/json,*/*"}
FRED_KEY = os.environ.get("FRED_API_KEY", "").strip()


def get(url, tries=2):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            err = e; time.sleep(2)
    raise err


def last_complete_month():
    t = date.today()
    y, m = (t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12)
    return y, m


def idx(y, m):
    return (y - START[0]) * 12 + (m - START[1])


def fred(series_id, start="2019-01-01", freq="m"):
    if FRED_KEY:  # official API: reliable from cloud runners. Free key: fredaccount.stlouisfed.org/apikeys
        url = ("https://api.stlouisfed.org/fred/series/observations?series_id=%s&api_key=%s&file_type=json"
               "&observation_start=%s" % (series_id, FRED_KEY, start))
        if freq == "m":
            url += "&frequency=m&aggregation_method=avg"
        out = {}
        for o in json.loads(get(url))["observations"]:
            if o["value"] not in (".", ""):
                out[(int(o["date"][:4]), int(o["date"][5:7]))] = float(o["value"])
        return out
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start}"
    if freq == "m":
        url += "&fq=Monthly&fam=avg"
    rows = list(csv.reader(io.StringIO(get(url))))
    out = {}
    for d, v in rows[1:]:
        if v not in (".", ""):
            out[(int(d[:4]), int(d[5:7]))] = float(v)
    return out


EIA_KEY = os.environ.get("EIA_API_KEY", "").strip()


def eia(spec):
    """EIA API v2 series averaged to months. spec: route, series, freq (weekly|monthly)."""
    if not EIA_KEY:
        raise RuntimeError("no EIA_API_KEY")
    url = ("https://api.eia.gov/v2/%s/data/?api_key=%s&frequency=%s&data[0]=value&facets[series][]=%s"
           "&start=%s&sort[0][column]=period&sort[0][direction]=asc&length=5000"
           % (spec["route"], EIA_KEY, spec["freq"], spec["series"], "2020-12-01" if spec["freq"] == "weekly" else "2020-12"))
    acc = {}
    try:
        hdr = {"User-Agent": "saturn-shepherd-refresh/1.0 (+https://github.com/hay-goods/saturn-shepherd)", "Accept": "application/json"}
        with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=30) as r:
            body = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise RuntimeError("EIA %s: %s" % (e.code, e.read()[:160].decode("utf-8", "replace")))
    for r in json.loads(body)["response"]["data"]:
        if r.get("value") in (None, ""):
            continue
        k = (int(r["period"][:4]), int(r["period"][5:7]))
        acc.setdefault(k, []).append(float(r["value"]))
    return {k: sum(v) / len(v) for k, v in acc.items()}


_WB = {}


def wb(col):
    """World Bank Commodity Price Data (Pink Sheet), monthly sheet, one commodity column (CC BY 4.0)."""
    import re, io as _io
    if "wb" not in _WB:
        page = get("https://www.worldbank.org/en/research/commodity-markets")
        m = re.search(r'href="([^"]*CMO-Historical-Data-Monthly\.xlsx)"', page)
        if not m:
            raise RuntimeError("Pink Sheet link not found on World Bank page")
        url = m.group(1)
        if url.startswith("//"):
            url = "https:" + url
        elif url.startswith("/"):
            url = "https://www.worldbank.org" + url
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            _WB["wb"] = r.read()
    import openpyxl
    wbk = openpyxl.load_workbook(_io.BytesIO(_WB["wb"]), read_only=True, data_only=True)
    ws = wbk["Monthly Prices"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = next(i for i, r in enumerate(rows) if any(isinstance(c, str) and c.strip() == col for c in r))
    ci = next(j for j, c in enumerate(rows[hdr]) if isinstance(c, str) and c.strip() == col)
    out = {}
    for r in rows[hdr + 1:]:
        k = r[0]
        if isinstance(k, str) and re.match(r"^\d{4}M\d{2}$", k.strip()) and isinstance(r[ci], (int, float)):
            y, mth = int(k[:4]), int(k[5:7])
            if y >= 2020:
                out[(y, mth)] = float(r[ci])
    return out


def noaa(kind):
    y, _ = last_complete_month()
    for path in (f"globe/tavg/{kind}/1/0/2019-{y}/data.csv", f"globe/{kind}/1/0/2019-{y}/data.csv"):
        try:
            txt = get("https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/global/time-series/" + path)
        except Exception:
            continue
        out = {}
        for line in txt.splitlines():
            p = line.split(",")
            if len(p) >= 2 and p[0].isdigit() and len(p[0]) == 6:
                out[(int(p[0][:4]), int(p[0][4:]))] = float(p[1])
        if out:
            return out
    raise RuntimeError("NOAA Climate at a Glance: no usable CSV")


def fred_last(series_id):
    """Date (YYYY-MM-DD) of the newest raw observation FRED has for a series, or None."""
    try:
        if FRED_KEY:
            url = ("https://api.stlouisfed.org/fred/series/observations?series_id=%s&api_key=%s&file_type=json"
                   "&sort_order=desc&limit=5" % (series_id, FRED_KEY))
            for o in json.loads(get(url))["observations"]:
                if o["value"] not in (".", ""):
                    return o["date"]
        else:
            rows = list(csv.reader(io.StringIO(get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s&cosd=%s" % (series_id, date.fromordinal(date.today().toordinal() - 400).isoformat())))))
            for d, v in reversed(rows[1:]):
                if v not in (".", ""):
                    return d
    except Exception:
        return None
    return None


def grid(d, n, nd=2):
    v = [None] * n
    for (y, m), x in d.items():
        i = idx(y, m)
        if 0 <= i < n:
            v[i] = round(x, nd)
    while v and v[-1] is None:
        v.pop()
    return v


def build(spec, n):
    if "noaa" in spec:
        return grid(noaa(spec["noaa"]), n)
    if "wb" in spec:
        return grid(wb(spec["wb"]), n)
    if "eia" in spec:
        return grid(eia(spec["eia"]), n, 0 if spec["eia"].get("nd") == 0 else 2)
    if spec.get("derived") == "spread":
        a, b = fred(spec["a"]), fred(spec["b"])
        return grid({k: a[k] - b[k] for k in a if k in b}, n)
    if spec.get("derived") == "yoy":
        s = fred(spec["fred"])
        return grid({(y, m): (x / s[(y - 1, m)] - 1) * 100 for (y, m), x in s.items() if (y - 1, m) in s}, n)
    if spec.get("derived") == "diff":
        s = fred(spec["fred"])
        prev = lambda y, m: (y, m - 1) if m > 1 else (y - 1, 12)
        return grid({k: x - s[prev(*k)] for k, x in s.items() if prev(*k) in s}, n, 0)
    if spec.get("derived") == "qyoy":  # quarterly real GDP, YoY % at the quarter's first month
        s = fred(spec["fred"], freq="q")
        return grid({(y, m): (x / s[(y - 1, m)] - 1) * 100 for (y, m), x in s.items() if (y - 1, m) in s}, n)
    nd = 3 if spec["fred"].startswith("APU") else 4 if spec["fred"].startswith("EX") else 2
    return grid(fred(spec["fred"]), n, nd)


def main():
    path = os.path.join(ROOT, "terminal", "series.json")
    series = json.load(open(path))
    specs = json.load(open(os.path.join(ROOT, "pipeline", "sources.json")))
    n = idx(*last_complete_month()) + 1
    stale, changed = [], 0
    asof_path = os.path.join(ROOT, "terminal", "asof.json")
    asof = json.load(open(asof_path)) if os.path.exists(asof_path) else {}
    t0 = time.time()
    consecutive_net = 0
    for s in series:
        if consecutive_net >= 3 and "noaa" not in specs.get(s["id"], {}) and "eia" not in specs.get(s["id"], {}) and "wb" not in specs.get(s["id"], {}):
            stale.append({"id": s["id"], "why": "skipped: 3 network failures in a row (FRED unreachable from this runner? add FRED_API_KEY secret)"}); continue
        if time.time() - t0 > 600:
            stale.append({"id": s["id"], "why": "time budget (10 min) exhausted"}); continue
        spec = specs.get(s["id"])
        # Per-tracker cadence set by the review board: "refresh": "weekly" (Sundays) or "monthly" (the 16th), UTC.
        slow = (spec or {}).get("refresh")
        if slow == "weekly" and date.today().weekday() != 6 or slow == "monthly" and date.today().day != 16:
            continue
        if not spec:
            stale.append({"id": s["id"], "why": "no fetch spec"}); continue
        try:
            v = build(spec, n)
            if len([x for x in v if x is not None]) < (12 if spec.get("derived") == "qyoy" else 24):
                raise RuntimeError(f"only {len(v)} months returned")
            if v != s["v"]:
                changed += 1
            s["v"] = v
            consecutive_net = 0
            ds = [fred_last(spec[k]) for k in ("fred", "a", "b") if spec.get(k)]
            if ds and all(ds):
                asof[s["id"]] = min(ds)  # a derived series is only as fresh as its oldest input
        except Exception as e:
            if "noaa" not in spec and ("timed out" in str(e) or "URLError" in repr(e) or "HTTP Error 5" in str(e) or "HTTP Error 429" in str(e)):
                consecutive_net += 1
            stale.append({"id": s["id"], "why": str(e)[:200]})
        print(f"{'ok   ' if not stale or stale[-1]['id'] != s['id'] else 'STALE'} {s['id']} {time.time() - t0:.0f}s", flush=True)
        time.sleep(0.3)
    json.dump(series, open(path, "w"), separators=(",", ":"))
    json.dump(asof, open(asof_path, "w"), indent=0, sort_keys=True)
    json.dump({"checked": date.today().isoformat(), "stale": stale},
              open(os.path.join(ROOT, "pipeline", "stale.json"), "w"), indent=1)
    print(f"{len(series)} series, {changed} changed, {len(stale)} stale")
    for x in stale:
        print("STALE", x["id"], x["why"])


if __name__ == "__main__":
    main()
