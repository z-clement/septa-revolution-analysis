# M1 feed exploration (2026-12-08)

Exploration notes written by Claude at the owner's request: facts about the
feeds, no decisions. Decisions go in `docs/decisions.md`.

Method: unpacked each zip's `google_bus.zip` and `google_rail.zip`, applied
the GTFS calendar rule per date (calendar.txt pattern, minus
calendar_dates.txt removals, plus additions), counted active trips by route.
Feeds examined: `v202608091`, `v202608232` and `v202608233` (233 added the
same day, after the owner downloaded it).

## Feed versions

- Tags are `vYYYYMMDDn`: the date is when service takes effect, `n` is the
  revision. Read each release's notes on github.com/septadev/GTFS/releases.
- **`v202608232` is missing T2-T5 weekday service** (896 trips on Tue Aug 18
  in the pre feed, 0 on Aug 25-26 in 232). `v202608233` (published Aug 21)
  notes: "Adds T2, T3, T4, and T5 weekday service missing from v202608232.
  Adjusts Route 201 weekday schedules." Verified in 233: T2-T5 run 982
  weekday trips on Aug 25-26 (T2 250, T3 266, T4 196, T5 270). 233 is the
  registered post-Phase-1 feed.
- `v202608091` is the final revision of the pre-launch period
  (Aug 9-22 for bus/Metro).
- Later releases (Sep-Nov) are labeled "Fall Bus-Metro" with further
  adjustments (Rt 60, holiday service, Rt 204), so they mix in non-redesign
  changes.

## Coverage (feed_info.txt)

| Feed | Bus/Metro | Regional Rail |
| --- | --- | --- |
| v202608091 | 2026-08-09 to 08-22 | 2026-08-09 to 09-05 |
| v202608232/3 | 2026-08-23 to 2027-02-20 | 2026-08-23 to 10-17 |

No date is covered by both bus feeds: pick a comparable weekday in each.

## Zip layout

- `google_bus.zip` = bus **and Metro** (L1, B1-B3, T1-T5, G1, D1-D2, M1,
  owl and shuttle routes). `google_rail.zip` = Regional Rail only.
- Bus `service_id`s look numeric (`10`, `210120000`); rail ones are
  `SID189324`. Route IDs include `47M`, `B1_OWL`. Read all IDs as strings.

## Weekday service by date (active trips, bus/Metro feed)

- Pre (091): about 14,660-14,675 trips, 141-142 routes on Aug 10-21 weekdays.
- Post (233): about 14,897-14,921 trips, 161-162 routes on weekdays
  Aug 24-Sep 4. (232, missing T2-T5: about 13,914-13,938 trips.)
- Regional Rail: 634 weekday trips on Aug 17-21 (pre) and Aug 24-Sep 4
  (post), using the same weekday service IDs. Aug 10-14 has 630. Rail's
  fall schedule (Paoli/Thorndale change) starts Sep 6.
- Mon Sep 7 (Labor Day) runs a holiday schedule.

## Things that change between feeds but aren't the redesign

- **School trips:** 400-series routes (409-495) appear only in the post feed,
  in calendar_dates-only services 33610/33710, 34010/34110, 341510/341610,
  on every school weekday from Aug 24. 67 trips per weekday (Aug 25-26).
  They account for much of the rise in weekday active routes
  (141 pre -> 161 in 233).
- **Construction shuttles (all suburban):**
  - Aug 1-14: West Trenton Line cut at Yardley, `WTR_BUS` shuttle.
  - Aug 15-23: Norristown Line bridge work, `NOR_BUS` shuttle.
  - M1 cut back to Bridgeport through Aug 21, then Hughes Park from Aug 22
    onward; `M1_BUS` shuttle in both feeds (126 trips on Aug 18, 130 on
    Aug 25).
  - D1/D2 suspended with `D1_BUS`/`D2_BUS` shuttles on Aug 9 only.
- **B2 sports express:** one-off trips in calendar_dates-only services
  (`2101xxxxx`), so B2 counts vary by day (121 on Aug 25, 118 on Aug 26).
- Weekday exceptions differ slightly by day of week (e.g. Tuesdays use
  341610 instead of 341510; Fridays use 34110 instead of 34010).

## For diff.py

- `routes.txt` keeps eliminated routes "temporarily" (232 notes): count
  trips active on the service date, not rows in routes.txt.
- `route_id` `MANNLP` was renamed `MANN`: a rename, not a removal plus an
  addition.
- Many routes changed `route_color` in 232; ignore cosmetic fields when
  deciding a route "changed".
- New route IDs 72 and 76 appear in the post feed, matching Phase 1.

## Route diff vs. SEPTA's Phase 1 list

From `data/outputs/route_diff_pre_phase1_post_phase1.csv` (Aug 12 vs
Aug 26) and SEPTA's graphic (`data/raw/septa_phase1_changes_20261208.png`,
transcribed in `config/phase_changes.toml`).

- All 26 listed routes agree with the diff: new 72, 76 are added;
  discontinued 35, 47M, 62, 78, 80, 89, 106 are removed; all 13 routing
  changes serve a different stop set; all 14 frequency changes have a
  different weekday trip count.
- The graphic highlights some route numbers in red with no legend
  (routing: 17, 25, 52, 57, 60, 64, 79; frequency: 17, 25, 57, 60, 64, 79).
  Meaning unknown; not recorded in config.
- The four frequency-only routes all lost weekday trips: 4 (-28), 32 (-65),
  39 (-22), 73 (-27).
- 66 other non-school bus routes differ (background changes). Mostly small,
  but some gain many trips: T3 +32, 26 +30, T2 +28, T5 +26, 47 +24, 82 +20;
  route 19 loses 20 stops; 124/125 swap about 12-14 stops. Some of the
  trip gains may be school-day extras on regular routes (the pre date is
  in summer break), not only the 400-series school routes.
- `WTR_BUS` (West Trenton shuttle) shows as removed: construction, not
  Phase 1.
- The outline's background table said "6 route extensions"; SEPTA's
  graphic lists 13 routing changes (outline corrected 2026-12-08).
