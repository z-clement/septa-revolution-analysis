## M0
Repo name: septa-revolution-analysis

Study area: City of Philadelphia with a buffer to account for 60-minute commutes from within the city.

Unit of analysis:
- Routing will use h3 hex at res 10 to get fine grained travel times
- Reporting units will be block groups across Philadelphia to match ACS demographics. These block groups can aggregate hex travel times.
- Travel times are fine-grained and will use hexes. Every demographic will be on the block group level. Hexes will be weighted with population for the aggregation to block group. Those population numbers will come from Philly city data. Jobs are at the census block level, so there will be 3 total units of analysis.

## M1
- service dates in `config/feeds.toml` are set to `Aug 12 2026` and `Aug 26 2026s` to check weekday availability for both before and after. There are no extra B2 services, neither is a holiday, the regional rail is running a mostly normal summer schedule, and it's close to the date the bus network changed.
- Differences that exist between the two are:
    - School trips on the post date (school was out of session on the pre date), they'll be included in the analysis.
    - M1 line is cut to different stops both before and after
    - West Trenton line is cut at Yardley in the pre snapshot
- `v202608233` is chosen over `v202608232` because the latter is missing trolley routes.
- 82 routes "changed" between the pre and post snapshots. These need to be differentiated between regular schedule adjustments and the Phase 1 plan changes. We use Septa's published change list as the deciding factor.