# What the team may change on its own

Hayden does not want to be the bottleneck. Scheduled runs apply routine changes and push them to main, record each in CHANGELOG.md as its own small commit, and end with a summary. Anything here marked HOLD waits in PROPOSALS.md.

APPLY (revert later if wanted):
- Add a tracker that passes promote.py: fact check PASS, official or specialist source, 36+ periods, not core, and available through a source the pipeline already uses (FRED with the existing key, NOAA). Steps: add its id to pipeline/sources.json, append a series entry to terminal/series.json (fetch.py fills values), add its id to one page in the PAGE map in terminal/template.html, run the verdict and build, check pipeline/stale.json.
- Slow a calm tracker's refresh: set "refresh": "weekly" or "monthly" in pipeline/sources.json (never for core monitors, never below weekly for daily series that are core).
- Backlog moves: promote, verify, archive, notes, sightings, hypotheses.
- Copy, labelling, link and wiring fixes in terminal/template.html and team/ docs, plus CX, psychologist and economist suggestions that don't change page structure.
- Speed a heating-up tracker back to daily.

HOLD for Hayden (PROPOSALS.md):
- Retiring or sunsetting any tracker.
- Adding, removing or renaming a page.
- A new source that needs a key, an account, or money; or licence terms that restrict reuse.
- Anything touching core monitors (the markets and macro set).
- Changes to the schedule, the repo's visibility, the site name, or this file.
- Rewriting git history or force-pushing.

After any change that touches terminal/ or pipeline/, confirm the next Actions build succeeds (gh api repos/hay-goods/saturn-shepherd/actions/runs). If it fails, revert your commit and put the failure in the summary.

How Hayden hears about it: each Saturday sweep and board meeting ends by opening a GitHub issue assigned to hay-goods (GitHub emails assignees; plain pushes send nothing) with Changed, Held for you and Needs attention. He approves a held item by commenting "approve <item>" and declines with "reject <item>" or "later". The next run reads those comments from hay-goods only and acts on them.
