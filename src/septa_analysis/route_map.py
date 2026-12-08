"""Map the route diff: geometry for each route before and after, plus a
small-multiples check map of SEPTA's published change types.

Each route is drawn with its main pattern: for each route and direction,
the shape used by the most trips on the feed's service date. Bus/Metro
only (Phase 1 is a bus change). Reads the CSV written by diff.py, so run
that first.

Run: uv run python -m septa_analysis.route_map [before_label] [after_label]

Outputs in data/outputs/:
- route_changes_<before>_<after>.geojson: one LineString per route,
  direction and period ("before"/"after"), with the diff's columns.
- route_changes_<before>_<after>.png: the M1 check map.
"""

import json
import math
import sys
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import polars as pl  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from septa_analysis import db, diff, feeds, paths  # noqa: E402

SIMPLIFY_DEGREES = 0.00005  # ~5 m: drops redundant points, keeps the shape
PRECISION_DEGREES = 0.00001  # ~1 m coordinate rounding

# Validated with the dataviz skill's palette checker (blue/orange pair,
# all-pairs CVD and normal-vision checks pass). Orange is below 3:1
# contrast on white, so "before" lines are also dashed and every route is
# labeled.
AFTER_COLOR = "#257de0"
BEFORE_COLOR = "#f47230"
CONTEXT_COLOR = "#d6d6d6"
INK = "#191919"
INK_SECONDARY = "#666666"


def main_shapes(
    feed: feeds.Feed,
    day: date | None = None,
    raw_dir: Path = paths.RAW,
    interim_dir: Path = paths.INTERIM,
) -> pl.DataFrame:
    """Main bus/Metro pattern per (route_id, direction_id) on `day`.

    Columns: route_id, direction_id, shape_id, trips, geometry (GeoJSON
    string, simplified). route_id renames from diff.ROUTE_RENAMES applied.
    """
    day = day or feed.service_date
    if day is None:
        raise ValueError(f"Feed {feed.label} has no service_date set")
    kw = {"raw_dir": raw_dir, "interim_dir": interim_dir}

    sids = diff.active_service_ids(
        diff.read_optional(feed, "bus", "calendar", **kw),
        diff.read_optional(feed, "bus", "calendar_dates", **kw),
        day,
    )
    trips = feeds.read_table(
        feed,
        "bus",
        "trips",
        columns=["route_id", "service_id", "direction_id", "shape_id"],
        **kw,
    ).filter(pl.col("service_id").is_in(list(sids)))
    chosen = (
        trips.group_by("route_id", "direction_id", "shape_id")
        .agg(pl.len().alias("trips"))
        .sort("trips", "shape_id", descending=[True, False])
        .unique(["route_id", "direction_id"], keep="first", maintain_order=True)
    )
    points = (
        feeds.read_table(feed, "bus", "shapes", **kw)
        .filter(pl.col("shape_id").is_in(chosen["shape_id"].to_list()))
        .select(
            "shape_id",
            pl.col("shape_pt_lon").cast(pl.Float64).alias("lon"),
            pl.col("shape_pt_lat").cast(pl.Float64).alias("lat"),
            pl.col("shape_pt_sequence").cast(pl.Int64).alias("seq"),
        )
    )

    con = db.connect()
    con.register("pts", points)
    rows = con.execute(
        """
        SELECT shape_id,
               ST_AsGeoJSON(ST_ReducePrecision(
                   ST_Simplify(
                       ST_MakeLine(list(ST_Point(lon, lat) ORDER BY seq)), ?
                   ), ?)) AS geometry
        FROM pts GROUP BY shape_id
        """,
        [SIMPLIFY_DEGREES, PRECISION_DEGREES],
    ).fetchall()
    geoms = pl.DataFrame(
        rows, schema={"shape_id": pl.String, "geometry": pl.String}, orient="row"
    )
    return (
        chosen.join(geoms, on="shape_id")
        .with_columns(pl.col("route_id").replace(diff.ROUTE_RENAMES))
        .sort("route_id", "direction_id")
    )


