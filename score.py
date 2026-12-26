"""Rank hitters for a given day using recent form, contact quality and matchup."""
import argparse
from datetime import date

import pandas as pd

from db import connect

MIN_AB = 20
FULL_CONFIDENCE_AB = 40
LEAGUE_ERA = 4.00
ERA_PRIOR_INNINGS = 40     # how strongly small samples are pulled to league average
ERA_WEIGHT = 0.05          # score change per run of ERA above or below average

# Only games before the target date are used, so a backtest cannot see the future
STATS_SQL = """
SELECT p.player_id, p.name, p.team,
       SUM(b.ab) AS ab,
       SUM(b.h) * 1.0 / SUM(b.ab) AS avg,
       SUM(b.exit_velo_avg * COALESCE(b.bbe, b.ab - b.k + b.sf))
           / SUM(CASE WHEN b.exit_velo_avg IS NOT NULL
                      THEN COALESCE(b.bbe, b.ab - b.k + b.sf) END) AS exit_velo,
       SUM(b.barrel_pct * COALESCE(b.bbe, b.ab - b.k + b.sf))
           / SUM(CASE WHEN b.barrel_pct IS NOT NULL
                      THEN COALESCE(b.bbe, b.ab - b.k + b.sf) END) AS barrel_pct,
       SUM(b.hard_hit_pct * COALESCE(b.bbe, b.ab - b.k + b.sf))
           / SUM(CASE WHEN b.hard_hit_pct IS NOT NULL
                      THEN COALESCE(b.bbe, b.ab - b.k + b.sf) END) AS hard_hit_pct
FROM batting_game_logs b
JOIN players p ON p.player_id = b.player_id
WHERE b.game_date < ? AND b.game_date >= DATE(?, '-14 days')
GROUP BY p.player_id
HAVING SUM(b.ab) >= ?
"""


def normalize(series):
    """Scale to 0-1 within the player pool."""
    spread = series.max() - series.min()
    return (series - series.min()) / spread if spread else series * 0


def base_scores(stats):
    """35% batting average and 40% contact quality, scaled by sample size."""
    contact = (normalize(stats["exit_velo"]) + normalize(stats["barrel_pct"])
               + normalize(stats["hard_hit_pct"])) / 3
    confidence = (stats["ab"] / FULL_CONFIDENCE_AB).clip(upper=1)
    return (0.35 * normalize(stats["avg"]) + 0.40 * contact) * (0.75 + 0.25 * confidence)


def era_multiplier(era, innings):
    """Boost hitters facing a high-ERA pitcher, trim those facing a low one."""
    if pd.isna(era):
        return 1.0
    if pd.isna(innings):
        era = min(max(era, 2.0), 6.0)
    else:
        era = (era * innings + LEAGUE_ERA * ERA_PRIOR_INNINGS) / (innings + ERA_PRIOR_INNINGS)
    return 1 + (era - LEAGUE_ERA) * ERA_WEIGHT


def load_stats(conn, day):
    stats = pd.read_sql(STATS_SQL, conn, params=(day, day, MIN_AB))
    if not stats.empty:
        stats["base_score"] = base_scores(stats)
    return stats


def rank(conn, day, top=20):
    """Return the best hitters among teams playing on the given date."""
    stats = load_stats(conn, day)
    matchups = pd.read_sql("""
        SELECT t.team, t.opponent, p.name AS opp_pitcher, p.era, p.ip FROM (
            SELECT home_team AS team, away_team AS opponent, away_pitcher_id AS pid
            FROM games WHERE game_date = ?
            UNION ALL
            SELECT away_team, home_team, home_pitcher_id FROM games WHERE game_date = ?
        ) t LEFT JOIN pitchers p ON p.pitcher_id = t.pid""", conn, params=(day, day))
    matchups = matchups.drop_duplicates("team")   # one row per team on doubleheaders
    if stats.empty or matchups.empty:
        return pd.DataFrame()
    ranked = stats.merge(matchups, on="team")
    ranked["score"] = [s * era_multiplier(e, i) for s, e, i in
                       zip(ranked["base_score"], ranked["era"], ranked["ip"])]
    return ranked.sort_values("score", ascending=False).head(top)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default=str(date.today()))
    parser.add_argument("--top", type=int, default=20)
    args = parser.parse_args()

    conn = connect()
    ranked = rank(conn, args.date, args.top)
    conn.close()
    if ranked.empty:
        print(f"No ranking for {args.date}. Pull that day's schedule and recent logs first.")
        return
    columns = ["name", "team", "opponent", "opp_pitcher", "avg", "exit_velo", "score"]
    print(ranked[columns].to_string(index=False, float_format=lambda x: f"{x:.3f}"))


if __name__ == "__main__":
    main()
