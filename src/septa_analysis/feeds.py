"""Load GTFS feed versions listed in config/feeds.toml.

Responsibility: get from a raw SEPTA zip to GTFS tables you can query.
- Read the feed registry (config/feeds.toml) and look feeds up by label.
- Unpack the outer zip's nested google_bus.zip and google_rail.zip into
  data/interim/<label>/, never touching data/raw/.
- Load the tables M1 needs, keeping track of which mode (bus or rail) each
  row came from.

Out of scope here: comparing feeds (diff.py).
"""
