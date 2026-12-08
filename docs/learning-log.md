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