# Mullet Tide Lab SG — Operating guide

## 1. Routine operation

Open your GitHub Pages dashboard. Forecast shows cached tide predictions; Research shows approved DSM catch distributions; Database links to the editable CSV; Upload links to the authenticated GitHub upload and data-editing screens. A commit to `main` runs the build. The daily scheduled build is at 09:15 Singapore time (GitHub schedules can be delayed). To rerun manually, select Actions > Rebuild Tide Lab > Run workflow > main. Check the job result and refresh the dashboard after deployment.

## 2. Upload new catch photographs

1. Open Upload in the dashboard and choose Upload C photos or Upload M photos. Alternatively navigate to `photos/inbox/C/` or `photos/inbox/M/` in GitHub and choose Add file > Upload files.
2. Select JPG, JPEG, PNG or WEBP screenshots. The original photo date and time should be visible; include the year if possible. Use unique filenames. Do not upload tide screenshots to this folder.
3. Commit to main. If using a pull request, merge it first. Wait for the GitHub Actions run to finish before editing the database.
4. If `OPENAI_API_KEY` is configured (see README), new images are extracted into `data/catches.csv` with status `review`. Angler is inherited from the upload folder. No key means no automatic extraction; enter catches manually instead.
5. Open Database > Edit database on GitHub. Verify timestamp, species, location, region, angler and session ID. Set status to `approved` and commit. The next build includes eligible records in research.

Exact image duplicates are detected by content hash. Cropped or recompressed copies are not guaranteed to be detected: exclude duplicate records manually. Different fish caught minutes apart are valid separate records. The preloaded 36 records have no linked image hashes, so do not reupload their original photographs unless you intend to reconcile duplicates.

## 3. Add or correct database records

Edit `data/catches.csv` via GitHub's pencil icon, preserving its header and CSV quoting. Alternatively download, edit locally and commit the replacement. Do not edit `docs/data.json`: it is generated.

| Field | How to use |
|---|---|
| catch_id | Unique immutable ID, e.g. C007 or M031 for manual entries; retain generated P IDs |
| angler | C or M only |
| timestamp_sgt | YYYY-MM-DD HH:MM, 24-hour Singapore time; leave blank if unknown |
| species | DSM, Milkfish or Unknown |
| location | Site name, or Unknown |
| region | core (St Johns/Lazarus/Kusu/Seringat), western (Hantu), eastern (Changi/NSRCC), unknown |
| session_id | e.g. C-2027-01-02-A; use same ID for catches in the same session, different ID for separate sessions |
| photo | Relative inbox path, or blank for manual records |
| status | approved, review or excluded |
| notes | Corrections, uncertainty or exclusion reason; not published |

Example manual row (fictional; do not add as real evidence):

```csv
C007,C,2027-01-02 10:30,DSM,Kusu South,core,C-2027-01-02-A,,review,Example only
```

Use `excluded` instead of deleting rows, especially photo imports: deletion can cause the photo to be imported again. Preserve original timestamp details in notes when correcting a time. M021 is already excluded because its time is imputed. C005 and C006 remain under review. Git commit history provides rollback and audit history. Blank fishing sessions are not implemented in this MVP.

## 4. Tide data: automatic and manual

The build requests the current month, a month roughly 35 days ahead, the month three days ago, and months containing catch timestamps from the SGTideTimings archive. Successful responses are cached in `data/cache/YYYY-MM.json`. Past cached months are reused. Current/future requested months are refreshed; failed refreshes retain any existing cache. Missing days remain unavailable rather than extrapolated. To force historical refresh, delete the relevant cache file and commit. The feed station and live availability are unverified; do not mix its values with Tanjong Pagar observations as a single calibrated series.

### Manual high/low water predictions

Use Upload > Import manual tide extrema, or edit `data/extrema.csv`. Preserve the header:

```csv
timestamp_sgt,height,type,station,source
```

Each row is one predicted high (`H`) or low (`L`) event, with height in metres and timestamp in local Singapore time. Use `Tanjong Pagar` exactly for the station; other stations are not supported by the manual importer in this MVP. Record the publication/year/page or app in source. Enter preceding and following events including adjacent dates so that the entire forecast day is bracketed. Keep one row per timestamp/station, verify chronological alternation, and avoid mixing vertical datums. Commit to main. Select Tanjong Pagar supplied data in Forecast. The dashboard estimates intermediate heights by cosine interpolation; these are not measured tidal streams.

### Daily minimum and maximum only

Use Upload > Edit daily ranges, or edit `data/daily_ranges.csv` with `date,low,high` (date YYYY-MM-DD, metres). Use Tanjong Pagar data only. This feeds the descriptive daily range display; it cannot establish catch-time heights or enable a forecast curve. Do not enter daily extrema into the timed extrema file without actual times.

### Annual tables (2027 and later)

No annual PDF parser is included. Let the automatic archive refresh supply dates as available. If it does not, transcribe verified timed extrema from the publication into the CSV above. Retain older rows and commit new ones. Do not publish licensed tables without checking redistribution permission. Hourly PDF tables and actual current-speed/direction tables are not supported as imports in this release; the existing 2024 hourly catch match is a hardcoded seed.

## 5. Troubleshooting

| Symptom | Action |
|---|---|
| Photo did not appear | Check Actions logs, file format, initial folder, API secret and API billing. Failed requests retry on subsequent online builds. |
| Photo exists but not in research | Check approved status, DSM species, regional selection and tide coverage. |
| Date greyed out | Missing complete bracketing predictions. Try the alternate source or import verified extrema including adjacent days. |
| Build failed on git push | Another commit may have arrived during processing, or workflow permissions/branch protection blocked the push. Inspect logs and rerun from latest main. |
| Dashboard still old | Check successful Pages deployment, then refresh browser. |
| No catch representation | At least 10 matched archive sessions in the selected research subset are required. This is descriptive, not a catch probability. |

## 6. Privacy and backups

Use a private repository for photographs and raw catch data. GitHub Pages may still be public; published data includes initials, dates, times and locations, not photos or notes. Obtain consent before publishing and before sending contributors' photographs to the vision API. Initials are pseudonyms, not guaranteed anonymity. Never put full names in public fields or commit API keys. Back up `data/` and the repository periodically. Original photos can be stored privately outside GitHub; the dashboard does not need them after review. Removing a file from the latest commit does not remove its Git history.

## 7. Local checks

Run `python src/build.py --offline` from the project root, then `python -m http.server 8000 --directory docs` and open http://localhost:8000. Offline mode uses existing cached/manual data and does not call the vision API. Live mode is `python src/build.py`. No third-party Python package is required. The deployed workflow still needs a first live test. True tidal streams and an effort-adjusted predictive model remain outside MVP scope.
