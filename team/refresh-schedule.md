# Refresh schedule (Pacific time)

> Status: only the daily refresh (refresh.yml) is live. Everything else on this page, including the weekly-health and monthly-catchup jobs and all agent runs, is proposed and not switched on.

Two layers. Data refresh is plain code (no Claude usage) and runs on a schedule tied to when publishers actually release. Agent runs use Claude and are set by the cadence you choose.

## Layer 1: data refresh (GitHub Actions, free)

| Job | When (PT) | Pulls | Then |
|---|---|---|---|
| daily refresh (refresh.yml) | every day 2:47 AM | All FRED and NOAA series as monthly averages | verdict.py -> registry, rebuild and publish page; Sundays also board packet; 16th also track record |
| weekly-health | Fridays 3:13 PM | CDC FluView, NWSS wastewater, WHO/UKHSA outbreak counts | verdict.py on weekly series, rebuild |
| monthly-catchup | 16th of each month 4:23 AM | All monthly series (NOAA and Copernicus temps, CPI, PPI, Pink Sheet commodities, trade) after mid-month releases | verdict.py, then hindsight_review.py, append verdict history |

Every job commits the new series.json and registry.csv, so git history is the audit trail of every verdict we ever made.

## Layer 2: hindsight passes

1. Live verdict (every refresh): latest reading vs seasonal and rolling-36 baselines, conservative of the two.
2. Track record (monthly, tools/hindsight_review.py): replays each past month with no peeking and checks 3 months later whether the call HELD or REVERTED. Trackers whose alarms keep reverting are noisy; the PM widens their bands. Today's backtest on 32 trackers: ALARMING held 85 of 99 times, UNUSUAL 192 of 269. Caveat: trending series (chip output, beef) hold by construction, so the PM reads those as trend, not shock.

## Staleness guard

Each tracker carries an expected cadence. If its newest data point is older than 1.5x cadence plus the publisher's usual lag (monthly: 75 days, weekly: 14 days, daily: 5 days), the page shows a STALE badge and the PM's next plan lists it as a pipeline fix for the FDE.

## Review board

Twice a month, 1st and 3rd Sunday at 6:53 PM PT, it replaces the weekly backlog review on those Sundays. It runs board_packet.py and promote.py, votes, and writes minutes. Refresh cadence changes it votes take effect in the next data refresh.

## Layer 3: agent runs (live, set by Hayden Dec 17; Pacific time)

| Run | When | What it does |
|---|---|---|
| Saturday sweep | every Saturday 10:17 AM | One combined run: news hound, Reddit scout, interns, idea pitcher, conspiracy theorist, fact checker, project manager (weekly backlog review with promote.py). Writes sightings, backlog changes and the week's plan to team/. |
| Review board | 1st and 3rd Sunday 6:53 PM | Runs board_packet.py and promote.py, every role votes, decisions go in team/runs/board-DATE.md. Anything touching the page or cadence is proposed to Hayden, not applied. The task fires every Sunday and skips itself unless the date is 1-7 or 15-21. |

Not scheduled: daily triage, 3x-daily sweeps, and a monthly registry agent run. The registry is recomputed by the daily Actions job (verdicts) and judged by the board, so a separate monthly pass would repeat that work.

Manual triggers (only people with access to Hayden's accounts):
- Data refresh: GitHub repo > Actions > refresh-and-publish > Run workflow (needs repo write access).
- Sweep or board: the scheduled task's Run now option in Claude.
