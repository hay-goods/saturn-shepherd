# Saturn Shepherd

*What strays from orbit.*

Hindsight trackers: every series is judged against what it looked like before (seasonal and rolling 36-month baselines), so each one reads STATUS QUO, UNUSUAL or ALARMING with a number behind it.

- `terminal/`: page template and the data snapshot (`series.json`, monthly from 2021-01)
- `pipeline/`: `fetch.py` refreshes every series from FRED and NOAA (`sources.json` maps ids), `build.py` writes the page
- `team/`: the agent team (roles, backlog, sightings, registry, review board, tools). Start at `team/README.md`
- `.github/workflows/refresh.yml`: daily refresh at 2:47 AM Pacific, verdicts, monthly track record, Sunday board packet, publish to GitHub Pages

Run locally: `python pipeline/fetch.py && python team/tools/verdict.py terminal/series.json team/data/registry.csv && python pipeline/build.py`, then open `site/index.html`.
