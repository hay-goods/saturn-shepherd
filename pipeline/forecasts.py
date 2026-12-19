"""Pull published forecasts for the Prometheus tab into terminal/forecasts.json.

Sources: FRED (Fed Summary of Economic Projections), IMF DataMapper (World Economic
Outlook), EIA API v2 (Short-Term Energy Outlook, needs EIA_API_KEY), Kalshi public
market data (Fed decision odds). Each source is independent: a failure keeps the
previous values for that card and is listed under "_stale". Keys are card titles in
the template's FORECASTS array; values are partial overrides merged onto the card.
"""
import json, os, datetime as dt, urllib.request, urllib.parse

OUT = os.path.join(os.path.dirname(__file__), "..", "terminal", "forecasts.json")
UA = {"User-Agent": "saturn-shepherd-refresh/1.0 (+https://github.com/hay-goods/saturn-shepherd)", "Accept": "application/json"}
FRED = os.environ.get("FRED_API_KEY", "").strip()
EIA = os.environ.get("EIA_API_KEY", "").strip()
TODAY = dt.date.today()
PULLED = TODAY.strftime("%-d %b %Y")


def get(url, tries=2):
    last = None
    for _ in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25))
        except Exception as e:
            last = e
    raise last


def fred(sid, extra=""):
    q = urllib.parse.urlencode({"series_id": sid, "api_key": FRED, "file_type": "json"})
    obs = get(f"https://api.stlouisfed.org/fred/series/observations?{q}{extra}")["observations"]
    return [(o["date"], float(o["value"])) for o in obs if o["value"] not in (".", "")]


def fred_updated(sid):
    q = urllib.parse.urlencode({"series_id": sid, "api_key": FRED, "file_type": "json"})
    return get(f"https://api.stlouisfed.org/fred/series?{q}")["seriess"][0]["last_updated"][:10]


# card title -> (median, range high, range low, long-run median, unit label, note)
SEP = {
    "Fed funds rate": ("FEDTARMD", "FEDTARRH", "FEDTARRL", "FEDTARMDLR"),
    "US inflation (PCE)": ("PCECTPIMD", "PCECTPIRH", "PCECTPIRL", "PCECTPIMDLR"),
    "US growth": ("GDPC1MD", "GDPC1RH", "GDPC1RL", "GDPC1MDLR"),
    "US unemployment": ("UNRATEMD", "UNRATERH", "UNRATERL", "UNRATEMDLR"),
}


def sep_card(ids):
    med, hi, lo, lr = ids
    upd = fred_updated(med)
    y0 = int(upd[:4])
    m, h, l = dict(fred(med)), dict(fred(hi)), dict(fred(lo))
    years = sorted(d for d in m if int(d[:4]) >= y0)[:3]
    if not years:
        raise ValueError("no SEP years")
    pts = [[d[:4], m[d], h.get(d, m[d]), l.get(d, m[d])] for d in years]
    # pts are [label, median, low, high]
    pts = [[d[:4], m[d], l.get(d, m[d]), h.get(d, m[d])] for d in years]
    try:
        v = fred(lr)[-1][1]
        pts.append(["Long run", v, v, v])
    except Exception:
        pass
    asof = dt.date.fromisoformat(upd).strftime("%-d %b %Y")
    return {"pts": pts, "asof": asof,
            "line": "Median across Fed officials; bars span the full range of their projections. Pulled automatically from FRED."}


def imf_world():
    d = get("https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH/WEOWORLD")["values"]["NGDP_RPCH"]["WEOWORLD"]
    y0 = TODAY.year
    pts = [[str(y), round(d[str(y)], 1), round(d[str(y)], 1), round(d[str(y)], 1)] for y in (y0, y0 + 1) if str(y) in d]
    if not pts:
        raise ValueError("no IMF years")
    out = {"pts": pts, "asof": "latest WEO, pulled " + PULLED,
           "line": "IMF World Economic Outlook, pulled automatically from the IMF DataMapper. No range is published."}
    try:
        p = get("https://www.imf.org/external/datamapper/api/v1/PCPIPCH/WEOWORLD")["values"]["PCPIPCH"]["WEOWORLD"]
        out["line"] = "Global inflation " + ", ".join(f"{p[str(y)]:.1f}% in {y}" for y in (y0, y0 + 1) if str(y) in p) + ". " + out["line"]
    except Exception:
        pass
    return out


