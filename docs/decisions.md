## M0
Repo name: septa-revolution-analysis

Study area: City of Philadelphia with a buffer to account for 60-minute commutes from within the city.

Unit of analysis:
- Routing will use h3 hex at res 10 to get fine grained travel times
- Reporting units will be block groups across Philadelphia to match ACS demographics. These block groups can aggregate hex travel times.
- Travel times are fine-grained and will use hexes. Every demographic will be on the block group level. I believe everything aside from travel times will be at the block group level.