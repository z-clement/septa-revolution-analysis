# Open work

Unfinished items only, in the order to do them. Delete an item when it's
done; decisions go in `decisions.md`, not here.

## 1. M2: test SEPTA's frequent-service claim (start here)

M1 is complete (both outline checks ticked). Its code is on branch
`m1-feeds`; if `git branch --show-current` still says `m1-feeds` and it
isn't merged into `main`, ask the owner whether to review and merge before
opening an `m2-frequency` branch.

Owner decisions needed before code (see outline M2 and pitfalls; lay out
options, don't decide):
- Whether SEPTA's "1.1 million more people within a 10-minute walk of
  frequent service" covers Phase 1 or the full plan.
- Definition of frequent service: headway and hours.
- Population source: decisions.md says "Philly city data" without naming
  the dataset, year, or how counts reach H3 res-10 hexes (areal vs.
  dasymetric allocation).
- Walkshed method: network walksheds on OSM streets (one extract for both
  runs) vs. straight-line buffers, and the tool. The no-pandas rule
  (CLAUDE.md) narrows the options: e.g. r5py walk-only isochrones behind
  the same pandas boundary as M3, or a street graph built in DuckDB.
- Whether school trips count toward frequency (decisions.md includes them
  in the analysis generally).

Technical notes for M2:
- Reuse `diff.active_service_ids` for trips on the service date and
  `feeds.read_table(..., columns=[...])` for `stop_times` (2.1M bus rows).
- `db.connect()` gives DuckDB with spatial loaded. H3 is a DuckDB
  community extension: `INSTALL h3 FROM community; LOAD h3;`. Inside
  Claude's sandbox DuckDB can't download extensions (it can't parse the
  proxy URL): curl
  `http://community-extensions.duckdb.org/v2.0.1/linux_amd64/h3.duckdb_extension.gz`
  and use `db.install_from_file(path)` (spatial was installed that way).
- Inside the sandbox, matplotlib needs `MPLCONFIGDIR=$TMPDIR/mpl`.

## Loose ends

- decisions.md M1 dates lack the year (Aug 12 and Aug 26, 2026).
- SEPTA's Phase 1 graphic highlights some routes in red without a legend
  (see `docs/notes/m1-feed-exploration.md`); worth finding out what it
  means before publishing.
- Add `.github/dependabot.yml` for Actions and uv updates (owner wants it
  "later"); CI pins `astral-sh/setup-uv@v10.4.2` exactly.