def read_diff(path: Path) -> pl.DataFrame:
    """Read a diff CSV with IDs as strings (inferred types break on BLVDDIR)."""
    return pl.read_csv(
        path,
        schema_overrides={
            "route_id": pl.String,
            "route_short_name": pl.String,
            "route_type": pl.String,
        },
    )


def build_lines(
    route_diff: pl.DataFrame, before: pl.DataFrame, after: pl.DataFrame
) -> pl.DataFrame:
    """Attach diff columns to before/after shapes, one row per line.

    "before" lines are kept only for routes whose geometry or existence
    changed (removed or changed); every active after route is kept, so the
    after lines double as the network for context.
    """
    bus = route_diff.filter(pl.col("mode") == "bus").drop("mode")
    before_rows = before.join(bus, on="route_id").filter(
        pl.col("status").is_in(["removed", "changed"])
    )
    after_rows = after.join(bus, on="route_id")
    return pl.concat(
        [
            before_rows.with_columns(pl.lit("before").alias("period")),
            after_rows.with_columns(pl.lit("after").alias("period")),
        ],
        how="vertical_relaxed",
    )


def write_geojson(lines: pl.DataFrame, path: Path) -> None:
    features = [
        {
            "type": "Feature",
            "geometry": json.loads(row.pop("geometry")),
            "properties": row,
        }
        for row in lines.to_dicts()
    ]
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}))


def _coords(geometry: str) -> list[tuple[float, float]]:
    return [tuple(c) for c in json.loads(geometry)["coordinates"]]


def _has(col: str, change_type: str) -> pl.Expr:
    return pl.col(col).fill_null("").str.split(";").list.contains(change_type)


LABEL_FRACTIONS = (0.5, 0.35, 0.65, 0.2, 0.8, 0.1, 0.9)


def _label_point(
    pts: list[tuple[float, float]],
    placed: list[tuple[float, float]],
    xlim: tuple[float, float],
    aspect: float,
) -> tuple[float, float]:
    """Pick a point along a line far enough from already-placed labels.

    Tries positions along the line in LABEL_FRACTIONS order; falls back to
    the one farthest from its nearest neighbor. Distance is in map units with
    latitude stretched by `aspect`, against a gap of 6% of the panel width.
    """
    gap = 0.06 * (xlim[1] - xlim[0])

    def clearance(p):
        return min(
            (math.hypot(p[0] - q[0], (p[1] - q[1]) * aspect) for q in placed),
            default=math.inf,
        )

    candidates = [pts[min(int(f * len(pts)), len(pts) - 1)] for f in LABEL_FRACTIONS]
    for p in candidates:
        if clearance(p) >= gap:
            return p
    return max(candidates, key=clearance)


