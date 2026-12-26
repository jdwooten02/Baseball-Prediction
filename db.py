"""Database location, schema and small shared helpers."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("mlb_project.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    player_id INTEGER PRIMARY KEY, name TEXT NOT NULL, team TEXT,
    bats TEXT, position TEXT);
CREATE TABLE IF NOT EXISTS pitchers (
    pitcher_id INTEGER PRIMARY KEY, name TEXT NOT NULL, team TEXT,
    throws TEXT, era REAL, ip REAL, season INTEGER);
CREATE TABLE IF NOT EXISTS games (
    game_id INTEGER PRIMARY KEY, game_date TEXT NOT NULL, home_team TEXT,
    away_team TEXT, home_pitcher_id INTEGER, away_pitcher_id INTEGER, park TEXT);
CREATE TABLE IF NOT EXISTS batting_game_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT, player_id INTEGER NOT NULL,
    game_id INTEGER, game_date TEXT NOT NULL, ab INTEGER, h INTEGER,
    doubles INTEGER, triples INTEGER, hr INTEGER, bb INTEGER, k INTEGER,
    hbp INTEGER, sf INTEGER, bbe INTEGER, exit_velo_avg REAL,
    barrel_pct REAL, hard_hit_pct REAL);
CREATE INDEX IF NOT EXISTS idx_batlog_player_date
    ON batting_game_logs(player_id, game_date);
"""


def connect(path=DB_PATH):
    """Open the database, creating tables and adding newer columns if needed."""
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    for table, column, kind in [("batting_game_logs", "bbe", "INTEGER"),
                                ("pitchers", "ip", "REAL")]:
        existing = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
        if column not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
    return conn


def clean_name(name):
    """Turn Baseball Reference escapes like 'Jos\\xc3\\xa9' back into 'José'."""
    try:
        text = name.encode("latin-1").decode("unicode_escape")
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return name
