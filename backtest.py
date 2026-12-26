"""Did the top-ranked hitters get a hit more often than simpler picks?"""
from db import connect
from score import load_stats

TOP = 10


def backtest(conn, top=TOP):
    dates = [r[0] for r in conn.execute(
        "SELECT DISTINCT game_date FROM batting_game_logs ORDER BY 1")]
    totals = {"Model": [0, 0], "Batting average only": [0, 0], "All eligible hitters": [0, 0]}
    days = 0
    for day in dates:
        stats = load_stats(conn, day)          # uses only games before this day
        hits = dict(conn.execute("""SELECT player_id, SUM(h) FROM batting_game_logs
                                    WHERE game_date = ? AND ab > 0 GROUP BY 1""", (day,)))
        if not stats.empty:
            stats = stats[stats["player_id"].isin(hits)]
        if len(stats) < top:
            continue
        days += 1
        picks = {"Model": stats.nlargest(top, "base_score"),
                 "Batting average only": stats.nlargest(top, "avg"),
                 "All eligible hitters": stats}
        for name, group in picks.items():
            totals[name][0] += sum(hits[p] > 0 for p in group["player_id"])
            totals[name][1] += len(group)
    return days, totals


def main():
    conn = connect()
    days, totals = backtest(conn)
    conn.close()
    print(f"Days tested: {days}. Share of picks with at least one hit:")
    for name, (got_hit, picks) in totals.items():
        if picks:
            print(f"  {name:<22}{got_hit / picks:6.1%}  ({got_hit}/{picks})")


if __name__ == "__main__":
    main()
