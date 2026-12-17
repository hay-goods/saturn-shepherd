# Saturn Shepherd: the agent team

Hindsight first: every tracker is judged against what it looked like before, so we can say "status quo" or "alarming" with a number behind it. Data first: a one-off goes to the backlog, never straight onto the terminal.

## The team (agents/)

| Role | File | Job | Writes to |
|---|---|---|---|
| News Hound | news-hound.md | Sweeps official bulletins, wires, specialist press | signals, new backlog rows |
| Intern Scouts (pool) | intern-scout.md | One narrow beat each: regions, niche feeds, social media | signals, new backlog rows (max 5/run) |
| Idea Pitcher | idea-pitcher.md | Turns sightings into measurable pitches: series, baseline, confounder | backlog fields |
| Conspiracy Theorist | conspiracy-theorist.md | Wild cross-tracker links, written as falsifiable tests | backlog, status=speculative only |
| Reddit Scout | reddit-scout.md | Hot, rising, controversial and new posts across a subreddit beat per page; mines subreddits for new categories | signals, backlog (leads only) |
| Fact Checker | fact-checker.md | Traces every claim to a primary source; gate for everything | fact_check = PASS / FAIL / NEEDS-DATA |
| Project Manager | project-manager.md | Picks the next 1-2 builds; weekly backlog review; monthly registry review | status changes, runs/ plans |
| FDE | fde.md | Pipelines: endpoint, 5-year pull, verdict, registry row | pipelines/, terminal/series.json, registry |
| Psychologist | psychologist.md | What catches the eye and what people latch onto even when nothing is there; salience and scale traps | runs/psych-*.md |
| Economist | economist.md | What is typical: trend vs shock, base effects, shared drivers, nominal vs real | runs/econ-*.md, board votes |
| CX Designer | cx-designer.md | Walks the page as a new and a daily visitor; suggests grouping, naming and flow | runs/cx-*.md, hands top 3 to full-stack dev |
| Full-Stack Developer | full-stack-dev.md | The terminal page: verdict badges, backlog view, My stack | terminal/template.html, site/index.html |

The files use the Claude Code subagent format, so they also work if copied into `~/.claude/agents/` on your machine.

## Flow

```
interns + news hound + reddit scout ──> signals.csv ──> backlog.csv (status=backlog)
                                            │
       idea pitcher fills series/baseline ──┤
       conspiracy theorist ──> status=speculative (quarantined)
                                            │
                         fact checker: PASS / FAIL / NEEDS-DATA
                                            │
       weekly review (PM runs tools/promote.py) ──> promoted | verifying | hold | archived
                                            │
       FDE builds pipeline ──> series.json ──> tools/verdict.py ──> registry.csv (live)
                                            │
       full-stack dev rebuilds the terminal page with verdicts
```

## Data (data/)

- `signals.csv`: every sighting, one row each, with URL, source tier and domain. Attention is counted from here.
- `backlog.csv`: every candidate. Statuses: backlog, verifying, speculative, promoted, live, archived.
- `registry.csv`: every live tracker with its latest hindsight verdict.

Plain CSV so it opens in SAS, R or a spreadsheet. Move to DuckDB/SQLite past ~5,000 rows.

## Promotion rule (tools/promote.py)

PROMOTE needs all three: fact_check = PASS; a series from an official or specialist source with 36+ periods; and attention that isn't a one-off (3+ sightings from 2+ domains in 30 days, or an official alert plus one independent domain). No sighting in 90 days means ARCHIVE. Speculative items never promote without a PASS.

Same rule in SQL:

```sql
select b.item_id, b.title,
       count(s.url)               as sightings_30d,
       count(distinct s.domain)   as domains_30d,
       case when b.fact_check = 'PASS'
             and b.source_tier in ('official','specialist')
             and b.history_months >= 36
             and count(distinct s.domain) >= 2
             and (count(s.url) >= 3 or max(case when s.source_tier='official' then 1 else 0 end) = 1)
            then 'PROMOTE' else 'HOLD' end as call
from backlog b
left join signals s
  on s.item_id = b.item_id and s.seen_on >= current_date - 30
where b.status in ('backlog','verifying','speculative')
group by b.item_id, b.title, b.fact_check, b.source_tier, b.history_months;
```

