"""Set each batter's team from their most recent game."""
from datetime import date, timedelta

from pybaseball import statcast

from db import connect


def main():
    end = date.today() - timedelta(days=1)
    data = statcast(start_dt=str(end - timedelta(days=13)), end_dt=str(end))
    recent = data.sort_values("game_date").groupby("batter").tail(1)

    conn = connect()
    count = 0
    for _, row in recent.iterrows():
        team = row["home_team"] if row["inning_topbot"] == "Bot" else row["away_team"]
        cursor = conn.execute("UPDATE players SET team = ? WHERE player_id = ?",
                              (team, int(row["batter"])))
        count += cursor.rowcount
    conn.commit()
    conn.close()
    print(f"Updated team for {count} players.")


if __name__ == "__main__":
    main()
