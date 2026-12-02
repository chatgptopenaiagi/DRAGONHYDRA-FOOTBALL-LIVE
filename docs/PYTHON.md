# Python

Python 3.11+ is supported. Install the wheel with pip. For offline installation, unpack the offline Python ZIP and run python -m pip install --no-index --find-links wheels dragonhydra-football-live==0.1.0b1.

Run dhfl refresh, dhfl today, dhfl live, dhfl tomorrow, dhfl week, dhfl month, dhfl fixture ID, dhfl odds ID, dhfl ai ID or dhfl sources. Commands print JSON. Scope an update with dhfl refresh --provider espn or --fixture ID. Use dhfl serve for a loopback browser or dhfl desktop for the desktop launcher.

The dragonhydra_football_live package exports get_live_fixtures, get_today_fixtures, get_month_fixtures, get_fixture, refresh_fixture, calculate_probabilities, calculate_fair_odds, get_market_odds, get_sources and analyze_fixture. Database reads work offline. Cached records are dated and labeled. Set DHFL_HOME before the first operation to select independent storage.

