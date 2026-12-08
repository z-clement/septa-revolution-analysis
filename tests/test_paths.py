from septa_analysis import paths


def test_root_is_repo_root():
    assert (paths.ROOT / "pyproject.toml").exists()


def test_feed_registry_exists():
    assert (paths.CONFIG / "feeds.toml").exists()
