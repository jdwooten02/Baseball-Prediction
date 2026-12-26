import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db import clean_name, connect
from pull_batting_logs import save, summarize
from score import era_multiplier, load_stats


def pitches():
    base = dict(game_pk=1, game_date="2026-08-01", batter=10, home_team="LAD", away_team="SF")
    rows = [("single", "X", 100.0, 4), ("intent_walk", "B", None, None),
            ("strikeout", "S", None, None), ("home_run", "X", 110.0, 6)]
    return pd.DataFrame([dict(base, events=e, type=t, launch_speed=s, launch_speed_angle=a)
                         for e, t, s, a in rows])


def test_summarize_counts_walks_and_batted_balls():
    row = summarize(pitches()).iloc[0]
    assert (row.ab, row.h, row.bb, row.bbe) == (3, 2, 1, 2)
    assert row.barrel_pct == 0.5
    assert row.hard_hit_pct == 1.0


def test_rerun_does_not_duplicate():
    conn = connect(":memory:")
    save(conn, pitches())
    save(conn, pitches())
    assert conn.execute("SELECT COUNT(*) FROM batting_game_logs").fetchone()[0] == 1


def test_scores_ignore_same_day_games():
    conn = connect(":memory:")
    save(conn, pitches())
    assert load_stats(conn, "2026-08-01").empty


def test_era_multiplier():
    assert era_multiplier(None, None) == 1.0
    assert era_multiplier(4.0, 100) == pytest.approx(1.0)
    assert 1.0 < era_multiplier(27.0, 1) < 1.05
    assert era_multiplier(2.0, 150) < 1.0


def test_clean_name():
    assert clean_name("Jos\\xc3\\xa9") == "José"
    assert clean_name("Aaron Judge") == "Aaron Judge"
