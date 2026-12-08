"""Compare two feed versions: what changed between them.

Responsibility: given two feeds and a service date for each, report every
route active on either date, with its trips and stops served that day, and
classify it as added, removed, changed or unchanged. If
config/phase_changes.toml lists SEPTA's published changes for the after
feed, tag each listed route and check the diff agrees. Results are written
to data/outputs/ so published numbers trace to a file.

Run: uv run python -m septa_analysis.diff [before_label] [after_label]

Inputs come from feeds.py; this module does not read zips itself.
"""

import sys
import tomllib
from datetime import date
from pathlib import Path

import polars as pl

from septa_analysis import feeds, paths

WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)

# route_id renames between feed versions (old -> new), so a renamed route is
# compared with itself instead of showing as removed plus added.
# Source: SEPTA release notes for v202608232 ("Mann Loop has changed to MANN").
ROUTE_RENAMES = {"MANNLP": "MANN"}

# SEPTA numbers its school-trip routes 400-499 (see
# docs/notes/m1-feed-exploration.md). Matched on route_short_name.
SCHOOL_ROUTE_PATTERN = r"^4\d\d$"


def active_service_ids(
    calendar: pl.DataFrame | None, calendar_dates: pl.DataFrame | None, day: date
) -> set[str]:
    """Service IDs running on `day`, by the GTFS calendar rule.

    (Regular pattern from calendar.txt, minus removals on that date, plus
    additions on that date.) Either table may be None: some feeds use only
    one of them.
    """
    ymd = day.strftime("%Y%m%d")  # GTFS dates are YYYYMMDD strings
    regular: set[str] = set()
    if calendar is not None:
        # YYYYMMDD strings sort in date order, so string comparison is safe.
        regular = set(
            calendar.filter(
                (pl.col("start_date") <= ymd)
                & (pl.col("end_date") >= ymd)
                & (pl.col(WEEKDAYS[day.weekday()]) == "1")
            )["service_id"].to_list()
        )
    added: set[str] = set()
    removed: set[str] = set()
    if calendar_dates is not None:
        on_day = calendar_dates.filter(pl.col("date") == ymd)
        added = set(on_day.filter(pl.col("exception_type") == "1")["service_id"])
        removed = set(on_day.filter(pl.col("exception_type") == "2")["service_id"])
    return (regular - removed) | added


def read_optional(feed: feeds.Feed, mode: feeds.Mode, table: str, **kw):
    """feeds.read_table, or None if the feed lacks that table."""
    try:
        return feeds.read_table(feed, mode, table, **kw)
    except FileNotFoundError:
        return None


def route_summary(
    feed: feeds.Feed,
    day: date | None = None,
    raw_dir: Path = paths.RAW,
    interim_dir: Path = paths.INTERIM,
) -> pl.DataFrame:
    """One row per (mode, route_id) active on `day`.

    Columns: mode, route_id, route_short_name, route_long_name, route_type,
    is_school, trips (count that day), stops (list of stop_ids served).
    Routes listed in routes.txt but with no trips that day are left out,
    which is how discontinued-but-retained routes drop away.
    """
    day = day or feed.service_date
    if day is None:
        raise ValueError(f"Feed {feed.label} has no service_date set")
    kw = {"raw_dir": raw_dir, "interim_dir": interim_dir}

    frames = []
    for mode in feeds.MODES:
        sids = active_service_ids(
            read_optional(feed, mode, "calendar", **kw),
            read_optional(feed, mode, "calendar_dates", **kw),
            day,
        )
        trips = feeds.read_table(
            feed, mode, "trips", columns=["route_id", "service_id", "trip_id"], **kw
        ).filter(pl.col("service_id").is_in(list(sids)))
        stop_times = feeds.read_table(
            feed, mode, "stop_times", columns=["trip_id", "stop_id"], **kw
        )
        routes = feeds.read_table(
            feed,
            mode,
            "routes",
            columns=["route_id", "route_short_name", "route_long_name", "route_type"],
            **kw,
        )

        trip_counts = trips.group_by("route_id").agg(pl.len().alias("trips"))
        stops = (
            stop_times.join(trips.select("trip_id", "route_id"), on="trip_id")
            .group_by("route_id")
            .agg(pl.col("stop_id").unique().sort().alias("stops"))
        )
        frames.append(
            trip_counts.join(stops, on="route_id", how="left")
            .join(routes, on="route_id", how="left")
            .with_columns(pl.lit(mode).alias("mode"))
        )

    return (
        pl.concat(frames)
        .with_columns(
            pl.col("route_id").replace(ROUTE_RENAMES),
            pl.col("route_short_name")
            .str.contains(SCHOOL_ROUTE_PATTERN)
            .fill_null(False)
            .alias("is_school"),
        )
        .select(
            "mode",
            "route_id",
            "route_short_name",
            "route_long_name",
            "route_type",
            "is_school",
            "trips",
            "stops",
        )
        .sort("mode", "route_id")
    )


