import os,json,urllib.request
k=os.environ["EIA_API_KEY"]
for r,kw in (("petroleum/move/wkly","crude"),("natural-gas/move/expc","liquef")):
    d=json.load(urllib.request.urlopen(f"https://api.eia.gov/v2/{r}/facet/series?api_key={k}",timeout=30))["response"]["facets"]
    print(r,len(d))
    for f in d:
        if kw in f["name"].lower() and "export" in f["name"].lower(): print("  ",f["id"],f["name"])
