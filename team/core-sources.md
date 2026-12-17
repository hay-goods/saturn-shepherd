# Core monitors: the Bloomberg-terminal basics, from free sources

The common, always-on screens a Bloomberg user opens first, mapped to free machine-readable feeds the FDE can pull. These are the "top of the page" trackers; the obscure ones live underneath.

| Bloomberg screen | What it shows | Free source (pullable) | Frequency | Key? |
|---|---|---|---|---|
| WEI | World equity indices | FRED (SP500, NASDAQCOM, NIKKEI225), Stooq CSV for others (^DAX, ^FTM, ^HSI) | daily | FRED: free key |
| WCRS / FXIP | Currencies | FRED (DTWEXBGS broad dollar, DEXUSEU, DEXJPUS, DEXCHUS), ECB Data Portal | daily | no (ECB) |
| GC / BTMM | US yield curve, money markets | US Treasury daily par yield curve (XML/CSV), FRED (DGS2, DGS10, SOFR, DFF) | daily | no |
| WB | World government bonds | FRED long-term rates (IRLTLT01 series, monthly), ECB yields | monthly / daily | no |
| WIRP | Fed rate expectations | CME FedWatch is web-only; proxy with 2-year minus fed funds spread (FRED) | daily | no |
| CMDTY / GLCO | Commodities | FRED / World Bank Pink Sheet (monthly), EIA API (daily oil, gas, weekly stocks) | daily / monthly | EIA: free key |
| VIX / MOVE | Volatility | FRED VIXCLS; MOVE has no free feed (skip) | daily | no |
| ECO | Economic release calendar | BLS, BEA and Census release schedules; FRED releases/dates API | scheduled | FRED key |
| ECST | Economic statistics by country | FRED, OECD Data Explorer API, IMF SDMX, World Bank API | monthly / quarterly | no |
| TOP / NI | Headlines | The news hound and interns (AP, Reuters, official bulletins) | continuous | n/a |

Notes
- FRED's API needs a free key (store it as a repo secret, never in a file). Its CSV download links (fredgraph.csv?id=...) work without one.
- Market series trend; the verdict's rolling-36 baseline and the hindsight review's "trend or shock?" question matter most here.
- This container blocks FRED, NOAA, USGS, GDELT and Wikimedia, so these pulls must run on GitHub Actions or your machine.
