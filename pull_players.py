"""Load season batters from Baseball Reference."""
import sys
from datetime import date

import pandas as pd
from pybaseball import batting_stats_bref

from db import clean_name, connect


def main(season):
    batters = batting_stats_bref(season)
    conn = connect()
    count = 0
    for _, row in batters.iterrows():
        if pd.isna(row.get("mlbID")):
            continue
        # Upsert the name only, so team assignments are not wiped on rerun
        conn.execute("""INSERT INTO players (player_id, name) VALUES (?, ?)
                        ON CONFLICT(player_id) DO UPDATE SET name = excluded.name""",
                     (int(row["mlbID"]), clean_name(row["Name"])))
        count += 1
    conn.commit()
    conn.close()
    print(f"Saved {count} players.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else date.today().year)
