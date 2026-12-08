from datetime import date

import polars as pl
import pytest

from septa_analysis import diff, feeds

WED = date(2026, 8, 12)

CALENDAR_HEADER = (
    "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,"
    "start_date,end_date\n"
)


def _csv(text: str) -> pl.DataFrame:
    return pl.read_csv(text.encode(), infer_schema=False)


# --- active_service_ids -----------------------------------------------------

CALENDAR = _csv(
    CALENDAR_HEADER
    + "WK,1,1,1,1,1,0,0,20260801,20260831\n"  # regular weekday: runs
    + "REM,1,1,1,1,1,0,0,20260801,20260831\n"  # removed on WED below
    + "SAT,0,0,0,0,0,1,0,20260801,20260831\n"  # wrong weekday
    + "OLD,1,1,1,1,1,0,0,20260701,20260731\n"  # range ended
    + "END,1,1,1,1,1,0,0,20260801,20260812\n"  # last day is WED: runs
)
CALENDAR_DATES = _csv(
    "service_id,date,exception_type\n"
    "REM,20260812,2\n"
    "EXTRA,20260812,1\n"  # added only on WED
    "OTHER,20260813,1\n"  # added on a different day
)


def test_active_service_ids_applies_calendar_rule():
    assert diff.active_service_ids(CALENDAR, CALENDAR_DATES, WED) == {
        "WK",
        "END",
        "EXTRA",
    }


def test_active_service_ids_calendar_dates_only():
    assert diff.active_service_ids(None, CALENDAR_DATES, WED) == {"EXTRA"}


def test_active_service_ids_calendar_only():
    assert diff.active_service_ids(CALENDAR, None, WED) == {"WK", "REM", "END"}


# --- compare ----------------------------------------------------------------


def _summary(rows):
    return pl.DataFrame(
        rows,
        schema={
            "mode": pl.String,
            "route_id": pl.String,
            "route_short_name": pl.String,
            "route_long_name": pl.String,
            "route_type": pl.String,
            "is_school": pl.Boolean,
            "trips": pl.UInt32,
            "stops": pl.List(pl.String),
        },
        orient="row",
    )


def test_compare_classifies_routes():
    before = _summary(
        [
            ("bus", "SAME", "S", "Same", "3", False, 10, ["1", "2"]),
            ("bus", "GONE", "G", "Gone", "3", False, 5, ["3"]),
            ("bus", "MORE", "M", "More trips", "3", False, 4, ["4"]),
            ("bus", "EXT", "E", "Extended", "3", False, 6, ["5"]),
        ]
    )
    after = _summary(
        [
            ("bus", "SAME", "S", "Same", "3", False, 10, ["1", "2"]),
            ("bus", "NEW", "N", "New", "3", False, 8, ["9"]),
            ("bus", "MORE", "M", "More trips", "3", False, 7, ["4"]),
            ("bus", "EXT", "E", "Extended", "3", False, 6, ["5", "6", "7"]),
        ]
    )
    result = {r["route_id"]: r for r in diff.compare(before, after).to_dicts()}

    assert result["SAME"]["status"] == "unchanged"
    assert result["GONE"]["status"] == "removed"
    assert result["GONE"]["trips_after"] == 0
    assert result["GONE"]["trip_change"] == -5  # trip counts are unsigned
    assert result["NEW"]["status"] == "added"
    assert result["NEW"]["trips_before"] == 0
    assert result["MORE"]["status"] == "changed"
    assert result["MORE"]["trip_change"] == 3
    assert result["EXT"]["status"] == "changed"
    assert (result["EXT"]["stops_added"], result["EXT"]["stops_removed"]) == (2, 0)


def test_compare_keeps_modes_separate():
    before = _summary([("bus", "X", "X", "Bus X", "3", False, 1, ["1"])])
    after = _summary([("rail", "X", "X", "Rail X", "2", False, 1, ["1"])])
    statuses = {
        (r["mode"], r["status"]) for r in diff.compare(before, after).to_dicts()
    }
    assert statuses == {("bus", "removed"), ("rail", "added")}


# --- route_summary on a tiny feed --------------------------------------------

BUS = {
    "routes.txt": "route_id,route_short_name,route_long_name,route_type\n"
    "047,47,Regular,3\n"
    "RETIRED,R,Still listed but no trips,3\n"
    "409,409,School,3\n"
    "MANNLP,MANN,Mann Loop,3\n",
    "trips.txt": "route_id,service_id,trip_id\n"
    "047,WK,t1\n047,WK,t2\n047,SAT,t3\n"
    "RETIRED,OLD,t4\n"
    "409,SCH,t5\n"
    "MANNLP,WK,t6\n",
    "stop_times.txt": "trip_id,stop_id,stop_sequence\n"
    "t1,s1,1\nt1,s2,2\nt2,s1,1\nt2,s3,2\nt3,s9,1\nt4,s4,1\nt5,s5,1\nt6,s6,1\n",
    "calendar.txt": CALENDAR_HEADER + "WK,1,1,1,1,1,0,0,20260801,20260831\n"
    "SAT,0,0,0,0,0,1,0,20260801,20260831\n"
    "OLD,1,1,1,1,1,0,0,20260701,20260731\n",
    "calendar_dates.txt": "service_id,date,exception_type\nSCH,20260812,1\n",
}
RAIL = {
    "routes.txt": "route_id,route_short_name,route_long_name,route_type\n"
    "AIR,AIR,Airport,2\n",
    "trips.txt": "route_id,service_id,trip_id\nAIR,R1,r1\n",
    "stop_times.txt": "trip_id,stop_id,stop_sequence\nr1,90,1\nr1,91,2\n",
    "calendar_dates.txt": "service_id,date,exception_type\nR1,20260812,1\n",
}