def compare(before: pl.DataFrame, after: pl.DataFrame) -> pl.DataFrame:
    """Join two route summaries and classify each route.

    status: "added" (only after), "removed" (only before), "changed" (trip
    count or stops served differ), "unchanged". Names and route_type come
    from the after feed when the route exists there.
    """
    keys = ["mode", "route_id"]
    info = ["route_short_name", "route_long_name", "route_type", "is_school"]
    joined = before.join(
        after, on=keys, how="full", coalesce=True, suffix="_after"
    ).rename({c: f"{c}_before" for c in [*info, "trips", "stops"]})

    empty = pl.lit([], dtype=pl.List(pl.String))
    stops_b = pl.col("stops_before").fill_null(empty)
    stops_a = pl.col("stops_after").fill_null(empty)
    # Counts from pl.len() are unsigned; cast so decreases go negative
    # instead of wrapping around to ~4.29 billion.
    trips_b = pl.col("trips_before").cast(pl.Int64).fill_null(0)
    trips_a = pl.col("trips_after").cast(pl.Int64).fill_null(0)

    return (
        joined.with_columns(
            *[pl.coalesce(f"{c}_after", f"{c}_before").alias(c) for c in info],
            trips_b.alias("trips_before"),
            trips_a.alias("trips_after"),
            (trips_a - trips_b).alias("trip_change"),
            stops_b.list.len().alias("stops_before"),
            stops_a.list.len().alias("stops_after"),
            stops_a.list.set_difference(stops_b).list.len().alias("stops_added"),
            stops_b.list.set_difference(stops_a).list.len().alias("stops_removed"),
        )
        .with_columns(
            pl.when(pl.col("trips_before") == 0)
            .then(pl.lit("added"))
            .when(pl.col("trips_after") == 0)
            .then(pl.lit("removed"))
            .when(
                (pl.col("trip_change") != 0)
                | (pl.col("stops_added") > 0)
                | (pl.col("stops_removed") > 0)
            )
            .then(pl.lit("changed"))
            .otherwise(pl.lit("unchanged"))
            .alias("status")
        )
        .select(
            *keys,
            *info,
            "status",
            "trips_before",
            "trips_after",
            "trip_change",
            "stops_before",
            "stops_after",
            "stops_added",
            "stops_removed",
        )
        .sort("mode", "status", "route_id")
    )


# Change types in config/phase_changes.toml, and what the diff must show for
# each listed route to agree with SEPTA's list.
PHASE_CHANGE_TYPES = ("new", "routing", "frequency", "discontinued")
_AGREES = {
    "new": pl.col("status") == "added",
    "discontinued": pl.col("status") == "removed",
    "routing": (pl.col("stops_added") > 0) | (pl.col("stops_removed") > 0),
    "frequency": pl.col("trip_change") != 0,
}


