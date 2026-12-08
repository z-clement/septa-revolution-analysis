"""Compare two feed versions: what changed between them.

Responsibility: given two loaded feeds and a service date for each,
report routes added, removed and changed, and trips per route on that day.
Results are written to data/outputs/ so published numbers trace to a file.

Inputs come from feeds.py; this module does not read zips itself.
"""
