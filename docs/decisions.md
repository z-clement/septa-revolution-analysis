## M0
Repo name: septa-revolution-analysis

Study area: City of Philadelphia with a buffer to account for 60-minute commutes from within the city.

Unit of analysis:
- Routing will use h3 hex at res 10 to get fine grained travel times
- Reporting units will be block groups across Philadelphia to match ACS demographics. These block groups can aggregate hex travel times.
- Travel times are fine-grained and will use hexes. Every demographic will be on the block group level. Hexes will be weighted with population for the aggregation to block group. Those population numbers will come from Philly city data. Jobs are at the census block level, so there will be 3 total units of analysis.

## M1
- service dates in `config/feeds.toml` are set to `Aug 12` and `Aug 26` to check weekday availability for both before and after. There are no extra B2 services, neither is a holiday, the regional rail is running a normal summer schedule, and it's close to the date the bus network changed.
- Differences that exist between the two are:
    - School trips on the post date (school was out of session on the pre date)
    - M1 line is cut to different stops both before and after
    - West Trenton line is cut at Yardley in the pre snapshot
    - Route 201's weekday schedule is changed in post snapshot.