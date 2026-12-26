"""Load a day's games and probable pitchers from the MLB Stats API."""
import sys
from datetime import date

import requests

from db import connect

URL = "https://statsapi.mlb.com/api/v1/schedule"


def main(day):
    response = requests.get(URL, timeout=30, params={
        "sportId": 1, "date": day, "hydrate": "probablePitcher,team"})
    response.raise_for_status()

    conn = connect()
    count = 0
    for d in response.json().get("dates", []):
        for g in d.get("games", []):
            home, away = g["teams"]["home"], g["teams"]["away"]
            # Abbreviations match Statcast, so no manual renaming is needed
            conn.execute("""INSERT OR REPLACE INTO games (game_id, game_date, home_team,
                            away_team, home_pitcher_id, away_pitcher_id, park)
                            VALUES (?, ?, ?, ?, ?, ?, ?)""",
                         (g["gamePk"], g["officialDate"],
                          home["team"]["abbreviation"], away["team"]["abbreviation"],
                          home.get("probablePitcher", {}).get("id"),
                          away.get("probablePitcher", {}).get("id"),
                          g.get("venue", {}).get("name")))
            count += 1
    conn.commit()
    conn.close()
    print(f"Saved {count} games for {day}.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(date.today()))
