# NBA Interactive Dashboard

DS3500 final project · Team 29 · Interactive Visualization track

An application for basketball fans to explore team records, find player statistical leaders, and compare two players within any of four completed NBA regular seasons (2022–23 through 2025–26).

[Setup and launch](#run-the-application-locally) · [Progress and remaining work](#verification-and-remaining-work) · [Troubleshooting](#troubleshooting) · [Contribution evidence](#final-handoff-checklist-and-contribution-evidence)

## Team responsibilities

All three assigned features are implemented and merged into `main`. Each member owns their feature's API query, Streamlit interaction and chart, input validation, tests, documentation, and live demonstration.

| Member | New feature | User action and useful result | Feature branch | Peer reviewer |
| --- | --- | --- | --- | --- |
| Jinghao Shen | Player comparison | Select two players and compare points, rebounds, and assists per game in grouped bars and a table. | `feature/player-comparison` | Sebastian, Zexian |
| Sebastian Brookes | Team standings | Select East, West, or all teams and view wins, losses, win percentage, and a win-percentage bar chart. | `feature/team-standings` | Jinghao |
| Zexian Li | Player leaderboards | Select points, rebounds, or assists per game and a minimum games played threshold to view the top 10 players. | `feature/player-leaderboards` | Jinghao |

The shared setup and integrated application are available on `main`. Pull the latest `main` before running the application or starting follow-up work.

- Jinghao maintains the application shell and shared cache, and coordinates feature integration and the submission checklist.
- Sebastian owns the standings feature and explains its conference filters, win percentages, tie ordering, and tests during the demonstration.
- Zexian owns the leaderboard feature and explains metric selection, the minimum-games filter, ranking, and his feature test.
- All three review a teammate's PR, run the application locally, and write their own feature test. Shared setup work is tracked separately from individual new features.

## Scope and current status

The shared dataset covers the **2022–23, 2023–24, 2024–25, and 2025–26 completed regular seasons**, retrieved Dec 8, 2026. The repository includes eight original snapshots and cleaned CSVs for **120 team-season records and 2,262 player-season records**. The ongoing 2026–27 season is excluded. Each feature has its own season selector, ordered newest first and initially showing 2025–26. Each teammate can rebuild SQLite from the committed files without a network request.

| Component | Status |
| --- | --- |
| Shared Python environment and pinned dependencies | Included |
| SQLite table definitions and repeatable schema initialization | Included |
| FastAPI `/health` endpoint reading SQLite row counts | Included |
| Streamlit page with a real HTTP connection check | Included |
| Infrastructure, import, snapshot, selector API, and cache tests | Included and passing |
| Verified source snapshots, attribution, checksums, and restore instructions | Included |
| CSV validation and transactional season import | Included |
| Shared `/seasons` and `/players` selector APIs | Included |
| Shared HTTP client and read-only SQLite query helper | Included |
| Player comparison API, selectors, chart, table, and cache integration | Reviewed by Sebastian and merged into `main` via PR #1 |
| Team standings API, conference controls, chart, and table | Reviewed and merged into `main` via PR #2 |
| Player leaderboard API, controls, chart, table, and cache integration | Reviewed and merged into `main` via PR #3 |
| Parameter-aware API response cache with 300-second TTL | Used by both selector endpoints and all three analysis endpoints |
| Automated feature tests and peer review | Implemented; review links appear in the contribution table |
| Personal test authorship/explanation and live demonstrations | Presentation complete; retain accurate individual test evidence |

### Progress checkpoint

Updated Dec 8, 2026. Four-season expansion is implemented on `feature/completed-season-selection` for teammate review before merging. Shared setup and all three features are reviewed and merged into `main`: comparison (PR #1), standings (PR #2), and leaderboards (PR #3). The team reports that the live presentation and Demo Testing submission are complete. The remaining focus is website improvements, final verification, documentation, and the final repository submission.

| Milestone | Status |
| --- | --- |
| Application foundation and shared helpers | Complete |
| Verified dataset and reproducible database import | Complete |
| Sebastian's standings feature and tests | Complete: 11 API tests and 10 UI tests; reviewed by Jinghao and merged through PR #2 |
| Zexian's leaderboard feature and tests | Complete: 16 API cases and 11 UI cases; reviewed and merged through PR #3 |
| Jinghao's comparison feature and tests | Complete: 13 API cases and 11 UI cases; reviewed by Sebastian and merged through PR #1. Personal test walkthrough pending |
| Integrated feature validation and teammate reproduction | Latest main verified with an isolated import, all three charts/filters, and persisted logs; independent teammate reproduction remains open |
| Live demonstration and demo-testing submission | Complete, as reported by Jinghao |
| Final contribution evidence and repository submission | Pending |

This is 6 of 8 listed milestones completed. These milestones differ in size. Counts track deliverables and do not estimate grades or hours. Shared infrastructure tests are recorded separately from each member's own feature tests.

### Verification and remaining work

The four-season candidate passed **100 test cases** on Dec 8, 2026. This includes the previous 96 cases plus two multi-season preparation checks and two end-to-end API/UI checks. The new checks cover all four seasons, all three sections, cached results, each leaderboard metric, and conference counts. Run `python -m pytest -q` to reproduce the suite.

Live checks rendered all three sections together and verified player selection, conference filtering, and leaderboard metric/threshold changes. Leaderboard HTTP checks covered all three metrics at thresholds 1, 20, 70, 82, and 83; the UI slider intentionally stops at 82 for this regular-season snapshot. Comparison and leaderboard errors show HTTP status and API details, with a safe fallback for non-JSON responses. The initial shared setup was also checked in a separate project directory for checksums, repeatable imports, and service startup.

| Remaining action | Owner | Status |
| --- | --- | --- |
| Application logging and saved test results | Jinghao coordinates shared setup | Complete: request/file/cache logging verified; JUnit report generated locally |
| Comparison speaking draft and rehearsal guide | Jinghao | Prepared in `docs/jinghao-demo.md`; rehearsal not yet completed |
| Personal comparison test requirement | Jinghao | Guided example entered and run Dec 3; independent adaptation and explanation remain unverified |
| Confirm and explain the personal leaderboard test | Zexian | Done: AI-assisted as allowed by the instructor, explained by Zexian |
| Reproduce setup and exercise all three features on the presentation computer | All members; one teammate runs the instructions independently | Open |
| Progress Report | Jinghao coordinates the team submission | Complete: Google Forms receipt verified for Dec 1, 2026 at 3:41 p.m. Eastern; submitted names and repository link checked |
| Live presentation | All members | Completed, as reported by Jinghao |
| Demo Testing | Team | Submitted, as reported by Jinghao |
| Live presentation | All members | Completed, as reported by Jinghao |
| Final repository submission and contribution evidence | Owners in the timeline below | Open |

## Architecture

```text
Verified source files -> validation/import script -> SQLite
                                                     ^
                                                     |
Streamlit controls -> HTTP requests -> FastAPI -> SQL + analysis/cache
        ^                                 |
        |----------- JSON results --------|
```

The API owns database access and analysis. Streamlit requests results over HTTP and renders them. Reuse suitable validation, logging, error handling, SQL, and cache patterns from MPs 1–3, adapting them to the NBA fields. Run both services locally.

## Run the application locally

This repository contains the application code, not a hosted public website. A GitHub repository link opens the source; the Streamlit dashboard opens only while the local API and Streamlit processes are running. `localhost` refers to your own computer, so each teammate must start their own copy. No NBA API key is required: the app uses the committed four-season snapshot imported into SQLite.

### First-time setup (macOS or Linux)

Install Python 3.14 and Git first. Python 3.14 is the version used to verify the pinned dependencies. In Terminal, choose the parent directory where you want to keep the project, then run:

```bash
git clone https://github.com/ChinYasukou/ds3500-final-project.git
cd ds3500-final-project
git switch main
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.import_data
python -m pytest -q
```

If `python3` already reports Python 3.14, it can replace `python3.14` above. The import creates `data/nba.sqlite3` from the committed processed files and should report **120 teams and 2,262 players** (season records, not unique people or franchises). The current suite should report **100 passed**. The virtual environment and generated database stay local and are excluded from Git. Run all project commands from the repository root, the folder containing `README.md` and `requirements.txt`.

For Windows PowerShell, use `py -3.14 -m venv .venv` and `.\.venv\Scripts\Activate.ps1` instead of the environment creation/activation commands above. The remaining `python -m ...` commands are the same. If activation is unavailable, call `.\.venv\Scripts\python.exe` directly in place of `python`.

### Open the website on later days

If you already cloned and installed the project, open Terminal in that existing project folder. Check for local changes before pulling; save or commit your work before updating rather than discarding it.

```bash
git status
git switch main
git pull --ff-only origin main
source .venv/bin/activate
```

Install requirements again if they changed. Run `python -m scripts.import_data` if the database is missing or the committed dataset changed. Reimporting replaces the supplied season in one transaction; restart FastAPI afterward to clear its process-local cache.

Keep **two terminals** open, both in the repository root:

**Terminal 1 — FastAPI backend**

```bash
source .venv/bin/activate
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Wait for `Application startup complete`. Leave this terminal running.

**Terminal 2 — Streamlit frontend**

```bash
source .venv/bin/activate
python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8501
```

Open **<http://localhost:8501>** in Chrome. Leave both terminals running while using the dashboard.

| Address | Purpose |
| --- | --- |
| <http://localhost:8501> | The interactive dashboard |
| <http://127.0.0.1:8000/docs> | FastAPI's interactive endpoint documentation |
| <http://127.0.0.1:8000/health> | Database readiness and row counts |

For a successful connection, `/health` returns `{"status":"ok","teams":120,"players":2262}`. These are local addresses, not shareable deployment links. If you choose different ports, use the matching addresses rather than a previous preview tab.

### Check the three features

1. **Player comparison:** select a completed season (2025–26 is the default); starts with LeBron James and Stephen Curry. Search/select another player and confirm that both the grouped bars and statistics table update. The second selector excludes the first player.
2. **Team standings:** select a season, then switch between All, East, and West. The chart/table should contain 30 teams for All or 15 for one conference, ordered by win percentage. The dashed line marks 0.500; equal percentages follow alphabetical ordering rather than official NBA tiebreakers.
3. **Player leaderboards:** select a season, then choose points, rebounds, or assists per game, then adjust minimum games (1–82, default 20). The chart and table show up to 10 qualifying players, sorted by the selected statistic.
4. Switch each section through 2025–26, 2024–25, 2023–24, and 2022–23. Player catalogs and results must follow that section's selected season; the other sections keep their own selection. Data captions show the retrieval date.
5. Expand **Connection status** and select **Check API and database connection** to confirm the API and SQLite are available.

### Stop, restart, or use different ports

Press **Ctrl+C** in each service terminal to stop it. Closing only the browser tab does not stop the services. Restart FastAPI after backend changes or data imports; Streamlit normally detects UI file changes and may offer a rerun.

If port 8501 is occupied, explicitly use another frontend port:

```bash
python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8502
```

Then open <http://localhost:8502>. If port 8000 is occupied, run the API on 8001 and point Streamlit at it in its terminal:

```bash
# Terminal 1
python -m uvicorn api.main:app --host 127.0.0.1 --port 8001
```

```bash
# Terminal 2 (macOS/Linux)
NBA_API_URL=http://127.0.0.1:8001 python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8502
```

In PowerShell, set `$env:NBA_API_URL = "http://127.0.0.1:8001"` before starting Streamlit instead of using the inline environment assignment.

| Setting | Default | When to change it |
| --- | --- | --- |
| `NBA_API_URL` | `http://127.0.0.1:8000` | Point Streamlit to the actual API host/port |
| `NBA_DB_PATH` | `data/nba.sqlite3` | Use a different SQLite file; set the same path for import and API startup |

Relative database paths resolve from the working directory. See data preparation below for `--database`, custom CSV import, and snapshot restoration.

### Troubleshooting

| Symptom | Check or action |
| --- | --- |
| Chrome cannot open the dashboard | Confirm Streamlit is running and use the exact port printed in its terminal |
| UI reports a connection failure or timeout | Confirm FastAPI is running; open `/health` and check `NBA_API_URL` |
| HTTP 503 or missing database | From the project root run `python -m scripts.import_data`, then restart FastAPI; check `NBA_DB_PATH` |
| No seasons or empty tables | Import the committed dataset and verify the health counts |
| HTTP 404 or 422 | Read the displayed API detail and check the selected season or request parameters; inspect `/docs` |
| `ModuleNotFoundError` | Activate this repository's environment and run `python -m pip install -r requirements.txt` |
| `Address already in use` | Stop the previous service in its terminal or choose explicit alternate ports as above |
| `python3.14` is not found | Install Python 3.14 or check whether `python3 --version` already matches |
| Changes are missing from the page | Check `git branch --show-current`, pull the latest `main` with a clean working tree, and restart the services |

## Application logs and saved test results

FastAPI startup configures timestamped application logs in the terminal and in `logs/nba.log`. Each request records its method, route path, status, and elapsed milliseconds. Database failures are warnings; unexpected request failures record their exception type and still return the original error behavior. Query values, request bodies, and cache keys are omitted from these application logs. Uvicorn also produces its own access logs separately.

The file rotates at about 1 MB with three backups. `logs/` is ignored by Git, including test reports. Change `NBA_LOG_DIR` before starting FastAPI to choose another directory. Set `NBA_LOG_LEVEL=DEBUG` to include `cache_hit`, `cache_miss`, and `cache_expired` events; the default is `INFO`.

```bash
# Run from the repository root after starting FastAPI.
tail -f logs/nba.log
```

Stop following logs with Ctrl+C; this does not stop FastAPI in its separate terminal. On Windows, use `Get-Content logs/nba.log -Wait`. For debug cache events on macOS/Linux:

```bash
NBA_LOG_LEVEL=DEBUG python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Save machine-readable test results locally with:

```bash
python -m pytest -q --junitxml=logs/test-results.xml
```

On Dec 3, this command passed all **96 cases**, including five logging cases. This is evidence of automated checks, not confirmation of a teammate's reproduction or a completed personal test exercise.

## Repository layout

```text
api/
  main.py                 FastAPI entry point and readiness endpoint
  catalog.py              Shared season and player-selector endpoints
  comparison.py           Cached two-player season comparison endpoint
  leaderboards.py         Cached top-10 players for one statistic after a games filter
  standings.py            Cached conference standings ordered by win percentage
  storage.py              SQLite initialization and read-only SQL helper
  cache.py                Shared bounded TTL response cache
  schema.sql              Team and player table definitions
ui/
  app.py                  Streamlit entry point and connection diagnostics
  comparison.py           Player selectors, grouped bars, and statistics table
  leaderboards.py         Statistic picker, games slider, labeled bars, and leaderboard table
  standings.py            Conference filter, win-percentage bars, and standings table
  api_client.py           Shared HTTP JSON client with timeout
  data_info.py            Shared season and snapshot attribution caption
scripts/
  init_db.py              Create empty SQLite tables
  prepare_data.py         Verify snapshots and rebuild cleaned CSVs
  import_data.py          Validate CSVs and atomically import seasons
data/
  manifest.json           Source URLs, license, row counts, and SHA-256 checksums
  source/                 Committed original CSV snapshots
  processed/              Committed canonical team and player CSVs
  templates/              Canonical CSV headers
tests/
  test_foundation.py      Schema, readiness, and UI failure checks
  test_shared_data.py     Validation, multi-season preparation, repeat imports, rollback, and snapshot checks
  test_multi_season.py    Four-season API/cache results and all three UI season selectors
  test_shared_api.py      Selectors, cache hits, expiration, capacity, and concurrency
  test_logging.py         File output, request errors, cache events, and query omission
  test_comparison.py      Comparison results, validation, SQL binding, and caching
  test_comparison_ui.py   Player selection, displayed values, chart, and failure states
  test_leaderboards.py    Games threshold, top-10 ordering, tie-breaks, validation, and caching
  test_leaderboards_ui.py Leaderboard controls, chart, table, and error states
  test_standings.py       Conference filtering, win percentage, tie order, validation, and caching
  test_standings_ui.py    Conference changes, displayed values, tie note, and failure states
docs/
  jinghao-demo.md          Feature walkthrough, rehearsal notes, and personal test exercise
requirements.txt          Pinned Python dependencies
```

Reimport after pulling this dataset expansion, then restart FastAPI to discard old cached season lists. The importer replaces all four supplied seasons in one transaction and preserves any custom seasons already stored; use a fresh database for exactly this four-season snapshot.

The comparison, leaderboard, and standings routers are registered in `api/main.py`, with all three UI sections rendered in `ui/app.py`. Feature UI sections live under `ui/`. Shared fixes can go directly to `main` after validation; new feature work follows the branch/review workflow below.

## Data preparation and agreed fields

Source attribution is **BoxScore Lab, data retrieved Dec 8, 2026, underlying statistics from NBA Stats / NBA.com**. The provider publishes the CSVs under **CC BY 4.0**. This project keeps the source snapshots and derives per-game averages and conference labels. [Source and reuse terms](https://boxscorelab.com/downloads/), [provider methodology](https://boxscorelab.com/methodology/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

| Completed season | Team records | Player records | Source files in `data/source/` |
| --- | --- | --- | --- |
| 2022–23 | 30 | 539 | `2022-23-team-standings.csv`, `2022-23-player-season-totals.csv` |
| 2023–24 | 30 | 572 | `2023-24-team-standings.csv`, `2023-24-player-season-totals.csv` |
| 2024–25 | 30 | 569 | `2024-25-team-standings.csv`, `2024-25-player-season-totals.csv` |
| 2025–26 | 30 | 582 | `2025-26-team-standings.csv`, `2025-26-player-season-totals.csv` |
| Total | 120 | 2,262 | Eight committed CSVs |

`data/manifest.json` records the four included seasons, each file's table and season, download URLs, retrieval date, and exact SHA-256 hashes. Preparation requires one team file and one player file per declared season and rejects files whose rows belong to a different season; file order does not determine table type. The preparation script verifies hashes and row counts before converting the snapshots. The committed cleaned files let teammates import and develop offline after installing dependencies.

| SQLite table | Fields | Uniqueness |
| --- | --- | --- |
| `teams` | `season`, `team_id`, `team_name`, `conference`, `wins`, `losses` | `(season, team_id)` |
| `players` | `season`, `player_id`, `player_name`, `games_played`, `points_per_game`, `rebounds_per_game`, `assists_per_game` | `(season, player_id)` |

Preparation renames source `team` to `team_id`, adds an explicit East/West mapping for all 30 teams, and derives each player's per-game values from season totals divided by games played. Keep full precision in SQLite and round when displaying values. Within each season, every team has 82 games, each conference has 15 teams, and wins and losses each sum to 1,230.

The source has one combined season row per player, including traded players. Player names are unique within each season in this snapshot. The same name gets the same ID across seasons; `(season, player_id)` keeps the records separate. Because the source does not supply NBA player IDs, preparation creates a deterministic `bsl_` ID from the first 16 hexadecimal characters of the player name's UTF-8 SHA-256 hash. These IDs are snapshot identifiers. A future source with duplicate names will require an updated identity mapping. The importer rejects duplicate keys. Preserve Unicode names such as Luka Dončić.

Derive team win percentage as `wins / (wins + losses)`. Import validation rejects missing fields, invalid season labels, negative counts, zero games played, non-finite averages, duplicate keys, and mismatched seasons between the files. Both files are validated before any data replacement. Import uses one transaction for both tables, preserves other seasons, and rolls back the replacement if a database operation fails.

To rebuild cleaned files from the committed source snapshots and reimport them, run the following commands from the repository root.

```bash
python -m scripts.prepare_data
python -m scripts.import_data
```

To restore the exact source snapshots from their URLs, use the optional download command. It verifies the pinned hashes before writing files and reports an error if the upstream contents have changed. The committed snapshots remain available for reproduction.

```bash
python -m scripts.prepare_data --download
```

Custom canonical files can be imported with explicit paths.

```bash
python -m scripts.import_data --teams PATH_TO_TEAMS_CSV --players PATH_TO_PLAYERS_CSV
```

The import also accepts `--database PATH` or the shared `NBA_DB_PATH` environment variable. Restart FastAPI after importing changed data.

## Feature API contracts and acceptance checks

The comparison, leaderboard, and standings endpoints are implemented. Agree on any JSON field changes before updating the UI.

| Feature | Request | Response content | Acceptance checks |
| --- | --- | --- | --- |
| Standings | `GET /standings?season=2024-25&conference=East` | Season, selected conference, ordered teams with wins, losses, and win percentage | Filter correctly, calculate percentages correctly, order descending by percentage, break ties by team name. Describe this as statistical ordering when ties occur. |
| Leaderboards | `GET /leaderboards?season=2024-25&metric=points_per_game&min_games=20` | `season`, `metric`, `min_games`, and an `items` array of up to 10 players with `player_id`, `player_name`, `games_played`, and the selected metric | Whitelist the three metrics, apply games threshold before ranking, sort descending with player ID as a tie-breaker. |
| Comparison | `GET /comparison?season=2024-25&player_a=ID_A&player_b=ID_B` | `season` and a `players` array in the requested A/B order, with IDs, names, games played, and the three per-game metrics | Return the selected players' values, reject duplicate selections, and report unknown player IDs. |

Shared selectors are implemented. `GET /seasons` returns `{"items": ["2025-26", "2024-25", "2023-24", "2022-23"]}`. `GET /players?season=2024-25` returns `{"season": "2024-25", "items": [{"player_id": "...", "player_name": "..."}]}` with names ordered alphabetically. Use these IDs in the comparison request. Missing or malformed season parameters produce 422 and unknown seasons produce 404. Database failures produce 503.

Use `api.storage.fetch_rows(sql, parameters)` for read-only SQLite queries with bound values. Whitelist metric identifiers before choosing a SQL column. Use `ui.api_client.fetch_json(endpoint, params)` for UI requests. The client applies a five-second timeout, raises HTTP errors, and validates that JSON is an object. Each feature UI should catch these errors and display a useful message.

The comparison endpoint returns 422 for duplicate or blank player selections, 404 for an unknown season or selected player, and 503 when the database is unavailable. Values preserve stored precision. Its endpoint tests verify exact values, selection order, season isolation, cache hits, swapped/different selections, and refresh at the 300-second TTL boundary. A live HTTP check also compared LeBron James and Stephen Curry against their SQLite records.

Use FastAPI validation for invalid choices, invalid numbers, and malformed requests. Return 404 for an unknown season or selected player, and an empty items list for valid filters with zero qualifying results. The UI should explain empty results, connection failures, timeouts, and API validation errors. Keep HTTP request timeouts explicit.

## Shared API caching

`api/cache.py` implements a thread-safe, process-local response cache with a **300-second TTL** and a maximum of **256 entries**. `/seasons`, `/players`, `/comparison`, `/standings`, and `/leaderboards` use it after request validation and default handling.

```python
from api.cache import query_cache_key, response_cache

key = query_cache_key("standings", season=season, conference=conference)
result = response_cache.get_or_compute(key, calculate_standings)
```

The key helper includes the database path, endpoint name, and all supplied parameters sorted by name. Include every parameter that changes the result. For leaderboards, include season, metric, and minimum games. For comparisons, include season and both selected player IDs.

The cache reuses successful results, isolates parameter combinations, recomputes expired entries, and returns copied values. Errors are retried on the next request. Concurrent requests for the same key reuse one calculation. `/health` always reads current row counts. Run one API process for this local application and restart it after replacing database contents. `response_cache.clear()` is available for future in-process writes, and must run after a successful data-changing transaction.

Tests in `tests/test_shared_api.py` verify hits, key isolation, exact TTL expiration, explicit clearing, mutation isolation, capacity eviction, error retries, and concurrent requests. Analysis-endpoint integration with this helper is part of each owner's feature work.

## Reusing course work

Use the existing MP1–3 and class exercises when their behavior fits the NBA task. Keep the shared repository runnable on its own by bringing adapted code and required dependencies into this project.

| Course material in the local DS3500 folder | What to adapt | Owner |
| --- | --- | --- |
| `class-exercise/class8_src/` and `class-exercise/class10_data_validator.py`, plus relevant MP1 validation functions | Required-column checks, numeric cleaning, duplicate handling, and import validation | Zexian, with Sebastian checking team fields |
| `class-exercise/class12_14/`, plus relevant MP2 code | FastAPI validation, error responses, request handling, and logging | Each feature owner |
| `class-exercise/class16_18/check_storage.py` and `main.py`, plus relevant MP3 code | SQLite queries, parameter-aware cache keys, TTL expiration, and invalidation | Jinghao coordinates shared cache, each owner adapts their query |
| `class-exercise/class20_21/api_client.py`, `streamlit_app.py`, and `chart_examples.py` | HTTP requests with parameters and timeouts, Streamlit controls, and charts | Each feature owner |

The starter HTTP check follows the class exercise's `requests.get` → `raise_for_status` → JSON pattern. Apply the same flow to each analysis endpoint. Record substantial adaptations in the feature PR and explain the new NBA behavior and tests.

Jinghao's player-comparison feature includes two API-backed player selectors, HTTP requests, SQLite lookup, grouped bars and a table, cache integration, and automated feature coverage. His personal test authorship/explanation remains an open checklist item. Shared cache work also supports the other two endpoints.

## Development workflow

1. **Start from `main`.** Follow quick start, import the shared data, and confirm your assigned feature.
2. **Build your feature.** Each member uses one feature branch for their API, UI, chart, cache integration, and personal tests. Open a PR and obtain another member's review before merging, as required by the assignment.
3. **Maintain the shared project on `main`.** Shared setup, documentation, small fixes, and configuration updates can be committed directly to `main`. Pull before editing, use specific commit messages, and run relevant checks when behavior changes.
4. **Integrate and demonstrate.** Check all three features together on the presentation computer. Each member demonstrates and explains their own feature. Submit the progress report, demo-testing form, and final repository link on the dates below, and complete the contribution table.

### Feature tests owned by each member

| Owner | Test file | Minimum useful behavior to test |
| --- | --- | --- |
| Sebastian | `tests/test_standings.py` | With known East/West fixtures, return only the chosen conference with correct win percentages and ordering. |
| Zexian | `tests/test_leaderboards.py` | Exclude a high-scoring player below the games threshold and verify the selected metric's descending top-10 ordering. |
| Jinghao | `tests/test_comparison.py` | Verify both selected players' three metrics and reject missing or identical player selections. |

Each member must personally write at least one test for their new feature and be able to explain it. Add empty-result and invalid-input tests as appropriate. Infrastructure tests are shared setup evidence. Run `python -m pytest -q` before each PR.

### Jinghao's comparison feature checklist

The common player catalog, database query helper, HTTP client, and cache are ready to reuse. The comparison API, UI, chart, and automated tests are implemented. Test walkthrough and demonstration preparation remain.

- [x] Implement the two-player SQLite query and comparison API response.
- [x] Add player selectors and send the selected IDs through the HTTP client.
- [x] Display grouped bars and a table for the three per-game statistics.
- [x] Integrate comparison parameters with the shared cache and validate invalid selections.
- [x] Enter and run the guided comparison test; a passing local result was shared Dec 3.
- [ ] Independently adapt and explain a comparison test to complete the personal requirement; current coverage is 13 API cases and 11 UI cases.
- [x] Open [comparison PR #1](https://github.com/ChinYasukou/ds3500-final-project/pull/1).
- [x] Obtain Sebastian's review on PR #1 and address his error-handling feedback.
- [x] Obtain [Sebastian's follow-up review](https://github.com/ChinYasukou/ds3500-final-project/pull/1#pullrequestreview-6115171886) and merge PR #1.
- [x] Prepare a written comparison walkthrough and rehearsal guide.
- [ ] Rehearse the live demonstration.

### Sebastian's standings feature checklist

`GET /standings?season=2024-25&conference=East` returns `{"season", "conference", "items": [...]}`. Each item has `team_id`, `team_name`, `conference`, `wins`, `losses`, and a full-precision `win_pct = wins / (wins + losses)`. `conference` accepts `East`, `West`, or `All` and defaults to `All`. Teams are ordered by win percentage, then alphabetically by team name. There is no rank field because tied teams, such as DEN, LAC, and LAL at 50-32, follow a statistical ordering rather than the NBA's official tiebreakers. When any teams share a win percentage, the UI adds a caption saying so. Invalid seasons or conferences return 422, unknown seasons return 404, valid filters without teams return an empty `items` list, and database failures return 503. Responses are cached by season and conference.

- [x] Implement the conference-filtered SQLite query and standings API response.
- [x] Add season and conference controls and send them through the HTTP client.
- [x] Display win-percentage bars with a 0.500 reference line and a standings table.
- [x] Integrate season and conference with the shared cache and validate invalid filters.
- [x] Personally write and explain `test_east_conference_ordering_and_win_percentage` in `tests/test_standings.py`.
- [x] Open [standings PR #2](https://github.com/ChinYasukou/ds3500-final-project/pull/2).
- [x] Obtain [Jinghao's review](https://github.com/ChinYasukou/ds3500-final-project/pull/2#pullrequestreview-6115009414) and merge into `main`.
- [ ] Prepare the live demonstration.

### Zexian's leaderboards feature checklist

`GET /leaderboards?season=2024-25&metric=points_per_game&min_games=20` returns `{"season", "metric", "min_games", "items": [...]}`. Each item has `player_id`, `player_name`, `games_played`, and the full-precision value of the selected metric under its own name, such as `points_per_game`. `metric` accepts `points_per_game`, `rebounds_per_game`, or `assists_per_game` and defaults to `points_per_game`. `min_games` must be at least 1 and defaults to 20. The games filter runs before ranking, so a high average from only a few games cannot take a top-10 spot. Players are ordered by the selected metric from highest to lowest, then by `player_id`, and only the top 10 are returned. Invalid seasons, metrics, or thresholds return 422, unknown seasons return 404, valid filters without players return an empty `items` list, and database failures return 503. Responses are cached by season, metric, and minimum games.

- [x] Review the prepared player data and import rules: 569 players, no missing values or duplicate IDs, SQLite matches `data/processed/players.csv`, and every per-game value equals the season total divided by games played.
- [x] Implement the games-filtered SQLite query and leaderboard API response.
- [x] Add season, statistic, and minimum games controls and send them through the HTTP client.
- [x] Display a labeled top-10 bar chart and a leaderboard table.
- [x] Integrate season, metric, and minimum games with the shared cache and validate invalid inputs.
- [x] Write (with AI assistance, as allowed by the instructor) and explain `test_games_threshold_excludes_low_game_scorer_and_orders_top_10` in `tests/test_leaderboards.py`.
- [x] Open [leaderboards PR #3](https://github.com/ChinYasukou/ds3500-final-project/pull/3).
- [x] Obtain Jinghao's review and merge into `main` through PR #3.
- [ ] Prepare the live demonstration.

### Git collaboration and commit messages

Use the same shared repository. Choose the workflow that fits the change.

| Change | Workflow |
| --- | --- |
| Shared setup, README updates, small fixes, or configuration changes | Pull `main`, make and check the change, commit, and push directly to `main`. |
| Each member's new project feature | Develop on a feature branch, include a personal test, open a PR, obtain teammate review, and merge into `main`. |

For a README update, the direct workflow is as follows. Pull before making edits and stage the files you changed.

```bash
git switch main
git pull --ff-only origin main
# Edit README.md and check the changes.
git add README.md
git commit -m "Clarify the database setup instructions"
git push origin main
```

For a new feature, follow the same branch-and-review workflow used by the three merged feature PRs. The example below uses a new branch name:

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/your-feature
# Implement and test the feature, then stage the specific files changed.
git add PATH_TO_CHANGED_FILES
git commit -m "Describe the completed feature change"
git push -u origin feature/your-feature
```

Include entry-point edits when registering the feature. Open a PR to `main` with the feature summary and test results, then have the assigned teammate review it before merging. Keep fixes to an in-progress feature on that feature's branch. Everyone pulls the latest `main` before starting new work.

Write commits that describe concrete completed work. Suitable examples include the following.

- `Add validation and a repeatable import for team and player data`
- `Filter the player leaderboard by games played and selected statistic`
- `Compare two players across points, rebounds, and assists`
- `Test conference filtering and win percentage ordering`
- `Cache repeated API queries for five minutes`
- `Document data setup and link each member's feature and tests`

## Timeline and submissions

Dates are in 2026, Eastern Time. Internal targets below are proposed team working dates. Confirm the assigned presentation date and time limit in Canvas.

| Date | Deliverable | Owner |
| --- | --- | --- |
| Nov 25–27 | Pull the shared setup from main, confirm assignments and API fields | All three |
| Nov 28–30 | Reproduce the shared setup and implement individual feature queries and tests | Each member owns their feature |
| Dec 1 | All three features merged; initial combined suite passed 90 cases | Completed by the team |
| Dec 2–3 | Independent teammate reproduction, personal test walkthroughs, and rehearsal preparation | All three, Jinghao coordinates |
| **Dec 4** | **Progress Report, 100 points.** One team form with submitter details, member names, and a publicly accessible repository link; submitted Dec 1; receipt and repository link verified | Jinghao proposed submitter, all review |
| Dec 5–6 | Clean-environment setup and presentation rehearsal on the actual demo computer | All three |
| **Day before the assigned presentation** | **Demo Testing, 50 points.** Canvas currently opens the assignment Dec 4 at 10 a.m. and lists Dec 11 at 5 p.m.; confirm the assigned presentation and any earlier testing deadline when it opens | Jinghao coordinates, all test |
| **Dec 8 or Dec 11** | **Live presentation, 250 points.** Each member demonstrates their own feature | All three |
| **Dec 14** | **Final Deliverable, 300 points.** Push final code and submit one accessible GitHub repository link | Jinghao proposed submitter, all verify |
| **Dec 14** | **Peer Evaluation, 800 default points.** Follow the overview's confidential reporting process for contribution or collaboration concerns | Each member |

The Team Formation Survey was due Nov 20 and is worth 100 points. Overall project milestones total 1,600 points. Canvas provides the actual submission forms and assigned presentation schedule. Prepare for the earlier Dec 8 presentation until the schedule is confirmed.

Jinghao's [feature walkthrough and rehearsal notes](docs/jinghao-demo.md) include an English speaking draft, code references, and the guided comparison test and its explanation. The draft is prepared; personal completion and rehearsal remain open.

### Presentation run-through

- Jinghao introduces the user questions and explains Streamlit → HTTP → FastAPI → SQLite plus caching.
- Sebastian selects a conference, shows team records and the win-percentage chart, and explains the calculation and tie ordering.
- Zexian switches the leaderboard metric and minimum games threshold, and explains why the leaders can change.
- Jinghao selects two players, compares the three statistics, and explains the effect of different games played and roles.
- Each member explains their implementation and test. Collectively explain the four completed seasons, within-season comparisons, snapshot date, and the limits of comparing players using only per-game averages.

## Final handoff checklist and contribution evidence

The Nov 23 project overview allocates the final repository's 300 points to **individual contributions and collaboration (200)**, **code organization and reliability (50)**, and **README/reproducibility (50)**. Integrated feature functionality is evaluated in the live presentation. Preserve actual commits, branches, PRs, peer reviews, and tests throughout development.

| Member | Implemented new feature | Actual test path/case | Feature PR | Teammate review |
| --- | --- | --- | --- | --- |
| Jinghao Shen | Player comparison API, selectors, grouped chart, and table implemented | `tests/test_comparison.py::test_comparison_returns_selected_season_and_request_order` checks metrics and A/B order; personal test authorship and explanation remain to be completed | [#1](https://github.com/ChinYasukou/ds3500-final-project/pull/1) | [Sebastian approved](https://github.com/ChinYasukou/ds3500-final-project/pull/1#pullrequestreview-6115171886) Nov 30; [Zexian also reviewed](https://github.com/ChinYasukou/ds3500-final-project/pull/1#issuecomment-7420384758) and reported a local UI check |
| Sebastian Brookes | Team standings API, conference filter, win-percentage chart, and table implemented | `tests/test_standings.py::test_east_conference_ordering_and_win_percentage`, plus `tests/test_standings.py` and `tests/test_standings_ui.py` | [#2](https://github.com/ChinYasukou/ds3500-final-project/pull/2) | [Jinghao approved](https://github.com/ChinYasukou/ds3500-final-project/pull/2#pullrequestreview-6115009414) and merged Nov 30 |
| Zexian Li | Player leaderboard API, statistic and minimum-games controls, labeled bar chart, and table implemented | `tests/test_leaderboards.py::test_games_threshold_excludes_low_game_scorer_and_orders_top_10` checks the games threshold and top-10 ordering, plus `tests/test_leaderboards.py` and `tests/test_leaderboards_ui.py` | [#3](https://github.com/ChinYasukou/ds3500-final-project/pull/3) | [Jinghao reviewed](https://github.com/ChinYasukou/ds3500-final-project/pull/3#issuecomment-7324704155); [follow-ups closed](https://github.com/ChinYasukou/ds3500-final-project/pull/3#issuecomment-7325063329), merged Dec 1 |

- [x] Three new features beyond MPs 1–3 are implemented in one application.
- [x] Streamlit uses HTTP to request API analysis and displays returned results.
- [x] API analysis queries persistent SQLite records.
- [x] API response caching uses all effective parameters and verified TTL behavior.
- [x] Data validation, API errors, and UI failure/empty states are handled.
- [x] Each feature has automated tests and an identified owner; guided/assisted work is described in the individual checklists.
- [ ] Confirm Jinghao's test explanation before closing the personal test requirement.
- [x] Each feature has its owner's branch commits, a PR, and review by another team member.
- [x] Zexian recorded his comparison-review participation in the README on Dec 1.
- [x] Link [Zexian's comparison review](https://github.com/ChinYasukou/ds3500-final-project/pull/1#issuecomment-7420384758); he reported 95 passing tests and a successful local comparison UI check at the version he reviewed.
- [x] README contains verified data attribution, download/import, setup, launch, and test instructions.
- [x] Contribution table links actual features, tests, PRs, and reviews.
- [ ] A teammate reproduces the application on the presentation computer.
- [x] Progress Report submitted; Google Forms receipt verified Dec 1 at 3:41 p.m. Eastern.
- [x] Demo Testing submitted and live presentation completed, as reported by Jinghao.
- [ ] Final repository link submitted for the Final Deliverable.

Project requirements are based on the course's **Final Project Overview**, updated Nov 23, 2026. The PDF is distributed through the course. Confirm subsequent changes and submission details in Canvas.

Dec 3 check: the guided example `tests/test_comparison.py::test_swapping_players_keeps_their_statistics` is saved and passes, checking reversed selection order and the correct scoring average for each player. All 96 tests pass. Jinghao's independent modification and explanation remain open.