def render_png(lines: pl.DataFrame, path: Path, title: str, note: str) -> None:
    """Four panels, one per SEPTA change type, over the after network."""
    after = lines.filter(pl.col("period") == "after")
    context = after.filter(~pl.col("is_school"))
    freq_only = _has("phase_change", "frequency") & ~_has("phase_change", "routing")
    panels = [
        ("New routes", _has("phase_change", "new"), ["after"]),
        ("Discontinued routes", _has("phase_change", "discontinued"), ["before"]),
        ("Routing changes", _has("phase_change", "routing"), ["before", "after"]),
        ("Frequency changes only", freq_only, ["after"]),
    ]

    # Shared extent: everything drawn in a panel, plus a margin.
    focus = lines.filter(pl.col("phase_change").is_not_null())
    xy = [c for g in focus["geometry"] for c in _coords(g)]
    xs, ys = [c[0] for c in xy], [c[1] for c in xy]
    pad = 0.02
    xlim = (min(xs) - pad, max(xs) + pad)
    ylim = (min(ys) - pad, max(ys) + pad)
    aspect = 1 / math.cos(math.radians(sum(ylim) / 2))

    fig, axes = plt.subplots(2, 2, figsize=(14, 10.5), facecolor="white")
    halo = [pe.withStroke(linewidth=3, foreground="white")]
    for ax, (name, selector, periods) in zip(axes.flat, panels, strict=True):
        for g in context["geometry"]:
            x, y = zip(*_coords(g), strict=True)
            ax.plot(x, y, color=CONTEXT_COLOR, linewidth=0.6, zorder=1)
        chosen = lines.filter(selector)
        for period in periods:
            style = (
                {"color": BEFORE_COLOR, "linestyle": (0, (3, 2)), "zorder": 2}
                if period == "before"
                else {"color": AFTER_COLOR, "linestyle": "-", "zorder": 3}
            )
            for g in chosen.filter(pl.col("period") == period)["geometry"]:
                x, y = zip(*_coords(g), strict=True)
                ax.plot(x, y, linewidth=2, solid_capstyle="round", **style)
        # One label per route, on its longest drawn line, at the first point
        # along it that clears labels already placed.
        labels = (
            chosen.with_columns(pl.col("geometry").str.len_bytes().alias("_len"))
            .sort("_len", descending=True)
            .unique("route_id", keep="first")
        )
        placed: list[tuple[float, float]] = []
        for row in labels.sort("route_id").to_dicts():
            x, y = _label_point(_coords(row["geometry"]), placed, xlim, aspect)
            placed.append((x, y))
            text = row["route_short_name"]
            if name == "Frequency changes only":
                text += f" ({row['trip_change']:+d} trips)"
            ax.text(
                x,
                y,
                text,
                fontsize=9,
                color=INK,
                ha="center",
                va="center",
                path_effects=halo,
                zorder=4,
            )
        n = chosen["route_id"].n_unique()
        ax.set_title(f"{name} ({n})", loc="left", fontsize=12, color=INK)
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.set_aspect(aspect)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color("#c2c2c2")

    legend = [
        Line2D(
            [],
            [],
            color=BEFORE_COLOR,
            linestyle=(0, (3, 2)),
            linewidth=2,
            label="Before (main pattern on pre date)",
        ),
        Line2D(
            [],
            [],
            color=AFTER_COLOR,
            linewidth=2,
            label="After (main pattern on post date)",
        ),
        Line2D(
            [],
            [],
            color=CONTEXT_COLOR,
            linewidth=2,
            label="Other bus/Metro routes after",
        ),
    ]
    fig.suptitle(title, x=0.01, y=0.99, ha="left", fontsize=15, color=INK)
    fig.legend(
        handles=legend,
        loc="upper left",
        bbox_to_anchor=(0.005, 0.955),
        ncol=3,
        frameon=False,
        fontsize=10,
        labelcolor=INK_SECONDARY,
    )
    fig.text(0.01, 0.01, note, fontsize=9, color=INK_SECONDARY, ha="left")
    fig.tight_layout(rect=(0, 0.025, 1, 0.92))
    fig.savefig(path, dpi=110)
    plt.close(fig)


def run(
    before_label: str = "pre_phase1",
    after_label: str = "post_phase1",
    out_dir: Path = paths.OUTPUTS,
) -> tuple[Path, Path]:
    registry = feeds.load_registry()
    before = feeds.get_feed(before_label, registry)
    after = feeds.get_feed(after_label, registry)
    stem = f"route_changes_{before_label}_{after_label}"
    diff_csv = out_dir / f"route_diff_{before_label}_{after_label}.csv"
    if not diff_csv.exists():
        raise FileNotFoundError(f"{diff_csv} not found; run septa_analysis.diff")

    lines = build_lines(read_diff(diff_csv), main_shapes(before), main_shapes(after))
    geojson = out_dir / f"{stem}.geojson"
    write_geojson(lines, geojson)

    png = out_dir / f"{stem}.png"
    render_png(
        lines,
        png,
        title=(
            f"SEPTA route changes: {before.service_date:%a %b %-d} vs "
            f"{after.service_date:%a %b %-d, %Y}"
        ),
        note=(
            f"Panels follow SEPTA's published Phase 1 list "
            f"(config/phase_changes.toml). Lines are each route's most-used "
            f"pattern per direction. Bus/Metro only. Source: SEPTA GTFS "
            f"{before.version}, {after.version}."
        ),
    )
    print(f"Wrote {geojson} ({geojson.stat().st_size / 1e6:.1f} MB)\nWrote {png}")
    return geojson, png


if __name__ == "__main__":
    if len(sys.argv) == 3:
        run(sys.argv[1], sys.argv[2])
    else:
        run()
