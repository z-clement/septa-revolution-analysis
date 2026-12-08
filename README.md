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

Raw data goes in `data/raw/` (gitignored, never edited); published results go in
`data/outputs/`.
