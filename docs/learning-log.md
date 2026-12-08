# Learning log

One entry per session, newest first. A few lines per heading is plenty;
skip a heading if nothing fits. Decisions go in full in `decisions.md`;
here, just name them and link.

<!--
Copy this block to the top of the entries for each new session:

### YYYY-MM-DD · M#: short title

- **Did:**
- **Learned:**
- **Confused by:**
- **Decided:** (see decisions.md#...)
- **Next:**
-->

## Entries
### 2026-12-08 · M0: project start

- **Did:** Setup decisions on aggregation areas and study areas.
- **Learned:** ACS demographics stop at block groups, so a finer unit gives finer travel times but not finer demographics.
- **Confused by:** Decisions between what goes to the block group level and what stays at hex level.
- **Decided:** Routing should use H3 hexes at res 10 for fine-grain travel times. Other information will use census block groups to get demographic information for equity studies.
- **Next:** Finishing project scaffold and wrangling data.

### 2026-12-08 · M1: data exploration

- **Did:** downloaded gtfs feeds from before and after Phase 1 change. Made decisions about what service days to use, and wrote code to extract the route information from the zipped files.
- **Learned:** Service days are important to control variations between gtfs extracts.
- **Confused by:** Best approach to reading & ingesting GTFS feeds in all cases (understand this implementation).
- **Decided:** Aug 12 2026 and Aug 26 2026 will be the comparison days. The stack will use `polars` and `duckdb`, avoiding `pandas` until it's necessary for routing.
- **Next:** Track M1 route changes that are planned in Phase 1 vs regular scheduling changes. Start M2.