# Automatic refresh for the latest and main pages

GitHub runs `refresh.py` every morning at 11:00 India time (the "Refresh dashboard data" workflow).

What it does each time:

1. Looks for the next AMFI monthly report. If it is out, it reads it, reads the month before again, and checks that the parts add up to AMFI's grand total.
2. Looks at AMFI's fund-wise average AUM feed. If a new quarter is there, it works out Kotak's share and rank from it.
3. Looks at SEBI's monthly report of portfolio managers. If a new month is there, it reads the PMS totals and checks that the segments add up.
4. Rewrites only the parts of `latest.html` and `main_dashboard.html` that sit between `<!--auto:...-->` markers, and only for sources that had something new. Everything outside the markers is never touched.
5. Saves the figures it keeps between runs in `data/refresh_state.json`.

Safety checks: a number that moves too far in one step (for example industry AUM by more than 25% in a month) is refused. When a source can't be read or fails a check, its part of the pages stays as it was and the run is marked as failed, so GitHub emails the owner. The other sources still update.

Updated by hand, because AMFI publishes them only in PDFs or on other sites: SIP figures, direct-plan figures, the PMS league, Kotak PMS strategy figures and the distributor section. SIP figures can be added from the Actions tab: open "Refresh dashboard data", press "Run workflow" and fill in the SIP boxes.

To try it without changing anything: `python scripts/refresh/refresh.py --dry-run`.