## Hindsight verdict (tools/verdict.py)

Two baselines, and the verdict uses the more conservative one, so both must agree:
- seasonal z: latest vs the same calendar month in up to 5 prior years
- rolling z: latest vs the 36 months before it

Bands: |z| < 1 STATUS QUO, 1-2 UNUSUAL, 2+ ALARMING. ALARMING also needs persistence (prior month 1.5+ on the same side) or an all-time record; otherwise it is capped at UNUSUAL and flagged "one-off?". If the two baselines disagree on direction, the score is 0. Known limit: a steady trend (chip output) can read ALARMING; the PM asks "trend or shock?" for every ALARMING row. Event series such as outbreaks are compared against past events instead.

## Hosting tiers: reference first, compute only what we combine

Every tracker sits on the cheapest tier that still answers "common or alarming?"

| Tier | What we host | What we store | Use when |
|---|---|---|---|
| LINK | A card with the verdict and a link to the source's own chart | Latest value + baseline mean/sd (a few numbers) | The publisher already charts it well (NOAA Climate at a Glance, Copernicus Climate Pulse, CDC FluView, WHO dashboards) |
| EMBED | The publisher's live chart in an iframe, plus our verdict badge | Same few numbers | FRED graphs and Our World in Data grapher charts, which both offer official embeds |
| PULL | Our own chart from the full series | The full series | Only when we stack or combine series (My stack, ridgeline, correlations), or no one else charts it |

Default is LINK or EMBED. The FDE moves something to PULL only when the board votes for a combined view. Embeds work on a normal website (GitHub Pages), not inside the Claude artifact, which blocks outside content.

## Review board

A periodic board of the team's roles (PM chairs; fact checker, FDE, full-stack dev, CX designer, psychologist, economist, news hound, idea pitcher, conspiracy theorist each get one vote; the fact checker can veto anything it can't verify). It meets on the packet from tools/board_packet.py and votes on:

1. Calming down: both baselines read |z| < 1 for 6+ months -> slow refresh one step (daily -> weekly -> monthly -> quarterly). 12+ months -> sunset to a LINK card. Core monitors are slowed, never sunset.
2. Heating up: |z| rising 3 months straight and now 1+ -> feature it, refresh more often, consider EMBED or PULL.
3. Co-moving pairs: cross-category pairs with |r| >= 0.6 on monthly changes over 24 months. Always labelled "co-moving, not causal"; the theorist may pitch a test, the fact checker rules on it.
4. Attention: backlog items with the most sightings -> vote to host a visual, and at which tier.

Minutes and votes go in runs/board-YYYY-MM-DD.md. A sunset tracker keeps its LINK card and can be revived by any board vote.

## Refresh and sources

- refresh-schedule.md: when data refreshes (Pacific time), the second hindsight pass, and stale-data flags.
- core-sources.md: the Bloomberg-terminal basics mapped to free feeds.
- tools/hindsight_review.py: grades past verdicts against what happened 3 months later (data/verdict_track_record.csv).

## Cadence (proposed; not switched on)

| Run | When | Who |
|---|---|---|
| Sweep | 3x daily | News Hound + 3 Intern Scouts (rotating beats) + Idea Pitcher + Conspiracy Theorist |
| Triage | daily | Fact Checker + Project Manager (day plan) |
| Build | daily, after triage | FDE + Full-Stack Developer on the PM's top 1-2 items |
| Backlog review | weekly | Project Manager runs promote.py |
| Registry review | monthly | Project Manager runs verdict.py, retires quiet trackers |

Each run writes a note to runs/YYYY-MM-DD-<run>.md.
