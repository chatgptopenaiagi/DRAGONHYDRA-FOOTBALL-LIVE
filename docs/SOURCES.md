# Sources

ESPN’s public soccer scoreboard supplies international, cup and domestic fixtures, scores and three-way odds where offered. Its public league directory maps provider league IDs to competition names. The scoreboard is an observed, unofficial interface with no availability guarantee. Daily requests avoid the date interval syntax rejected by the soccer endpoint. [Public scoreboard](https://www.espn.com/soccer/scoreboard)

The Football-Data.co.uk scraper reads ordinary HTML and follows the known fixture CSV link. UK competition rows use the published UK kickoff time and named bookmaker columns. An unrecognized page or header produces a parser failure. Historical regulation scores are used to fit models. [Fixture downloads](https://football-data.co.uk/matches.php) · [Bookmaker field dictionary](https://football-data.co.uk/notes.txt)

OpenLigaDB contributes Bundesliga matches and final scores. It is a community dataset published under ODbL. This application includes an attribution and preserves source URLs. [OpenLigaDB API and data terms](https://api.openligadb.de/index.html)

Other configured services are listed in PROVIDER-MANIFEST.json. Network requests have timeouts, response size limits, conservative intervals and fixed hosts. Restricted or unavailable feeds are reported in Sources. The public raw-capture cache is compressed, size-bounded and private to the installation. The published snapshot contains normalized fixture facts. The application does not collect cookies or execute scraped scripts.