def load_phase_changes(
    after_label: str, path: Path = paths.CONFIG / "phase_changes.toml"
) -> dict[str, list[str]] | None:
    """SEPTA's published change lists for the feed labeled `after_label`.

    Returns {change_type: [route_id, ...]}, or None if the file has no entry
    for that label.
    """
    if not path.exists():
        return None
    with path.open("rb") as f:
        entry = tomllib.load(f).get(after_label)
    if entry is None:
        return None
    unknown = set(entry) - set(PHASE_CHANGE_TYPES)
    if unknown:
        raise ValueError(f"Unknown change types in {path.name}: {sorted(unknown)}")
    return {k: [str(r) for r in entry.get(k, [])] for k in PHASE_CHANGE_TYPES}


def tag_phase_changes(
    diff: pl.DataFrame, changes: dict[str, list[str]]
) -> pl.DataFrame:
    """Add SEPTA's published change types to a diff (bus routes only).

    New columns: phase_change ("routing;frequency", "new", ...; null if the
    route isn't on SEPTA's list) and phase_list_agrees (whether the diff
    shows every change type listed; null if not listed).
    """
    is_bus = pl.col("mode") == "bus"
    tagged = diff.with_columns(
        *[
            (is_bus & pl.col("route_id").is_in(changes.get(t, []))).alias(f"_{t}")
            for t in PHASE_CHANGE_TYPES
        ]
    )
    listed = pl.any_horizontal(*[pl.col(f"_{t}") for t in PHASE_CHANGE_TYPES])
    names = pl.concat_list(
        *[
            pl.when(pl.col(f"_{t}")).then(pl.lit(t)).otherwise(None)
            for t in PHASE_CHANGE_TYPES
        ]
    ).list.drop_nulls()
    agrees = pl.all_horizontal(
        *[~pl.col(f"_{t}") | _AGREES[t] for t in PHASE_CHANGE_TYPES]
    )
    return tagged.with_columns(
        pl.when(listed).then(names.list.join(";")).alias("phase_change"),
        pl.when(listed).then(agrees).alias("phase_list_agrees"),
    ).drop([f"_{t}" for t in PHASE_CHANGE_TYPES])


def missing_from_diff(diff: pl.DataFrame, changes: dict[str, list[str]]) -> list[str]:
    """Routes on SEPTA's list that aren't active on either service date."""
    present = set(diff.filter(pl.col("mode") == "bus")["route_id"].to_list())
    listed = {r for ids in changes.values() for r in ids}
    return sorted(listed - present)


def run(
    before_label: str = "pre_phase1",
    after_label: str = "post_phase1",
    out_dir: Path = paths.OUTPUTS,
) -> Path:
    """Compare two registered feeds on their service dates and write a CSV."""
    registry = feeds.load_registry()
    before = feeds.get_feed(before_label, registry)
    after = feeds.get_feed(after_label, registry)
    result = compare(route_summary(before), route_summary(after))
    changes = load_phase_changes(after_label)
    if changes is not None:
        result = tag_phase_changes(result, changes)

    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"route_diff_{before_label}_{after_label}.csv"
    result.write_csv(out)

    print(
        f"{before.version} ({before.service_date}) -> "
        f"{after.version} ({after.service_date})"
    )
    print(result.group_by("mode", "status", "is_school").len().sort(pl.all()))
    if changes is not None:
        listed = result.filter(pl.col("phase_change").is_not_null())
        disagree = listed.filter(~pl.col("phase_list_agrees"))["route_id"].to_list()
        print(
            f"SEPTA list: {listed.height} routes tagged, "
            f"disagreeing with diff: {disagree or 'none'}, "
            f"not in either feed on its date: "
            f"{missing_from_diff(result, changes) or 'none'}"
        )
    print(f"Wrote {out}")
    return out


if __name__ == "__main__":
    if len(sys.argv) == 3:
        run(sys.argv[1], sys.argv[2])
    else:
        run()
