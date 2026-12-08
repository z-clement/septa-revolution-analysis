import io
import zipfile
from datetime import date

import pytest

from septa_analysis import feeds

# Tiny GTFS tables. The leading-zero IDs check that nothing is parsed as a
# number.
BUS_FILES = {
    "routes.txt": "route_id,route_short_name\n047,47\nB1,B1\n",
    "trips.txt": "route_id,service_id,trip_id\n047,010,t1\nB1,010,t2\n",
}
RAIL_FILES = {
    "routes.txt": "route_id,route_short_name\nAIR,Airport\n",
    "trips.txt": "route_id,service_id,trip_id\nAIR,SID1,r1\n",
}


def _zip_bytes(files: dict[str, str | bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, content in files.items():
            z.writestr(name, content)
    return buf.getvalue()


@pytest.fixture
def raw_dir(tmp_path):
    """A raw folder holding one SEPTA-style nested zip."""
    raw = tmp_path / "raw"
    raw.mkdir()
    outer = _zip_bytes(
        {
            "google_bus.zip": _zip_bytes(BUS_FILES),
            "google_rail.zip": _zip_bytes(RAIL_FILES),
        }
    )
    (raw / "feed.zip").write_bytes(outer)
    return raw


@pytest.fixture
def feed():
    return feeds.Feed(
        label="test_feed",
        file="feed.zip",
        version="v1",
        downloaded=None,
        service_date=date(2026, 8, 12),
        source="",
    )


def test_load_registry_parses_dates_and_placeholders(tmp_path):
    toml = tmp_path / "feeds.toml"
    toml.write_text(
        """
[feeds.a]
file = "a.zip"
version = "va"
downloaded = "2026-12-08"
service_date = 2026-08-12
source = "https://example.com"

[feeds.b]
file = "b.zip"
version = "vb"
downloaded = "TODO"
service_date = "TODO"
"""
    )
    registry = feeds.load_registry(toml)
    assert registry["a"].downloaded == date(2026, 12, 8)
    assert registry["a"].service_date == date(2026, 8, 12)
    assert registry["b"].service_date is None
    assert registry["b"].source == ""


def test_get_feed_unknown_label_lists_known_labels(feed):
    with pytest.raises(KeyError, match="test_feed"):
        feeds.get_feed("nope", {"test_feed": feed})


def test_unpack_extracts_bus_and_rail(raw_dir, tmp_path, feed):
    interim = tmp_path / "interim"
    dest = feeds.unpack(feed, raw_dir=raw_dir, interim_dir=interim)
    assert dest == interim / "test_feed"
    assert (dest / "bus" / "trips.txt").exists()
    assert (dest / "rail" / "trips.txt").exists()
    # No leftover temporary folders.
    assert [p.name for p in interim.iterdir()] == ["test_feed"]


def test_unpack_skips_existing(raw_dir, tmp_path, feed):
    interim = tmp_path / "interim"
    dest = feeds.unpack(feed, raw_dir=raw_dir, interim_dir=interim)
    marker = dest / "bus" / "routes.txt"
    marker.write_text("edited")
    feeds.unpack(feed, raw_dir=raw_dir, interim_dir=interim)
    assert marker.read_text() == "edited"


def test_unpack_leaves_raw_untouched(raw_dir, tmp_path, feed):
    before = {p.name: p.read_bytes() for p in raw_dir.iterdir()}
    feeds.unpack(feed, raw_dir=raw_dir, interim_dir=tmp_path / "interim")
    after = {p.name: p.read_bytes() for p in raw_dir.iterdir()}
    assert before == after


def test_unpack_missing_nested_zip_cleans_up(tmp_path, feed):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "feed.zip").write_bytes(
        _zip_bytes({"google_bus.zip": _zip_bytes(BUS_FILES)})
    )
    interim = tmp_path / "interim"
    with pytest.raises(ValueError, match="google_rail.zip"):
        feeds.unpack(feed, raw_dir=raw, interim_dir=interim)
    # Nothing left behind, so a fixed zip will be extracted next time.
    assert list(interim.iterdir()) == []


def test_unpack_missing_raw_file(tmp_path, feed):
    with pytest.raises(FileNotFoundError):
        feeds.unpack(feed, raw_dir=tmp_path, interim_dir=tmp_path / "interim")


def test_read_table_unpacks_and_keeps_ids_as_strings(raw_dir, tmp_path, feed):
    trips = feeds.read_table(
        feed, "bus", "trips", raw_dir=raw_dir, interim_dir=tmp_path / "interim"
    )
    assert trips["route_id"].to_list() == ["047", "B1"]
    assert trips["service_id"].to_list() == ["010", "010"]


def test_read_table_rejects_unknown_mode(feed, tmp_path):
    with pytest.raises(ValueError, match="mode"):
        feeds.read_table(feed, "ferry", "trips", raw_dir=tmp_path, interim_dir=tmp_path)
