"""Load GTFS feed versions listed in config/feeds.toml.

Responsibility: get from a raw SEPTA zip to GTFS tables you can query.
- Read the feed registry (config/feeds.toml) and look feeds up by label.
- Unpack the outer zip's nested google_bus.zip and google_rail.zip into
  data/interim/<label>/{bus,rail}/, never touching data/raw/.
- Read a GTFS table for one mode as a polars DataFrame, all columns as
  strings (GTFS IDs like "047" or "SID189324" must not become numbers).

Out of scope here: which services run on a date, and comparing feeds
(diff.py).
"""

import io
import shutil
import tempfile
import tomllib
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

import polars as pl

from septa_analysis import paths

Mode = Literal["bus", "rail"]
MODES: tuple[Mode, ...] = ("bus", "rail")
NESTED_ZIPS: dict[Mode, str] = {"bus": "google_bus.zip", "rail": "google_rail.zip"}


@dataclass(frozen=True)
class Feed:
    label: str
    file: str
    version: str
    downloaded: date | None
    service_date: date | None
    source: str
    notes: str = ""


def _parse_date(value: object) -> date | None:
    """Accept a TOML date, an ISO string, or a "TODO"/empty placeholder."""
    if isinstance(value, date):
        return value
    if value in (None, "", "TODO"):
        return None
    return date.fromisoformat(str(value))


def load_registry(path: Path = paths.CONFIG / "feeds.toml") -> dict[str, Feed]:
    """Return every feed in the registry, keyed by label."""
    with path.open("rb") as f:
        data = tomllib.load(f)
    feeds = {}
    for label, entry in data.get("feeds", {}).items():
        feeds[label] = Feed(
            label=label,
            file=entry["file"],
            version=entry["version"],
            downloaded=_parse_date(entry.get("downloaded")),
            service_date=_parse_date(entry.get("service_date")),
            source=entry.get("source", ""),
            notes=entry.get("notes", ""),
        )
    return feeds


def get_feed(label: str, registry: dict[str, Feed] | None = None) -> Feed:
    """Look up one feed by label, with a helpful error for typos."""
    registry = load_registry() if registry is None else registry
    try:
        return registry[label]
    except KeyError:
        known = ", ".join(sorted(registry)) or "(none)"
        raise KeyError(f"No feed labeled {label!r}. Known labels: {known}") from None


def unpack(
    feed: Feed, raw_dir: Path = paths.RAW, interim_dir: Path = paths.INTERIM
) -> Path:
    """Extract a feed's bus and rail GTFS files to interim_dir/<label>/.

    Skips the work if the destination already exists. Extraction happens in
    a temporary folder that is renamed into place at the end, so an
    interrupted run never leaves a half-filled folder that would be skipped
    next time. To re-extract, delete interim_dir/<label>/.
    """
    dest = interim_dir / feed.label
    if dest.exists():
        return dest

    source = raw_dir / feed.file
    if not source.exists():
        raise FileNotFoundError(f"Raw feed not found: {source}")

    interim_dir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".{feed.label}-", dir=interim_dir))
    try:
        with zipfile.ZipFile(source) as outer:
            names = set(outer.namelist())
            for mode, nested in NESTED_ZIPS.items():
                if nested not in names:
                    raise ValueError(f"{source.name} has no {nested}")
                with zipfile.ZipFile(io.BytesIO(outer.read(nested))) as inner:
                    inner.extractall(tmp / mode)
        tmp.rename(dest)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return dest


def read_table(
    feed: Feed,
    mode: Mode,
    table: str,
    raw_dir: Path = paths.RAW,
    interim_dir: Path = paths.INTERIM,
    columns: list[str] | None = None,
) -> pl.DataFrame:
    """Read one GTFS table (e.g. "trips") for one mode, all columns as strings.

    Unpacks the feed first if needed. Cast columns you need as numbers or
    dates yourself, so every conversion is a visible choice. Pass `columns`
    to read only those (worth it for stop_times, which has millions of rows).
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    folder = unpack(feed, raw_dir=raw_dir, interim_dir=interim_dir) / mode
    path = folder / f"{table}.txt"
    if not path.exists():
        raise FileNotFoundError(f"{feed.label} {mode} feed has no {table}.txt")
    return pl.read_csv(path, infer_schema=False, columns=columns)
