"""Turn Statcast pitch data into one row per batter per game."""
import argparse
from datetime import date, timedelta

import pandas as pd
from pybaseball import statcast

from db import connect

HITS = ["single", "double", "triple", "home_run"]
NOT_AT_BATS = ["walk", "intent_walk", "hit_by_pitch", "sac_fly", "sac_bunt",
               "catcher_interf", "sac_fly_double_play", "sac_bunt_double_play",
               "truncated_pa"]


def summarize(data):
    """Aggregate pitch-level Statcast rows into batter-game totals."""
    pa = data[data["events"].notna()].copy()
    event = pa["events"]
    pa["ab"] = ~event.isin(NOT_AT_BATS)
    pa["h"] = event.isin(HITS)
    pa["doubles"] = event == "double"
    pa["triples"] = event == "triple"
    pa["hr"] = event == "home_run"
    pa["bb"] = event.isin(["walk", "intent_walk"])
    pa["k"] = event.isin(["strikeout", "strikeout_double_play"])
    pa["hbp"] = event == "hit_by_pitch"
    pa["sf"] = event.isin(["sac_fly", "sac_fly_double_play"])

    # Quality-of-contact rates are per batted ball, not per plate appearance
    batted = (pa["type"] == "X") & pa["launch_speed"].notna()
    pa["bbe"] = batted
    pa["exit_velo"] = pa["launch_speed"].where(batted).astype(float)
    pa["barrel"] = (pa["launch_speed_angle"] == 6).astype(float).where(batted)
    pa["hard_hit"] = (pa["launch_speed"] >= 95).astype(float).where(batted)

    totals = ["ab", "h", "doubles", "triples", "hr", "bb", "k", "hbp", "sf", "bbe"]
    spec = {name: (name, "sum") for name in totals}
    spec.update(exit_velo_avg=("exit_velo", "mean"),
                barrel_pct=("barrel", "mean"),
                hard_hit_pct=("hard_hit", "mean"))
    return pa.groupby(["game_pk", "game_date", "batter"]).agg(**spec).reset_index()


def save(conn, data):
    """Store logs and games. Rerunning a date range replaces it, not duplicates it."""
    logs = summarize(data)
    games = data[["game_pk", "game_date", "home_team", "away_team"]].drop_duplicates("game_pk")
    for _, g in games.iterrows():
        conn.execute("""INSERT INTO games (game_id, game_date, home_team, away_team)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(game_id) DO UPDATE SET
                        home_team = excluded.home_team, away_team = excluded.away_team""",
                     (int(g["game_pk"]), str(g["game_date"])[:10],
                      g["home_team"], g["away_team"]))
        conn.execute("DELETE FROM batting_game_logs WHERE game_id = ?", (int(g["game_pk"]),))
    logs = logs.rename(columns={"batter": "player_id", "game_pk": "game_id"})
    logs["game_date"] = logs["game_date"].astype(str).str[:10]
    logs.to_sql("batting_game_logs", conn, if_exists="append", index=False)
    conn.commit()
    return len(logs), len(games)


def main():
    yesterday = date.today() - timedelta(days=1)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default=str(yesterday - timedelta(days=13)))
    parser.add_argument("--end", default=str(yesterday))
    args = parser.parse_args()

    data = statcast(start_dt=args.start, end_dt=args.end)
    conn = connect()
    rows, games = save(conn, data)
    conn.close()
    print(f"Saved {rows} batting rows from {games} games.")


if __name__ == "__main__":
    main()
