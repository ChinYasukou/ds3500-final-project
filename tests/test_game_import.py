"""Verify replay inputs and all-or-nothing game replacement against season totals."""

import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3

import pytest

from api.storage import initialize_database
from scripts.import_data import import_data

ROOT = Path(__file__).resolve().parents[1]


def game_importer():
    assert importlib.util.find_spec("scripts.import_games") is not None, "Game importer is not implemented"
    return importlib.import_module("scripts.import_games")


def test_bundled_games_match_final_season_records_and_repeat_without_duplicates(tmp_path):
    importer = game_importer()
    database = tmp_path / "nba.sqlite3"
    import_data(ROOT / "data/processed/teams.csv", ROOT / "data/processed/players.csv", database)
    for _ in range(2):
        assert importer.import_games(ROOT / "data/source", database) == {"seasons": 4, "team_games": 9840}
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT season, COUNT(*) FROM team_games GROUP BY season ORDER BY season").fetchall() == [(s, 2460) for s in ["2022-23", "2023-24", "2024-25", "2025-26"]]
        mismatches = connection.execute("SELECT t.season, t.team_id FROM teams t JOIN team_games g ON t.season=g.season AND t.team_id=g.team_id GROUP BY t.season,t.team_id HAVING SUM(g.points > g.opponent_points) != t.wins OR SUM(g.points < g.opponent_points) != t.losses").fetchall()
        assert mismatches == []


@pytest.fixture
def small_source(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    database = tmp_path / "nba.sqlite3"
    initialize_database(database)
    with sqlite3.connect(database) as connection:
        connection.executemany("INSERT INTO teams VALUES (?, ?, ?, ?, ?, ?)", [
            ("2024-25", "BOS", "Boston", "East", 1, 0),
            ("2024-25", "NYK", "New York", "East", 0, 1),
        ])
    rows = [
        {"season": "2024-25", "team": "BOS", "game_date": "2024-10-22", "opponent": "NYK", "result": "W", "points": "110", "opponent_points": "100"},
        {"season": "2024-25", "team": "NYK", "game_date": "2024-10-22", "opponent": "BOS", "result": "L", "points": "100", "opponent_points": "110"},
    ]
    path = source / "games.csv"
    manifest = tmp_path / "manifest.json"

    def save(records):
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(records)
        manifest.write_text(json.dumps({"seasons": ["2024-25"], "files": [{"season": "2024-25", "path": str(path), "rows": len(records), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}]}), encoding="utf-8")
    save(rows)
    return source, database, manifest, rows, save


@pytest.mark.parametrize("change", [
    {"season": "2023-24"}, {"game_date": "not-a-date"}, {"points": "100"},
    {"opponent": "XXX"}, {"result": "L"}, {"points": "115"},
])
def test_invalid_games_leave_existing_records_untouched(small_source, change):
    importer = game_importer()
    source, database, manifest, rows, save = small_source
    importer.import_games(source, database, manifest)
    save([rows[0] | change, rows[1]])
    with pytest.raises(ValueError):
        importer.import_games(source, database, manifest)
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*), SUM(points) FROM team_games").fetchone() == (2, 210)


def test_game_import_rejects_checksum_changes(small_source):
    importer = game_importer()
    source, database, manifest, _, _ = small_source
    (source / "games.csv").write_text("modified", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        importer.import_games(source, database, manifest)


def test_game_import_rolls_back_on_database_failure(small_source):
    importer = game_importer()
    source, database, manifest, _, _ = small_source
    importer.import_games(source, database, manifest)
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TRIGGER reject_games BEFORE INSERT ON team_games BEGIN SELECT RAISE(ABORT, 'test failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        importer.import_games(source, database, manifest)
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM team_games").fetchone()[0] == 2


def test_reimporting_season_totals_clears_stale_replay_rows(tmp_path):
    importer = game_importer()
    database = tmp_path / "nba.sqlite3"
    teams, players = ROOT / "data/processed/teams.csv", ROOT / "data/processed/players.csv"
    import_data(teams, players, database)
    importer.import_games(ROOT / "data/source", database)
    import_data(teams, players, database)
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM team_games").fetchone()[0] == 0
