# Test fixtures

Tiny hand-made GTFS feeds for tests, small enough to check results by eye.
Don't test against the real SEPTA zips: they're gitignored (so CI can't
see them), slow, and too big to know the right answer in advance.

Suggested layout: one folder per feed, each holding only the GTFS files a
test needs (e.g. `routes.txt`, `trips.txt`, `calendar.txt`,
`calendar_dates.txt`), with a handful of rows each.

    fixtures/
      feed_before/
      feed_after/
