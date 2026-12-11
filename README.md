# Mullet Tide Lab SG v0.4

Read-only GitHub Pages site: Forecast and Research. C and M curate the catch register in GitHub; no public administrative controls or row-status workflow.

## Install or replace existing repository
1. Unzip this complete repository. If upgrading, back up your current data/catches.csv, photos, manual tide CSVs and caches. This release ships the original 36 records; merge any newer records you have added, using the new CSV header (no status column).
2. Commit the contents at repository root on main, including the hidden .github/workflows/build.yml. Do not upload the zip itself. Use GitHub Desktop or manually create/replace that YAML in the web editor if hidden files are skipped.
3. Settings > Pages > Source: GitHub Actions. Private repository Pages requires an eligible plan and can still publish a public website. Keep original images private and check contributors' consent and source terms before public publication.
4. Settings > Secrets and variables > Actions: optional OPENAI_API_KEY for automatic photo extraction (separate API charges). Existing secret stays intact on upgrade.
5. Actions > Rebuild Tide Lab > Run workflow. The workflow also runs on commits and daily at 09:15 SGT (subject to scheduling delays).
6. Settings > Pages > Visit site.

Local offline test: `python src/build.py --offline` then `python -m http.server 8000 --directory docs` and open http://localhost:8000. For live build: `pip install -r requirements.txt` then `python src/build.py`.

## Data and model
- 36 original records: 34 DSM, 2 milkfish. Every curated row is included in relevant descriptive analysis. Offshore = Hantu + St John's/Lazarus/Kusu. Mainland = Changi/NSRCC; unknown locations are counted globally but cannot be assigned to a region. DSM and milkfish are not combined for DSM research.
- Forecast auto-selects a complete official series first, then validated harmonic series, then supplied extrema; does not interpolate across sources. Missing complete days are greyed out. Seed cache: MSS December 2026, 120 extrema, source https://www.weather.gov.sg/weather-astronomical-and-tidal-information-monthly-data (transcribed 11 Dec 2026, MPA Chart Datum, station unspecified). First/last dates may lack adjacent extrema. Live retrieval and redistribution permission are not verified. Check publisher terms before public deployment.
- TICON-4 approximate harmonic proxy retained, pending numerical validation; rejects predictions if small pilot checks fail. The official table is not assumed to match the offshore station for historical research. No actual current-speed predictions.
- Research recalculates from scratch on each run. Catch-time matches and daily tidal ranges are distinct. Harmonic matches use angler/date session weighting; manual and harmonic evidence shown separately. No effort denominator, no calibrated catch probability. Do not use for navigation.
- See OPERATIONS.md for maintenance.
