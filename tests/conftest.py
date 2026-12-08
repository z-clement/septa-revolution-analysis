import io
import zipfile
from pathlib import Path

import pytest


def zip_bytes(files: dict[str, str | bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, content in files.items():
            z.writestr(name, content)
    return buf.getvalue()


@pytest.fixture
def write_raw_feed():
    """Return a function that writes a SEPTA-style nested zip.

    write_raw_feed(path, bus_files, rail_files) creates `path` holding
    google_bus.zip and google_rail.zip built from {filename: csv_text} dicts.
    Pass rail_files=None to leave google_rail.zip out.
    """

    def write(path: Path, bus_files: dict, rail_files: dict | None) -> Path:
        inner = {"google_bus.zip": zip_bytes(bus_files)}
        if rail_files is not None:
            inner["google_rail.zip"] = zip_bytes(rail_files)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(zip_bytes(inner))
        return path

    return write
