# Open work

Unfinished items only, in the order to do them. Delete an item when it's
done; decisions go in `decisions.md`, not here.

## 1. M1: check the route diff against SEPTA's Phase 1 list (start here)

- **Why:** owner's decision (decisions.md, M1) is that SEPTA's published
  Phase 1 list decides which of the 82 "changed" bus routes are Phase 1
  changes rather than routine fall schedule adjustments.
- **Source:** a graphic on https://www.septa.org/news/bus-network-phase-one/.
  SEPTA's pages render with JavaScript, so WebFetch returns nothing; the
  owner is saving the graphic into the repo. Ask the owner for its path
  if it isn't obvious (suggested: `data/raw/septa_phase1_changes_<date>.png`).
- **Done so far:** `src/septa_analysis/diff.py` writes
  `data/outputs/route_diff_pre_phase1_post_phase1.csv` (v202608091 on
  2026-08-12 vs v202608233 on 2026-08-26). Results: bus added 72, 76 plus
  26 school routes (400-series); removed 35, 47M, 62, 78, 80, 89, 106 plus
  `WTR_BUS` (construction shuttle, not Phase 1); route 45 gains 20 stops
  (Navy Yard); 82 bus routes "changed" (61 with stop changes, 21 trip
  counts only); rail: only WTR changed (bridge-work cut ending).
- **Next step:** read the graphic, encode the list (e.g. a small
  `config/phase1_changes.toml` of route_id -> change type), compare it with
  the CSV, and report matches and mismatches to the owner. Whether the
  diff output gains a `phase1` column is the owner's call; ask first.

## 2. M1: map of added, removed and changed routes

- Second M1 check in `docs/outline.md`. The owner sketches the layout
  first; Claude may write the code after that (CLAUDE.md).
- Needs route geometry from `shapes.txt` (via `trips.shape_id`) joined to
  the diff CSV. Read the CSV with `schema_overrides={"route_id":
  pl.String}`; inferred types break on `BLVDDIR`.

## 3. Close M1

- Owner ticks the two M1 checks in `docs/outline.md`, asks for a code
  review of branch `m1-feeds`, then merges it into `main`.

## 4. M2: test SEPTA's frequent-service claim

Owner decisions needed before code (see outline M2 and pitfalls):
- Whether SEPTA's "1.1 million more people within a 10-minute walk of
  frequent service" covers Phase 1 or the full plan.
- Definition of frequent service: headway and hours.
- Population source: decisions.md says "Philly city data" without naming
  the dataset, year, or how counts reach H3 res-10 hexes (areal vs.
  dasymetric allocation).
- Walkshed method: network buffers on OSM streets (one extract for both
  runs) vs. straight-line buffers.
- Whether school trips count toward frequency (decisions.md includes them
  in the analysis generally).

## Loose ends

- decisions.md M1 dates lack the year (Aug 12 and Aug 26, 2026).
- Add `.github/dependabot.yml` for Actions and uv updates (owner wants it
  "later"); CI pins `astral-sh/setup-uv@v10.4.2` exactly.
