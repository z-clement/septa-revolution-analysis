# SEPTA New Bus Network: Transit Access Before and After

Dec 8, 2026 · @z

## Summary

This project measures how SEPTA's New Bus Network changed what Philadelphians can reach by transit, and who gained or lost. It compares schedule data from before and after each rollout phase. Phase 1 launched August 23, 2026, and Phases 2 and 3 follow in 2027.

It is a learning project. The goal is a publishable analysis and a set of skills: transit routing, census data, equity analysis and writing for the public. Claude assists, but the analysis, its decisions and its writing are yours.

**Research questions**

1. **Reach:** How many jobs, grocery stores and hospitals can residents of each block group reach within 30, 45 and 60 minutes, before vs. after?
2. **Who gained and who lost:** How are changes distributed by income, race, households without a car, age 65+ and disability?
3. **When:** Do results differ between weekday peak, midday, late night and weekends?
4. **The claim:** Does SEPTA's schedule data support its estimate of 1.1 million more people within a 10-minute walk of frequent bus service?

## Learning contract

The who-writes-what table and the rules for working with Claude live in the repo-root `CLAUDE.md`, which Claude Code loads every session. Workflow: one branch per milestone, ask Claude for a code review before merging, and keep `docs/learning-log.md` with one entry per session.

## Background

The New Bus Network, formerly Bus Revolution, is SEPTA's first full bus network redesign. The board approved the FY2027 Annual Service Plan, including the first three phases, on May 28, 2026.

