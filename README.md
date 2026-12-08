# septa-revolution-analysis

<!-- Project description: yours to write. -->

## Development

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync              # create .venv and install dependencies
uv run pytest        # run tests
uv run ruff check    # lint
uv run ruff format   # format
```

## Layout

```
config/feeds.toml     registry of GTFS feed versions, looked up by label
data/raw/             untouched downloads (gitignored, never edited)
data/interim/         unpacked and cleaned inputs, rebuildable (gitignored)
data/outputs/         published results (committed)
src/septa_analysis/   pipeline code; paths.py holds the data paths
tests/fixtures/       tiny hand-made GTFS feeds for tests
notebooks/            exploration only; logic moves to src/
```

Data flows one way: `raw` → `interim` → `outputs`. Code never writes to `raw`.
