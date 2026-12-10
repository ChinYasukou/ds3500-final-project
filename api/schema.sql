CREATE TABLE IF NOT EXISTS teams (
    season TEXT NOT NULL,
    team_id TEXT NOT NULL,
    team_name TEXT NOT NULL,
    conference TEXT NOT NULL CHECK (conference IN ('East', 'West')),
    wins INTEGER NOT NULL CHECK (wins >= 0),
    losses INTEGER NOT NULL CHECK (losses >= 0),
    PRIMARY KEY (season, team_id)
);

-- One combined regular-season record per player, including traded players.
CREATE TABLE IF NOT EXISTS players (
    season TEXT NOT NULL,
    player_id TEXT NOT NULL,
    player_name TEXT NOT NULL,
    games_played INTEGER NOT NULL CHECK (games_played > 0),
    points_per_game REAL NOT NULL CHECK (points_per_game >= 0),
    rebounds_per_game REAL NOT NULL CHECK (rebounds_per_game >= 0),
    assists_per_game REAL NOT NULL CHECK (assists_per_game >= 0),
    PRIMARY KEY (season, player_id)
);

-- One row per team's view of a regular-season game; both sides are imported.
CREATE TABLE IF NOT EXISTS team_games (
    season TEXT NOT NULL,
    team_id TEXT NOT NULL,
    game_date TEXT NOT NULL,
    opponent_id TEXT NOT NULL,
    points INTEGER NOT NULL CHECK (points >= 0),
    opponent_points INTEGER NOT NULL CHECK (opponent_points >= 0),
    PRIMARY KEY (season, team_id, game_date),
    CHECK (team_id <> opponent_id),
    CHECK (points <> opponent_points)
);
