# NBA Interactive Dashboard

DS3500 final project · Team 29 · Interactive Visualization track

An application for basketball fans to compare players, explore team standings and player leaders, replay standings through a season, and compare a team across four completed NBA regular seasons (2022–23 through 2025–26).

A Streamlit dashboard sends HTTP requests to a FastAPI server. The server queries a SQLite database built from committed NBA data snapshots, caches repeated analyses, and returns JSON that Streamlit renders as charts and tables.

[Team features](#team-features-and-contribution-evidence) · [Setup and launch](#run-the-application-locally) · [Tests](#run-the-tests) · [Data](#data-source-and-preparation) · [API](#api-endpoints) · [Caching](#api-response-caching) · [Limitations](#limitations)

## Current status

All five dashboard tabs are available on `main`. The interface improvements, Season Replay, and Team Trends were merged on Dec 10, 2026 in [commit `8c1afda`](https://github.com/ChinYasukou/ds3500-final-project/commit/8c1afda49ed58edb6509cb7235700c1b47134cd7). The application runs locally using two services; see [setup and launch](#run-the-application-locally).

- [x] Original three member features and teammate review records
- [x] Four completed seasons, shared data import, API caching, and logging
- [x] Tabbed interface and player comparison summary cards
- [x] Season Replay with date controls, playback, and team rank histories
- [x] Team Trends with season filters, scoring/rank charts, and CSV export
- [x] 143 automated tests passing after the merge

These checks describe the repository implementation, not the status of the final Canvas submission.

## Team features and contribution evidence

Each member implemented, tested, and demonstrated one new feature beyond MPs 1–3. All three features run together in one application on `main`.

| Member | New feature | User action and result | Personal test | Feature branch and PR | Teammate review |
| --- | --- | --- | --- | --- | --- |
| Jinghao Shen | Player comparison | Select two players and compare points, rebounds, and assists per game in grouped bars and a table. | `tests/test_comparison.py::test_swapping_players_keeps_their_statistics` | `feature/player-comparison`, [PR #1](https://github.com/ChinYasukou/ds3500-final-project/pull/1) | [Sebastian approved](https://github.com/ChinYasukou/ds3500-final-project/pull/1#pullrequestreview-6115171886) before the Nov 30 merge; [Zexian also reviewed](https://github.com/ChinYasukou/ds3500-final-project/pull/1#issuecomment-7420384758) |
| Sebastian Brookes | Team standings | Select East, West, or all teams and view wins, losses, win percentage, and a win-percentage bar chart. | `tests/test_standings.py::test_east_conference_ordering_and_win_percentage` | `feature/team-standings`, [PR #2](https://github.com/ChinYasukou/ds3500-final-project/pull/2) | [Jinghao approved](https://github.com/ChinYasukou/ds3500-final-project/pull/2#pullrequestreview-6115009414) before the Nov 30 merge |
| Zexian Li | Player leaderboards | Select points, rebounds, or assists per game and a minimum games played threshold to view the top 10 players. | `tests/test_leaderboards.py::test_games_threshold_excludes_low_game_scorer_and_orders_top_10` | `feature/player-leaderboards`, [PR #3](https://github.com/ChinYasukou/ds3500-final-project/pull/3) | [Jinghao reviewed](https://github.com/ChinYasukou/ds3500-final-project/pull/3#issuecomment-7324704155) before the Dec 1 merge; [follow-ups closed](https://github.com/ChinYasukou/ds3500-final-project/pull/3#issuecomment-7325063329) |

Notes on the evidence:

- **PR #3** was opened from Jinghao's GitHub account on Zexian's behalf. The five feature commits on `feature/player-leaderboards` are authored by Zexian. Jinghao reviewed the PR in comments before merging rather than with a formal GitHub approval, and added one follow-up commit for leaderboard error details. Zexian [reviewed that follow-up commit](https://github.com/ChinYasukou/ds3500-final-project/pull/3#issuecomment-7329467629) after the merge.
- **Jinghao's personal test** was entered and run by Jinghao on Dec 3 from a guided example. It checks that reversing the selection order keeps each player's own statistics.
- **Zexian's personal test** was written with AI assistance, as allowed by the instructor, and explained by Zexian.
- **Shared work** (application shell, data import, selector endpoints, HTTP client, cache, and logging) is separate from the three individual features. The four-season expansion was developed on `feature/completed-season-selection` by Jinghao and Sebastian and [approved by Zexian](https://github.com/ChinYasukou/ds3500-final-project/pull/4) before merging through PR #4.

Each member also owns the broader test files for their feature:

| Feature | API tests | UI tests |
| --- | --- | --- |
| Player comparison (Jinghao) | `tests/test_comparison.py` (13 cases) | `tests/test_comparison_ui.py` (13 cases) |
| Team standings (Sebastian) | `tests/test_standings.py` (11 cases) | `tests/test_standings_ui.py` (15 cases) |
| Player leaderboards (Zexian) | `tests/test_leaderboards.py` (16 cases) | `tests/test_leaderboards_ui.py` (12 cases) |

### Feature details

**Team standings (Sebastian).** `GET /standings?season=2024-25&conference=East` returns `{"season", "conference", "items": [...]}`. Each item has `team_id`, `team_name`, `conference`, `wins`, `losses`, and a full-precision `win_pct = wins / (wins + losses)`. `conference` accepts `East`, `West`, or `All` and defaults to `All`. Teams are ordered by win percentage, then alphabetically by team name. There is no rank field because tied teams, such as DEN, LAC, and LAL at 50-32 in 2024–25, follow a statistical ordering rather than the NBA's official tiebreakers. When any teams share a win percentage, the UI adds a caption saying so. The chart draws a dashed reference line at 0.500.

**Player leaderboards (Zexian).** `GET /leaderboards?season=2024-25&metric=points_per_game&min_games=20` returns `{"season", "metric", "min_games", "items": [...]}`. Each item has `player_id`, `player_name`, `games_played`, and the full-precision value of the selected metric under its own name. `metric` accepts `points_per_game`, `rebounds_per_game`, or `assists_per_game` and defaults to `points_per_game`. `min_games` must be at least 1 and defaults to 20. The games filter runs before ranking, so a high average from only a few games cannot take a top-10 spot. Players are ordered by the selected metric from highest to lowest, then by `player_id`. The UI slider runs from 1 to 82.

**Player comparison (Jinghao).** `GET /comparison?season=2024-25&player_a=ID_A&player_b=ID_B` returns `season` and a `players` array in the requested A/B order, with IDs, names, games played, and the three per-game metrics. The UI starts with LeBron James and Stephen Curry, and the second selector excludes the first selected player. Duplicate or blank selections return 422 and unknown players return 404.

## Architecture

```text
Verified source files -> validation/import script -> SQLite
                                                     ^
                                                     |
Streamlit controls -> HTTP requests -> FastAPI -> SQL + analysis/cache
        ^                                 |
        |----------- JSON results --------|
```

The API owns database access and analysis. Streamlit requests results over HTTP and renders them. Validation, logging, error handling, SQL, and cache patterns were adapted from MPs 1–3 to the NBA fields. Both services run locally.

## Run the application locally

This repository contains the application code, not a hosted public website. The Streamlit dashboard opens only while the local API and Streamlit processes are running. No NBA API key is required: the app uses the committed four-season snapshot imported into SQLite.

### First-time setup (macOS or Linux)

Install Python 3.14 and Git first. Python 3.14 is the version used to verify the pinned dependencies. In Terminal, choose the parent directory where you want to keep the project, then run:

```bash
git clone https://github.com/ChinYasukou/ds3500-final-project.git
cd ds3500-final-project
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.import_data
python -m scripts.import_games
python -m pytest -q
```

If `python3` already reports Python 3.14, it can replace `python3.14` above. The season-total import creates `data/nba.sqlite3` from the committed processed files and should report **120 teams and 2,262 players** (season records, not unique people or franchises). The game import adds **9,840 team-game rows across four seasons**; each matchup has one row per team. The test suite should report **143 passed**. The virtual environment and generated database stay local and are excluded from Git. Run all project commands from the repository root, the folder containing `README.md` and `requirements.txt`.

For Windows PowerShell, use `py -3.14 -m venv .venv` and `.\.venv\Scripts\Activate.ps1` instead of the environment creation/activation commands above. The remaining `python -m ...` commands are the same. If activation is unavailable, call `.\.venv\Scripts\python.exe` directly in place of `python`.

### Start the services

Keep **two terminals** open, both in the repository root with the virtual environment activated (`source .venv/bin/activate`).

**Terminal 1 — FastAPI backend**

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Wait for `Application startup complete`. Leave this terminal running.

**Terminal 2 — Streamlit frontend**

```bash
python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8501
```

Open **<http://localhost:8501>** in a browser. Leave both terminals running while using the dashboard.

| Address | Purpose |
| --- | --- |
| <http://localhost:8501> | The interactive dashboard |
| <http://127.0.0.1:8000/docs> | FastAPI's interactive endpoint documentation |
| <http://127.0.0.1:8000/health> | Database readiness and row counts |

For a successful connection, `/health` returns `{"status":"ok","teams":120,"players":2262}`.

If you pull changes later, reinstall requirements if they changed and run `python -m scripts.import_data` if the committed dataset changed. Reimporting replaces the supplied seasons in one transaction; run `python -m scripts.import_games` afterward, then restart FastAPI to clear its process-local cache. Importing season totals clears replay records for those seasons to prevent stale data.

### Check the dashboard features

Use the **Player Comparison**, **Team Standings**, **Leaderboards**, **Season Replay**, and **Team Trends** tabs. Each tab keeps its own season and filters. The comparison shows blue/orange player cards with per-game values and signed differences (this player minus the other player); differences are descriptive, not an overall player rating. Comparison, standings, and leaderboard charts show value labels directly; trend charts provide hover details.

1. **Player comparison:** select a completed season (2025–26 is the default); the section starts with LeBron James and Stephen Curry. Search/select another player and confirm that both the grouped bars and statistics table update. The second selector excludes the first player.
2. **Team standings:** select a season, then switch between All, East, and West. The chart/table should contain 30 teams for All or 15 for one conference, ordered by win percentage. The dashed line marks 0.500; equal percentages follow alphabetical ordering rather than official NBA tiebreakers.
3. **Player leaderboards:** select a season, then choose points, rebounds, or assists per game, then adjust minimum games (1–82, default 20). The chart and table show up to 10 qualifying players, sorted by the selected statistic.
4. Switch each section through 2025–26, 2024–25, 2023–24, and 2022–23. Player catalogs and results follow that section's selected season; the other sections keep their own selection. Data captions show the retrieval date.
5. **Season Replay:** select a season/conference, drag the game-date slider, or use Play/Pause and Start/End. Select up to six teams to follow their rank history. The left chart shows the top 10 on the selected date; expand the full standings table to see all teams.
6. **Team Trends:** choose a team and the seasons to compare, switch between win percentage, scoring, opponent scoring, and league rank, then download the selected table as CSV.
7. In the sidebar, expand **Connection status** and select **Check API and database connection** to confirm the API and SQLite are available.

### Stop, restart, or use different ports

Press **Ctrl+C** in each service terminal to stop it. Closing only the browser tab does not stop the services. Restart FastAPI after backend changes or data imports.

If port 8501 is occupied, use another frontend port, such as `--server.port 8502`, and open the matching address. If port 8000 is occupied, run the API on 8001 and point Streamlit at it:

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
| `NBA_LOG_DIR` | `logs` | Write application logs to another directory |
| `NBA_LOG_LEVEL` | `INFO` | Set `DEBUG` to include cache hit, miss, and expiry events |

Relative database paths resolve from the working directory.

### Troubleshooting

| Symptom | Check or action |
| --- | --- |
| The browser cannot open the dashboard | Confirm Streamlit is running and use the exact port printed in its terminal |
| UI reports a connection failure or timeout | Confirm FastAPI is running; open `/health` and check `NBA_API_URL` |
| HTTP 503 or missing database | From the project root run `python -m scripts.import_data`, then `python -m scripts.import_games`, and restart FastAPI; check `NBA_DB_PATH` |
| Replay unavailable or scoring averages shown as — | Run `python -m scripts.import_games` after the season-total import, then restart FastAPI |
| No seasons or empty tables | Import the committed dataset and verify the health counts |
| HTTP 404 or 422 | Read the displayed API detail and check the selected season or request parameters; inspect `/docs` |
| `ModuleNotFoundError` | Activate this repository's environment and run `python -m pip install -r requirements.txt` |
| `Address already in use` | Stop the previous service in its terminal or choose alternate ports as above |
| `python3.14` is not found | Install Python 3.14 or check whether `python3 --version` already matches |

## Run the tests

```bash
python -m pytest -q
```

The suite has **143 test cases** and passes on the four-season snapshot. To save machine-readable results:

```bash
python -m pytest -q --junitxml=logs/test-results.xml
```

| Test file | Cases | What it covers |
| --- | --- | --- |
| `tests/test_team_trends.py` | 6 | Unique team catalog, chronological records, league-wide ranks, complete-game scoring, validation, and cache isolation |
| `tests/test_team_trends_ui.py` | 4 | Team/season selection, missing scoring, empty filters, and connection errors |
| `tests/test_replay.py` | 7 | Cumulative records, unplayed teams, conference/season cache isolation, validation, and game storage |
| `tests/test_game_import.py` | 10 | Source verification, paired scores, final-record reconciliation, repeat imports, stale-data clearing, and rollback |
| `tests/test_replay_ui.py` | 5 | Date changes, play/pause, elapsed-time guard, end stopping, filters, and missing-data handling |
| `tests/test_foundation.py` | 5 | Schema, readiness, and UI failure checks |
| `tests/test_shared_data.py` | 12 | Validation, multi-season preparation, repeat imports, rollback, and snapshot checks |
| `tests/test_shared_api.py` | 4 | Selectors, cache hits, expiration, capacity, and concurrency |
| `tests/test_logging.py` | 5 | File output, request errors, cache events, and query omission |
| `tests/test_multi_season.py` | 5 | Four-season API/cache results, all three season selectors, and rookie selection reset when switching seasons |
| `tests/test_comparison.py` | 13 | Comparison results, validation, SQL binding, and caching |
| `tests/test_comparison_ui.py` | 13 | Player selection, displayed values, chart, and failure states |
| `tests/test_standings.py` | 11 | Conference filtering, win percentage, tie order, validation, and caching |
| `tests/test_standings_ui.py` | 15 | Conference changes, values, tie note, API error details, non-JSON fallback, and missing error responses |
| `tests/test_leaderboards.py` | 16 | Games threshold, top-10 ordering, tie-breaks, validation, and caching |
| `tests/test_leaderboards_ui.py` | 12 | Leaderboard controls, chart, table, and error states |

Beyond the automated suite, the team checked all three sections together in a live browser session across all four seasons. Leaderboard HTTP checks covered all three metrics at thresholds 1, 20, 70, 82, and 83. A teammate reproduced the original feature setup on the presentation computer. After the Dec 10 enhancements, live browser checks covered replay playback, final-date stopping, team switching, and trend metric switching. All 120 team-season scoring averages were checked against the raw game files, and trend ranks matched the standings endpoint.

## Application logs

FastAPI startup configures timestamped application logs in the terminal and in `logs/nba.log`. Each request records its method, route path, status, and elapsed milliseconds. Database failures are warnings; unexpected request failures record their exception type and still return the original error behavior. Query values, request bodies, and cache keys are omitted from these logs. The file rotates at about 1 MB with three backups, and `logs/` is ignored by Git.

```bash
tail -f logs/nba.log
```

On Windows, use `Get-Content logs/nba.log -Wait`.

## Repository layout

```text
api/
  main.py                 FastAPI entry point and readiness endpoint
  catalog.py              Shared season and player-selector endpoints
  comparison.py           Cached two-player season comparison endpoint
  leaderboards.py         Cached top-10 players for one statistic after a games filter
  standings.py            Cached conference standings ordered by win percentage
  replay.py               Cached standings history reconstructed from team-game results
  team_trends.py          Cross-season records, league ranks, and scoring averages
  storage.py              SQLite initialization and read-only SQL helper
  cache.py                Shared bounded TTL response cache
  logging_setup.py        Terminal and rotating file logging
  schema.sql              Team, player, and team-game table definitions
ui/
  app.py                  Streamlit entry point and connection diagnostics
  comparison.py           Player selectors, grouped bars, and statistics table
  leaderboards.py         Statistic picker, games slider, labeled bars, and leaderboard table
  standings.py            Conference filter, win-percentage bars, and standings table
  replay.py               Date slider, timed playback, current standings and rank history
  team_trends.py          Team/season selection, metric trends, and CSV export
  api_client.py           Shared HTTP JSON client with timeout
  data_info.py            Shared season and snapshot attribution caption
  style.py                Responsive layout and blue/orange comparison card styling
scripts/
  init_db.py              Create empty SQLite tables
  prepare_data.py         Verify snapshots and rebuild cleaned CSVs
  import_data.py          Validate CSVs and atomically import seasons
  import_games.py         Verify and import game snapshots, reconciled to season totals
data/
  manifest.json           Season-total source URLs, license, counts, and checksums
  game_manifest.json      Separate game-result source dates, counts, and checksums
  source/                 Committed original CSV snapshots
  processed/              Committed canonical team and player CSVs
  templates/              Canonical CSV headers
tests/                    Automated tests (see the table above)
requirements.txt          Pinned Python dependencies
```

## Data source and preparation

Source attribution is **BoxScore Lab, underlying statistics from NBA Stats / NBA.com**. Season totals were retrieved Dec 8, 2026; team-game results were retrieved Dec 10, 2026. The provider publishes the CSVs under **CC BY 4.0**. This project keeps the source snapshots and derives per-game averages and conference labels. [Source and reuse terms](https://boxscorelab.com/downloads/), [provider methodology](https://boxscorelab.com/methodology/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The dataset covers the **2022–23, 2023–24, 2024–25, and 2025–26 completed regular seasons**. The ongoing 2026–27 season is excluded. All required data is committed to the repository, so no download is needed to run the application.

| Completed season | Team records | Player records | Source files in `data/source/` |
| --- | --- | --- | --- |
| 2022–23 | 30 | 539 | `2022-23-team-standings.csv`, `2022-23-player-season-totals.csv` |
| 2023–24 | 30 | 572 | `2023-24-team-standings.csv`, `2023-24-player-season-totals.csv` |
| 2024–25 | 30 | 569 | `2024-25-team-standings.csv`, `2024-25-player-season-totals.csv` |
| 2025–26 | 30 | 582 | `2025-26-team-standings.csv`, `2025-26-player-season-totals.csv` |
| Total | 120 | 2,262 | Eight season-total CSVs |

Four additional `YYYY-YY-team-game-results.csv` files contain 2,460 team-game rows per season (9,840 total, representing 4,920 matchups). Together with the eight season-total files, the repository contains 12 source CSV snapshots. Their separate retrieval dates and checksums are recorded in the two manifests.

`data/manifest.json` records the four included seasons, each file's table and season, download URLs, retrieval date, and exact SHA-256 hashes. Preparation requires one team file and one player file per declared season, rejects files whose rows belong to a different season, and verifies hashes and row counts before converting the snapshots.

| SQLite table | Fields | Uniqueness |
| --- | --- | --- |
| `teams` | `season`, `team_id`, `team_name`, `conference`, `wins`, `losses` | `(season, team_id)` |
| `players` | `season`, `player_id`, `player_name`, `games_played`, `points_per_game`, `rebounds_per_game`, `assists_per_game` | `(season, player_id)` |
| `team_games` | `season`, `team_id`, `game_date`, `opponent_id`, `points`, `opponent_points` | `(season, team_id, game_date)` |

Preparation renames source `team` to `team_id`, adds an explicit East/West mapping for all 30 teams, and derives each player's per-game values from season totals divided by games played. SQLite keeps full precision and the UI rounds for display. Within each season, every team has 82 games, each conference has 15 teams, and wins and losses each sum to 1,230.

The source has one combined season row per player, including traded players. Because the source does not supply NBA player IDs, preparation creates a deterministic `bsl_` ID from the first 16 hexadecimal characters of the player name's UTF-8 SHA-256 hash. The exact same source name gets the same ID across seasons, and `(season, player_id)` keeps the records separate. Source spelling changes (for example, Jonas Valančiūnas versus Jonas Valanciunas, or Bobby Portis versus Bobby Portis Jr.) produce different IDs for the same person. These IDs are not a cross-season identity mapping; the current features compare players within one season. Player names are unique within each season in this snapshot; a future source with duplicate names would need an updated identity mapping. Unicode names such as Luka Dončić are preserved.

Import validation rejects missing fields, invalid season labels, negative counts, zero games played, non-finite averages, duplicate keys, and mismatched seasons between the files. Both season-total files are validated before any data replacement. Import uses one transaction for both tables, preserves other seasons, and rolls back the replacement if a database operation fails.

To rebuild cleaned files from the committed source snapshots and reimport them:

```bash
python -m scripts.prepare_data
python -m scripts.import_data
python -m scripts.import_games
```

To restore the exact source snapshots from their URLs (optional; the command verifies the pinned hashes before writing files):

```bash
python -m scripts.prepare_data --download
```

Custom canonical files can be imported with explicit paths. The import also accepts `--database PATH` or the `NBA_DB_PATH` environment variable.

```bash
python -m scripts.import_data --teams PATH_TO_TEAMS_CSV --players PATH_TO_PLAYERS_CSV
```

## Season replay

This post-presentation enhancement reconstructs records from **9,840 team-game rows** (2,460 per season), with two rows per matchup. The original team-game CSVs are pinned in `data/game_manifest.json`, retrieved Dec 10, 2026 from [BoxScore Lab](https://boxscorelab.com/downloads/) under CC BY 4.0. Season-total snapshots retain their separate Dec 8 retrieval date.

`python -m scripts.import_games` checks file hashes, row counts, dates, season labels, nonnegative non-tied scores, duplicate team/date keys, and reciprocal opponent scores. It then reconciles every team's game-derived wins and losses against imported final standings before replacing replay rows in one transaction. The existing 120 team-season and 2,262 player-season records are preserved. Run it after each season-total import; custom totals must match the pinned game results.

`GET /standings/history?season=2024-25&conference=East` returns `season`, `conference`, chronologically ordered `dates`, and `frames`. Each frame has `date` and `items`; each item includes the team identity, cumulative wins/losses, games played, win percentage, and statistical rank. Frames include only games through that date. Only game dates appear, so off-days are skipped. Teams with no games have null win percentage and rank. Ranking uses win percentage followed by team name alphabetically, not official NBA tiebreakers; unequal games played can affect early-season ordering.

Playback advances one game date per second using a Streamlit fragment and monotonic clock, pauses when dragging the slider or changing season/conference, and stops at the end. Other interactions do not skip dates. The trend chart includes only dates through the selected frame. If game data is absent, the replay shows an availability message while the original features continue working.

## Team season trends

The **Team Trends** tab compares one franchise across the available completed seasons. Records and win percentage come from season totals. Scoring and opponent-scoring averages come from the team’s game results and are returned only when the game count matches the full season record; missing averages appear as —, never zero. Selecting seasons changes both the chart and CSV export. Summary cards describe the latest selected season.

League ranks are computed against every team in each season before filtering the selected franchise. Equal win percentages are ordered alphabetically, matching the standings view rather than official NBA tiebreakers. The rank chart places rank 1 at the top; each metric uses its own scale. The same stored team ID links a franchise across seasons.

## API endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /teams` | Unique team IDs and latest available names across seasons |
| `GET /teams/history?team_id=BOS` | Chronological team records, league ranks, and complete-game scoring averages |
| `GET /standings/history?season=&conference=` | Cumulative standings and statistical ranks on every game date |
| `GET /health` | Database readiness and current row counts (never cached) |
| `GET /seasons` | `{"items": ["2025-26", "2024-25", "2023-24", "2022-23"]}` |
| `GET /players?season=2024-25` | Player IDs and names for one season, ordered alphabetically |
| `GET /standings?season=&conference=` | Team standings (see [feature details](#feature-details)) |
| `GET /leaderboards?season=&metric=&min_games=` | Top-10 players for one statistic |
| `GET /comparison?season=&player_a=&player_b=` | Two players' per-game statistics |

Error handling is consistent across endpoints. Missing, malformed, or out-of-range parameters return 422 through FastAPI validation. Unknown seasons, players, or teams return 404. Valid filters with zero qualifying results return an empty `items` list. Database failures return 503. SQL queries use bound parameters through `api.storage.fetch_rows`, and metric names are checked against a whitelist before a column is chosen.

The UI calls the API through `ui.api_client.fetch_json`, which applies a five-second timeout, raises HTTP errors, and validates that the response is a JSON object. Each feature section shows a message for empty results or failed requests. Standings and leaderboards include HTTP status and API details with a safe fallback for non-JSON responses; the other sections provide feature-specific guidance.

## API response caching

`api/cache.py` implements a thread-safe, process-local response cache with a **300-second TTL** and a maximum of **256 entries**. `/seasons`, `/players`, `/comparison`, `/standings`, `/standings/history`, `/teams`, `/teams/history`, and `/leaderboards` use it after request validation and default handling.

```python
from api.cache import query_cache_key, response_cache

key = query_cache_key("standings", season=season, conference=conference)
result = response_cache.get_or_compute(key, calculate_standings)
```

**What is cached:** the successful JSON result of each selector and analysis endpoint. The key includes the database path, the endpoint name, and every parameter that changes the result, sorted by name:

| Endpoint | Cache key parameters |
| --- | --- |
| `/teams` | none |
| `/teams/history` | team_id |
| `/seasons` | none |
| `/players` | season |
| `/standings` | season, conference |
| `/standings/history` | season, conference |
| `/leaderboards` | season, metric, min_games |
| `/comparison` | season, player_a, player_b |

**How it expires:** the application does not modify data while running, so entries expire after 300 seconds and are then recomputed from SQLite. When the cache is full, the oldest entries are evicted. Errors are never cached, so a failed request is retried on the next call. Concurrent requests for the same key share one calculation, and callers receive copies so they cannot change cached values. Data is only replaced by the offline import script; restart FastAPI after an import to clear the cache. `response_cache.clear()` is available if in-process writes are added later.

`tests/test_shared_api.py` verifies hits, key isolation, exact TTL expiration, explicit clearing, mutation isolation, capacity eviction, error retries, and concurrent requests. Each feature's API tests also verify that its own parameters produce separate cache entries.

## Reused course work

| Course material | What was adapted |
| --- | --- |
| MP1 and class data-validation exercises | Required-column checks, numeric cleaning, duplicate handling, and import validation |
| MP2 and class FastAPI exercises | Request validation, error responses, request handling, and logging |
| MP3 and class storage exercises | SQLite queries, parameter-aware cache keys, and TTL expiration |
| Class Streamlit exercises | HTTP requests with parameters and timeouts, Streamlit controls, and charts |

The HTTP client follows the class exercise's `requests.get` → `raise_for_status` → JSON pattern.

## Collaboration workflow

Each member developed their feature on its own branch, opened a pull request to `main`, and had it reviewed by another team member (see the [contribution table](#team-features-and-contribution-evidence)). Shared setup, documentation, and small fixes were committed directly to `main` after running the test suite.

## Limitations

- Player comparisons are within a single regular season. Team Trends compares separate season records for the same franchise; it does not pool seasons into one record. All views exclude playoffs.
- Scoring trends require a complete set of team-game results. Missing or incomplete scoring data is shown as —. Cross-season scoring averages are not adjusted for changes in pace or league scoring.
- Player statistics are per-game averages without adjustment for minutes, role, or pace, so they do not show which player is better overall.
- Standings break equal win percentages alphabetically, which is a statistical ordering, not the NBA's official tiebreakers.
- Player IDs come from a hash of the player's name because the source provides no NBA IDs.
- Season totals were retrieved Dec 8, 2026; game results were retrieved Dec 10, 2026. Neither updates automatically.
- Replay ranks are statistical, not official NBA tiebreak rankings. Early-season teams may have played different numbers of games.

Project requirements are based on the course's **Final Project Overview**. Confirm submission details in Canvas.
