import json
from datetime import date

import polars as pl

from septa_analysis import feeds, route_map

WED = date(2026, 8, 12)

# Route 1 has two shapes in direction 0; SHP_A is used by more trips that
# day. MANNLP checks the rename. The SAT trip uses SHP_B but isn't active.
BUS = {
    "routes.txt": "route_id,route_short_name,route_long_name,route_type\n"
    "1,1,One,3\nMANNLP,MANN,Mann Loop,3\n",
    "trips.txt": "route_id,service_id,trip_id,direction_id,shape_id\n"
    "1,WK,t1,0,SHP_A\n1,WK,t2,0,SHP_A\n1,WK,t3,0,SHP_B\n"
    "1,SAT,t4,0,SHP_B\n1,SAT,t5,0,SHP_B\n"
    "1,WK,t6,1,SHP_C\n"
    "MANNLP,WK,t7,0,SHP_M\n",
    "stop_times.txt": "trip_id,stop_id,stop_sequence\nt1,s1,1\n",
    "shapes.txt": "shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence\n"
    # Out of order on purpose: the line must follow shape_pt_sequence.
    "SHP_A,40.02,-75.10,3\nSHP_A,40.00,-75.10,1\nSHP_A,40.01,-75.11,2\n"
    "SHP_B,40.00,-75.20,1\nSHP_B,40.01,-75.20,2\n"
    "SHP_C,40.03,-75.10,1\nSHP_C,40.00,-75.10,2\n"
    "SHP_M,40.05,-75.05,1\nSHP_M,40.06,-75.05,2\n",
    "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,"
    "saturday,sunday,start_date,end_date\n"
    "WK,1,1,1,1,1,0,0,20260801,20260831\n"
    "SAT,0,0,0,0,0,1,0,20260801,20260831\n",
}
RAIL = {"trips.txt": "route_id,service_id,trip_id\n"}


def test_main_shapes_picks_most_used_shape(tmp_path, write_raw_feed):
    write_raw_feed(tmp_path / "raw" / "f.zip", BUS, RAIL)
    feed = feeds.Feed("f", "f.zip", "v1", None, WED, "")
    shapes = route_map.main_shapes(
        feed, raw_dir=tmp_path / "raw", interim_dir=tmp_path / "interim"
    )
    rows = {(r["route_id"], r["direction_id"]): r for r in shapes.to_dicts()}

    assert set(rows) == {("1", "0"), ("1", "1"), ("MANN", "0")}
    assert rows[("1", "0")]["shape_id"] == "SHP_A"
    assert rows[("1", "0")]["trips"] == 2
    geometry = json.loads(rows[("1", "0")]["geometry"])
    assert geometry["type"] == "LineString"
    assert geometry["coordinates"][0] == [-75.10, 40.00]
    assert geometry["coordinates"][-1] == [-75.10, 40.02]


def _diff_rows():
    return pl.DataFrame(
        {
            "mode": ["bus", "bus", "bus", "rail"],
            "route_id": ["GONE", "CHG", "SAME", "CHG"],
            "status": ["removed", "changed", "unchanged", "changed"],
        }
    )


def _shapes(route_ids):
    line = '{"type":"LineString","coordinates":[[0,0],[1,1]]}'
    return pl.DataFrame(
        {
            "route_id": route_ids,
            "direction_id": ["0"] * len(route_ids),
            "shape_id": [f"s_{r}" for r in route_ids],
            "trips": [1] * len(route_ids),
            "geometry": [line] * len(route_ids),
        },
        schema={
            "route_id": pl.String,
            "direction_id": pl.String,
            "shape_id": pl.String,
            "trips": pl.UInt32,
            "geometry": pl.String,
        },
    )


def test_build_lines_keeps_before_only_for_removed_or_changed():
    lines = route_map.build_lines(
        _diff_rows(), _shapes(["GONE", "CHG", "SAME"]), _shapes(["CHG", "SAME"])
    )
    got = set(zip(lines["period"], lines["route_id"], strict=True))
    assert got == {
        ("before", "GONE"),
        ("before", "CHG"),
        ("after", "CHG"),
        ("after", "SAME"),
    }
    # Rail rows in the diff don't attach to bus shapes.
    assert lines.height == 4


def test_write_geojson_round_trips(tmp_path):
    lines = route_map.build_lines(_diff_rows(), _shapes(["GONE"]), _shapes([]))
    path = tmp_path / "out.geojson"
    route_map.write_geojson(lines, path)
    data = json.loads(path.read_text())
    assert data["type"] == "FeatureCollection"
    (feature,) = data["features"]
    assert feature["geometry"]["type"] == "LineString"
    assert feature["properties"]["route_id"] == "GONE"
    assert feature["properties"]["period"] == "before"
    assert "geometry" not in feature["properties"]


def test_label_point_moves_away_from_placed_labels():
    line = [(float(x), 0.0) for x in range(11)]  # 0..10 along x
    first = route_map._label_point(line, [], (0, 10), 1.0)
    assert first == (5.0, 0.0)  # middle when nothing is placed
    second = route_map._label_point(line, [first], (0, 10), 1.0)
    assert abs(second[0] - first[0]) >= 0.6  # at least the 6% gap