@pytest.fixture
def summary(tmp_path, write_raw_feed):
    write_raw_feed(tmp_path / "raw" / "f.zip", BUS, RAIL)
    feed = feeds.Feed("f", "f.zip", "v1", None, WED, "")
    result = diff.route_summary(
        feed, raw_dir=tmp_path / "raw", interim_dir=tmp_path / "interim"
    )
    return {r["route_id"]: r for r in result.to_dicts()}


def test_route_summary_counts_only_active_trips(summary):
    assert summary["047"]["trips"] == 2  # SAT trip excluded
    assert summary["047"]["stops"] == ["s1", "s2", "s3"]


def test_route_summary_drops_routes_without_trips(summary):
    assert "RETIRED" not in summary


def test_route_summary_flags_school_routes(summary):
    assert summary["409"]["is_school"] is True
    assert summary["047"]["is_school"] is False


def test_route_summary_applies_renames(summary):
    assert "MANN" in summary and "MANNLP" not in summary


def test_route_summary_reads_rail_without_calendar_txt(summary):
    assert summary["AIR"]["mode"] == "rail"
    assert summary["AIR"]["trips"] == 1


def test_route_summary_requires_a_date(tmp_path):
    feed = feeds.Feed("f", "f.zip", "v1", None, None, "")
    with pytest.raises(ValueError, match="service_date"):
        diff.route_summary(feed, raw_dir=tmp_path, interim_dir=tmp_path)


# --- SEPTA's published change lists ------------------------------------------


@pytest.fixture
def tagged():
    before = _summary(
        [
            ("bus", "RT", "RT", "Rerouted", "3", False, 10, ["1"]),
            ("bus", "FQ", "FQ", "More trips", "3", False, 10, ["1"]),
            ("bus", "BOTH", "B", "Both", "3", False, 10, ["1"]),
            ("bus", "FLAT", "F", "Listed, no change", "3", False, 10, ["1"]),
            ("bus", "GONE", "G", "Gone", "3", False, 10, ["1"]),
            ("bus", "BG", "BG", "Background", "3", False, 10, ["1"]),
            ("rail", "RT", "RT", "Rail, same id", "2", False, 10, ["1"]),
        ]
    )
    after = _summary(
        [
            ("bus", "RT", "RT", "Rerouted", "3", False, 10, ["1", "2"]),
            ("bus", "FQ", "FQ", "More trips", "3", False, 12, ["1"]),
            ("bus", "BOTH", "B", "Both", "3", False, 12, ["2"]),
            ("bus", "FLAT", "F", "Listed, no change", "3", False, 10, ["1"]),
            ("bus", "NEW", "N", "New", "3", False, 10, ["9"]),
            ("bus", "BG", "BG", "Background", "3", False, 11, ["1"]),
            ("rail", "RT", "RT", "Rail, same id", "2", False, 10, ["1"]),
        ]
    )
    changes = {
        "new": ["NEW"],
        "routing": ["RT", "BOTH", "FLAT"],
        "frequency": ["FQ", "BOTH"],
        "discontinued": ["GONE"],
    }
    result = diff.tag_phase_changes(diff.compare(before, after), changes)
    return {(r["mode"], r["route_id"]): r for r in result.to_dicts()}


def test_tag_phase_changes_names_change_types(tagged):
    assert tagged[("bus", "RT")]["phase_change"] == "routing"
    assert tagged[("bus", "BOTH")]["phase_change"] == "routing;frequency"
    assert tagged[("bus", "NEW")]["phase_change"] == "new"
    assert tagged[("bus", "GONE")]["phase_change"] == "discontinued"


def test_tag_phase_changes_checks_diff_agrees(tagged):
    for key in ["RT", "FQ", "BOTH", "NEW", "GONE"]:
        assert tagged[("bus", key)]["phase_list_agrees"] is True
    # Listed as a routing change, but serves the same stops.
    assert tagged[("bus", "FLAT")]["phase_list_agrees"] is False


def test_tag_phase_changes_leaves_unlisted_and_rail_null(tagged):
    for key in [("bus", "BG"), ("rail", "RT")]:
        assert tagged[key]["phase_change"] is None
        assert tagged[key]["phase_list_agrees"] is None


def test_load_phase_changes(tmp_path):
    path = tmp_path / "phase_changes.toml"
    path.write_text('[post]\nnew = ["72"]\nrouting = [45]\n')
    changes = diff.load_phase_changes("post", path)
    assert changes == {
        "new": ["72"],
        "routing": ["45"],  # numbers become strings
        "frequency": [],
        "discontinued": [],
    }
    assert diff.load_phase_changes("other", path) is None


def test_load_phase_changes_rejects_unknown_types(tmp_path):
    path = tmp_path / "phase_changes.toml"
    path.write_text('[post]\nrerouted = ["45"]\n')
    with pytest.raises(ValueError, match="rerouted"):
        diff.load_phase_changes("post", path)


def test_missing_from_diff():
    d = _summary([("bus", "A", "A", "A", "3", False, 1, ["1"])])
    result = diff.compare(d, d)
    assert diff.missing_from_diff(result, {"new": ["A", "Z"]}) == ["Z"]


def test_repo_phase1_list_matches_graphic_counts():
    """Guard against transcription slips in config/phase_changes.toml."""
    changes = diff.load_phase_changes("post_phase1")
    assert {k: len(v) for k, v in changes.items()} == {
        "new": 2,
        "routing": 13,
        "frequency": 14,
        "discontinued": 7,
    }