| Phase | Date | What changed |
| --- | --- | --- |
| 1 | August 23–24, 2026 | 2 new routes (72 Cheltenham Ave, 76), 13 routes with routing changes including Route 45 to the Navy Yard, 14 with frequency changes, 7 routes discontinued (SEPTA's Phase 1 graphic; see `config/phase_changes.toml`) |
| 2 | February 2027 (planned) | Not yet published in detail |
| 3 | June 2027 (planned) | Not yet published in detail |

SEPTA estimates 1.1 million more people will live within a 10-minute walk of frequent bus service. Check whether that figure covers Phase 1 alone or the full plan before testing it. SEPTA also published a Phase 1 30-day results summary; read it in Milestone 1 to see what the agency already reports.

Sources: [SEPTA New Bus Network](https://www.septa.org/bus) · [Board approval, May 28, 2026](https://www.septa.org/news/board-approves-asp/) · [Phase 1 launch, August 18, 2026](https://www.septa.org/news/bus-network-phase-one/) · [PhillyVoice on phase dates](https://www.phillyvoice.com/septa-new-bus-network-route-changes-revolution/)

## Data sources

Every input is public. Store raw downloads in `data/raw/` with the download date in the filename, and never edit them.

| Dataset | Used for | Where | Notes |
| --- | --- | --- | --- |
| SEPTA GTFS, versioned | Before and after schedules | [septadev/GTFS releases](https://github.com/septadev/GTFS/releases) | Each zip holds separate bus/trolley/subway and Regional Rail feeds; use both |
| SEPTA GTFS archive | Backup copies of feed versions | [Transitland bus feed](https://www.transit.land/feeds/f-dr4-septa~bus) | Check the start and end dates of each version |
| OpenStreetMap extract | Walking network for routing | Geofabrik Pennsylvania extract, clipped to the region | Use one extract for both before and after runs |
| LEHD LODES (WAC) | Jobs by census block | US Census Bureau LEHD | Lags 2–3 years; note the year |
| ACS 5-year estimates | Population and demographics by block group | Census API | Carry margins of error through |
| Grocery stores, hospitals | Destinations | OSM tags or OpenDataPhilly | Document what counts as a grocery store |
| Census block group boundaries | Origins and maps | TIGER/Line | Use population-weighted centroids |

## Repo structure and tooling

This is a separate repo from septa-detours, and its tooling is chosen fresh: add each dependency when a milestone needs it.

```
septa-revolution-analysis/
  CLAUDE.md              # learning contract for Claude Code
  README.md
  docs/
    outline.md           # this plan
    learning-log.md      # your notes, one entry per session
    decisions.md         # each method choice and why
    methods.md           # becomes the published methods page
  data/
    raw/                 # untouched downloads (gitignored)
    interim/             # cleaned inputs (gitignored)
    outputs/             # published results (committed, small)
  src/septa_analysis/
    feeds.py             # download and pick GTFS versions
    diff.py              # what changed between two feeds
    frequency.py         # frequent-service stops and walksheds
    access.py            # r5py travel times and reach counts
    equity.py            # ACS joins and group-weighted change
  notebooks/             # exploration only; logic moves to src/
  tests/
  site/                  # MapLibre story map, no build step
```

- **Python 3.13 with uv**, pytest, ruff.
- **geopandas and DuckDB** (spatial extension) for joins and aggregation.
- **r5py** for routing. It needs a Java JDK (version 21); install that first and test with a tiny run.
- **Census API key** (free) for ACS downloads.
- **MapLibre GL JS** for the story map, reusing what you learned on detours.
- If you want code shared with detours (GTFS loading, map styles), extract a small package later rather than copying.

## Milestones

Each milestone ends in something you can show. Tick the checks when they pass.

### M0. Set up the repo

- **You:** create the repo, fill in `docs/decisions.md` with the first three decisions (below), write the first learning-log entry.
- **Claude:** may write the scaffolding, pyproject, ruff and pytest config, and CI.
- **Skills:** project setup, writing down decisions.

* [x] Repo builds and an empty test passes in CI

### M1. Get the feeds and see what changed

- **You:** pick the last feed version valid before August 23, 2026 and the first after it. Write `diff.py` to list routes added, removed and changed, and trips per route per weekday.
- **Claude:** explains GTFS calendar tables and service IDs, reviews the diff code.
- **Skills:** GTFS internals, writing testable data code.

* [x] A table of every changed route that matches SEPTA's list of Phase 1 changes
* [x] A map of added, removed and changed routes

### M2. Test SEPTA's frequent-service claim

- **You:** define frequent service (e.g., every 15 minutes or better, 6am–7pm weekdays), find qualifying stops in each feed, build 10-minute walksheds on the street network, and count the population inside.
- **Claude:** explains network buffers vs. straight-line buffers, reviews your population allocation.
- **Skills:** headway analysis, network walksheds, areal interpolation.

* [ ] Population near frequent service, before and after, with your definition stated
* [ ] A one-paragraph comparison with SEPTA's figure

### M3. Build the accessibility engine

- **You:** get r5py running on a small area first, then the full region. Compute block-group-to-block travel times for weekday 7–9am, median across departure minutes, and count jobs reachable within 30, 45 and 60 minutes.
- **Claude:** explains r5py setup, departure windows and runtime tradeoffs; helps debug Java issues.
- **Skills:** transit routing, cumulative opportunity measures.

* [ ] Block groups Phase 1 did not touch show near-zero change
* [ ] A before/after/difference map of jobs reachable in 45 minutes

### M4. Who gained and who lost

- **You:** join ACS data, compute population-weighted change for each group, map the biggest gains and losses, and write the first draft of findings.
- **Claude:** explains weighting and margins of error, fact-checks every number in your draft against the outputs.
- **Skills:** equity metrics, honest uncertainty.

* [ ] A table of change in reach by group, with margins of error
* [ ] A 500-word findings draft written by you

### M5. Add destinations and time windows

- **You:** add grocery stores and hospitals, plus midday, late night and Saturday windows.
- **Claude:** reviews that the pipeline still runs end to end from one command.

* [ ] One command rebuilds every output from raw data

### M6. Publish

- **You:** write the story, choose the maps, write the methods page.
- **Claude:** helps with MapLibre code after you sketch the layout, reviews accessibility of the page.

* [ ] Story map live, data downloadable, methods page public

### M7. Rerun after Phases 2 and 3

- **You:** add each new feed, rerun, and write a short update. Phase 2 is planned for February 2027 and Phase 3 for June 2027.

* [ ] Update published after Phase 2
* [ ] Update published after Phase 3

## Method notes and pitfalls

Most errors in before/after transit studies come from comparing things that differ in more ways than the one being studied.

- **Change one thing only.** Use the same street network, destinations and population for both runs. Only the GTFS feed differs.
- **Pick ordinary days.** Choose a regular Tuesday or Wednesday that both feeds cover, with no holiday or special service. Check `calendar_dates.txt` for exceptions.
- **Separate the redesign from other changes.** Use the feed diff to confirm what changed. If rail or trolley schedules also changed between feeds, report it or hold those constant.
- **Avoid lucky timing.** Use the median travel time across every departure minute in the window, not a single departure.
- **Mind the edges.** Route over the whole five-county region even if you report only the city, so trips that leave the city aren't cut off.
- **Use the control.** Areas Phase 1 didn't touch should barely change. If they do, look for a bug before reporting anything.
- **Schedules aren't service.** GTFS shows planned trips, not buses that showed up. Say so, and treat reliability as a possible later study.
- **Report uncertainty.** ACS block-group estimates have large margins of error. LODES jobs data lags by several years. State both.
- **Describe, don't overclaim.** You can show how scheduled access changed. Ridership or outcomes need other data.

## Publishing and attribution

The finished piece is a story map with downloadable data and a methods page, updated after each phase.

- **Story map:** before/after maps with a slider, a neighborhood lookup, a section on who gained and lost, and a section on SEPTA's claim. Host on GitHub Pages like detours.
- **Data:** block-group results as CSV and GeoJSON, with a data dictionary.
- **Methods page:** built from `docs/methods.md` and `docs/decisions.md`.
- **Licenses:** MIT for code. Outputs derived from OpenStreetMap carry ODbL attribution; Census and LODES data are public domain.
- **Where to share:** OpenDataPhilly showcase, local transit advocates and newsrooms, and a write-up for your portfolio.

**Attribution statement** (draft, edit to fit what actually happened):

> Analysis, method decisions and writing by \[your name\]. Built with Claude Code as a coding tutor and reviewer; Claude wrote project scaffolding and boilerplate, and commits it wrote are marked in the history.

Your learning log and decisions file are the evidence behind that statement. Keep them current.

## Decisions you own

Make these yourself and record the reasoning in `docs/decisions.md`. The first three are due in M0.

- [ ] Repo name (working name: phl-transit-reach)
- [ ] Study area: Philadelphia only for reporting, routed over the five-county region
- [ ] Unit of analysis: block groups, or a hexagon grid
- [ ] Definition of frequent service: headway and hours
- [ ] Time windows and travel-time cutoffs
- [ ] Destination types and how each is defined
- [ ] Which demographic groups to report, and how to handle small samples
- [ ] Where and how to publish
