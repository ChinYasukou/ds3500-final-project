"""Verify pinned team-game snapshots and atomically import replay data."""

import argparse
from collections import Counter
from contextlib import closing
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import sqlite3

from api.storage import PROJECT_ROOT, database_path, initialize_database

MANIFEST_PATH = PROJECT_ROOT / "data/game_manifest.json"
FIELDS = ("season", "team_id", "game_date", "opponent_id", "points", "opponent_points")


def read_games(source_dir: Path, manifest_path: Path) -> tuple[set[str], list[dict]]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    seasons = set(manifest["seasons"])
    seen_seasons, seen_games, games = set(), set(), []
    for entry in manifest["files"]:
        season = entry["season"]
        if season not in seasons or season in seen_seasons:
            raise ValueError("Game manifest has an unexpected or duplicate season")
        seen_seasons.add(season)
        content = (source_dir / Path(entry["path"]).name).read_bytes()
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError(f"Game source checksum mismatch: {entry['path']}")
        reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")), strict=True)
        required = {"season", "team", "game_date", "opponent", "result", "points", "opponent_points"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Game source is missing required columns")
        rows = list(reader)
        if not rows or len(rows) != entry["rows"]:
            raise ValueError("Game source row count mismatch")
        for row in rows:
            played_date = date.fromisoformat(row["game_date"])
            start_year = int(season[:4])
            if row["season"] != season or not date(start_year, 7, 1) <= played_date < date(start_year + 1, 7, 1):
                raise ValueError("Game row belongs to a different season")
            points, opponent_points = int(row["points"]), int(row["opponent_points"])
            if min(points, opponent_points) < 0 or points == opponent_points:
                raise ValueError("Game scores must be nonnegative and cannot be tied")
            if row["result"] != ("W" if points > opponent_points else "L"):
                raise ValueError("Game result differs from the scores")
            key = (season, row["team"], row["game_date"])
            if key in seen_games or row["team"] == row["opponent"]:
                raise ValueError("Duplicate or self-opponent game")
            seen_games.add(key)
            games.append(dict(zip(FIELDS, (season, row["team"], row["game_date"], row["opponent"], points, opponent_points))))
    if not seasons or seen_seasons != seasons:
        raise ValueError("Every declared game season must have a source file")
    indexed = {(r["season"], r["team_id"], r["game_date"]): r for r in games}
    for row in games:
        opponent = indexed.get((row["season"], row["opponent_id"], row["game_date"]))
        if opponent is None or opponent["opponent_id"] != row["team_id"] or opponent["points"] != row["opponent_points"] or opponent["opponent_points"] != row["points"]:
            raise ValueError("Both sides of each game must have matching opponents and scores")
    return seasons, games


def import_games(source_dir: Path, database: Path, manifest_path: Path = MANIFEST_PATH) -> dict:
    seasons, games = read_games(source_dir, manifest_path)
    if not database.is_file():
        raise ValueError("Import season data first: python -m scripts.import_data")
    initialize_database(database)
    wins, losses = Counter(), Counter()
    for row in games:
        (wins if row["points"] > row["opponent_points"] else losses)[(row["season"], row["team_id"])] += 1
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        totals = {(r[0], r[1]): (r[2], r[3]) for r in connection.execute("SELECT season, team_id, wins, losses FROM teams") if r[0] in seasons}
        if set(totals) != set(wins) | set(losses) or any((wins[key], losses[key]) != total for key, total in totals.items()):
            raise ValueError("Game results do not match the imported season standings")
        for season in sorted(seasons):
            connection.execute("DELETE FROM team_games WHERE season = ?", (season,))
        connection.executemany(
            "INSERT INTO team_games VALUES (:season, :team_id, :game_date, :opponent_id, :points, :opponent_points)", games
        )
    return {"seasons": len(seasons), "team_games": len(games)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=PROJECT_ROOT / "data/source")
    parser.add_argument("--database", type=Path, default=database_path())
    args = parser.parse_args()
    try:
        result = import_games(args.source, args.database)
    except (OSError, ValueError, KeyError, csv.Error, sqlite3.Error) as error:
        parser.exit(1, f"Game import failed: {error}\n")
    print(f"Imported {result['team_games']} team-game records across {result['seasons']} seasons.")
    print("Restart FastAPI after importing to clear cached replay data.")


if __name__ == "__main__":
    main()
