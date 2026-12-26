"""Load season pitching stats from Baseball Reference."""
import sys
from datetime import date

import numpy as np
import pandas as pd
from pybaseball import pitching_stats_bref

from db import clean_name, connect


def number(value):
    """Return a finite float, or None for blanks and infinite ERAs."""
    value = pd.to_numeric(value, errors="coerce")
    return float(value) if np.isfinite(value) else None


def main(season):
    pitchers = pitching_stats_bref(season)
    conn = connect()
    count = 0
    for _, row in pitchers.iterrows():
        if pd.isna(row.get("mlbID")):
            continue
        conn.execute("""INSERT OR REPLACE INTO pitchers
                        (pitcher_id, name, era, ip, season) VALUES (?, ?, ?, ?, ?)""",
                     (int(row["mlbID"]), clean_name(row["Name"]),
                      number(row.get("ERA")), number(row.get("IP")), season))
        count += 1
    conn.commit()
    conn.close()
    print(f"Saved {count} pitchers.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else date.today().year)
