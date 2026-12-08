"""DuckDB connections with the spatial extension loaded.

Extensions live in the project's .duckdb/extensions/ (gitignored), not
~/.duckdb, so every machine and CI use the same place. The first call
downloads the extension from extensions.duckdb.org. If that download fails
(e.g. behind a proxy DuckDB can't parse), download the file yourself and
pass its path:

    curl -O http://extensions.duckdb.org/v<version>/<platform>/spatial.duckdb_extension.gz
    db.install_from_file("spatial.duckdb_extension.gz")

where <version> is duckdb.__version__ prefixed with "v" and <platform> comes
from `PRAGMA platform`.
"""

from pathlib import Path

import duckdb

from septa_analysis import paths

EXTENSION_DIR = paths.ROOT / ".duckdb" / "extensions"


def _raw_connect() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(config={"extension_directory": str(EXTENSION_DIR)})


def install_from_file(path: Path | str) -> None:
    """Install an extension from a downloaded .duckdb_extension(.gz) file."""
    _raw_connect().execute(f"INSTALL '{Path(path).resolve()}'")


def connect() -> duckdb.DuckDBPyConnection:
    """In-memory DuckDB connection with the spatial extension loaded."""
    con = _raw_connect()
    try:
        con.load_extension("spatial")
    except duckdb.Error:
        con.install_extension("spatial")
        con.load_extension("spatial")
    return con
