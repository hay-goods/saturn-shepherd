# Proposals waiting for Hayden

Only things that are hard to undo or big land here: retiring a tracker, adding or removing a page, new data sources that need a key or cost money, anything touching core monitors. Each entry: date, proposal, why, who voted how, and what happens if nothing is decided (default: nothing changes). Hayden answers in the project chat; the next run clears resolved items.

## Open

- 2026-12-19. Add a CDC FluView fetcher so B002 (early US flu season) can go live. Why: it passed the fact check and the promote rule, but the pipeline only reads FRED, EIA, World Bank and NOAA Climate at a Glance. Recommend: approve; no key needed. If nothing is decided, nothing changes.
- 2026-12-19. Add a NOAA CPC ONI (El Nino index) fetcher for B003 and as the confounder for B010. Why: separates El Nino warming from trend. Recommend: approve; no key needed. If nothing is decided, nothing changes.
- 2026-12-19. ENTSO-E needs a free token for B043 (European power prices). Recommend: later; Ember data may avoid the token.
- 2026-12-26. Add an NSIDC Sea Ice Index (G02135) fetcher so B044 (Arctic sea ice) can go live. Why: it passed the fact check (NASA: March 2026 peak statistically tied with 2025 as the lowest in the satellite record, so call it "tied record low") and the promote rule, but NSIDC is not a source the pipeline reads. Recommend: approve; no key needed. If nothing is decided, nothing changes.
- 2026-12-26. Register for a free GIE AGSI+ API key so B047 (EU gas storage vs seasonal norm) can be tracked. Why: storage near 64% against an 83% five-year average is a clear baseline question, but AGSI needs an account and key, and its start year is unverified. Recommend: approve the free key; B047 then goes through the fact check. If nothing is decided, nothing changes.
