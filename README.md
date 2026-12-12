# Universal Orlando wait times

Posted standby wait times for Universal Studios Florida, Islands of Adventure and Epic Universe,
collected every 30 minutes from 7 AM to midnight Eastern by GitHub Actions.

Sources: [ThemeParks.wiki](https://themeparks.wiki) live API, falling back to
Powered by [Queue-Times.com](https://queue-times.com).

## Data

`data/YYYY-MM.csv`, one row per ride per snapshot:
`ts_utc, ts_local, park, ride, wait, status, source`. `wait` is empty when the ride isn't operating.

History before this repo (Dec 29, 2025 to Dec 11, 2026) is in `data/history_2025-12_to_2026-12.csv.gz`,
merged from two MIT-licensed projects:
[austinjamesrose/universal-wait-time-tracking-project](https://github.com/austinjamesrose/universal-wait-time-tracking-project)
(Queue-Times, all three parks, Dec 2025 to Mar 2026) and
[PAndrewTurner/Ride_Waittimes](https://github.com/PAndrewTurner/Ride_Waittimes)
(ThemeParks.wiki, USF and IOA, Mar to Dec 2026).

## Fixes compared with Ride_Waittimes

- Epic Universe is collected (its ThemeParks.wiki id was blank there).
- Queue-Times fallback ids are correct (65 is Universal Studios Florida, 64 is Islands of Adventure).
- Local time uses America/New_York with daylight saving, not a fixed UTC-5 offset.

## Running it

- Locally: `python collect.py` (Python 3.9+, no packages needed).
- On GitHub: Actions runs it on the schedule in `.github/workflows/collect.yml`.
  A private repo on the free plan gets 2,000 Actions minutes a month; this schedule uses roughly 1,100 to 1,300.
  A public repo has no limit.

## Daily history from ThemeParks.wiki

`themeparks_history.py` downloads one row per ride per day (operating and down minutes, standby wait
min, median, mean, 90th percentile and max) into `data/history_daily.csv`. ThemeParks.wiki's archive
starts July 3, 2021 for Universal Studios Florida and Islands of Adventure and March 2, 2025 for
Epic Universe. How far back you can read depends on your plan: 7 days with no key, 30 on Free,
400 on Pro, everything on Business. Add your key as the repository secret `THEMEPARKS_API_KEY`
and run the "Download ThemeParks.wiki history" workflow from the Actions tab.
The copy committed here covers Nov 13 to Dec 11, 2026 (a Free key's 30 days); each run rewrites the file with whatever your key can see.
If you show this data to others, credit "Powered by ThemeParks.wiki"; their terms don't allow
re-serving it as a data feed.
