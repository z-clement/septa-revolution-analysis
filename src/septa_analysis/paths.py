"""Project paths. Import these instead of hard-coding "data/raw/..." strings."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CONFIG = ROOT / "config"
DATA = ROOT / "data"
RAW = DATA / "raw"  # untouched downloads; never written by code
INTERIM = DATA / "interim"  # unpacked/cleaned inputs, rebuildable from RAW
OUTPUTS = DATA / "outputs"  # small published results, committed