def eia_card(sid, label):
    q = urllib.parse.urlencode({"api_key": EIA, "frequency": "annual", "data[0]": "value",
                                "facets[seriesId][]": sid, "start": str(TODAY.year), "sort[0][column]": "period",
                                "sort[0][direction]": "asc", "length": "4"})
    rows = get("https://api.eia.gov/v2/steo/data/?" + q)["response"]["data"]
    pts = [[f"{r['period']} avg", round(float(r["value"]), 2), round(float(r["value"]), 2), round(float(r["value"]), 2)] for r in rows][:3]
    if not pts:
        raise ValueError("no EIA rows")
    return {"pts": pts, "asof": "latest STEO, pulled " + PULLED,
            "line": f"EIA Short-Term Energy Outlook ({label}), pulled automatically. No range is published."}


def kalshi_hike():
    """Chance of a hike at the next Fed meeting, from Kalshi's public market data (best effort)."""
    ev = get("https://api.elections.kalshi.com/trade-api/v2/events?series_ticker=KXFEDDECISION&status=open&with_nested_markets=true")["events"]
    ev = [e for e in ev if e.get("markets")]
    ev.sort(key=lambda e: min(m.get("close_time", "9") for m in e["markets"]))
    e = ev[0]
    def price(m):
        for k in ("last_price_dollars", "yes_bid_dollars", "last_price", "yes_bid"):
            v = m.get(k)
            if v not in (None, "", 0, "0", "0.0000"):
                v = float(v)
                return v if k.endswith("dollars") else v / 100
        return None
    print("kalshi market keys:", sorted(e["markets"][0].keys())[:40])
    print("kalshi markets:", [(m["ticker"], price(m)) for m in e["markets"]])
    hike, found = 0.0, 0
    for m in e["markets"]:
        suf = m["ticker"].rsplit("-", 1)[-1]
        if suf.startswith("H") and suf[1:].isdigit() and int(suf[1:]) > 0 and price(m) is not None:
            hike += price(m)
            found += 1
    if not found:
        raise ValueError("no priced hike markets")
    return {"pct": round(hike * 100), "event": e.get("title", e["event_ticker"]), "asof": PULLED}


old = {}
try:
    old = json.load(open(OUT))
except Exception:
    pass
new, stale, notes = dict(old), [], []
new.pop("_stale", None)


def run(key, fn):
    try:
        new[key] = fn()
        notes.append(f"ok    {key}")
    except Exception as e:
        stale.append(key)
        notes.append(f"STALE {key}: {type(e).__name__} {e}")


if FRED:
    for title, ids in SEP.items():
        run(title, lambda ids=ids: sep_card(ids))
else:
    notes.append("skip  SEP (no FRED_API_KEY)")
run("World growth", imf_world)
if EIA:
    run("Brent crude oil", lambda: eia_card("BREPUUS", "Brent"))
    run("Henry Hub natural gas", lambda: eia_card("NGHHUUS", "Henry Hub"))
else:
    notes.append("skip  EIA (no EIA_API_KEY)")
run("_kalshi", kalshi_hike)
if "_kalshi" in new and "Fed funds rate" in new and "_kalshi" not in stale:
    k = new["_kalshi"]
    base = new["Fed funds rate"]["line"].split(" Kalshi")[0]
    new["Fed funds rate"]["line"] = f"{base} Kalshi traders put a hike at the next meeting at {k['pct']}% ({k['asof']})."

new["_stale"] = stale
json.dump(new, open(OUT, "w"), indent=1, sort_keys=True)
print("\n".join(notes))
