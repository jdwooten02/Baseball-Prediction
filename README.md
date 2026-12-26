# MLB Best Hitter Today

Ranks the best hitters on a given day using the last 14 days of Statcast data and the opposing probable pitcher. Built with Python, SQL (SQLite) and pybaseball.

## How the score works
- **Base score:** 35% batting average + 40% contact quality (exit velocity, barrel rate, hard-hit rate), each scaled 0-1 across hitters with at least 20 at-bats
- **Sample size:** the base score is scaled by 0.75 to 1.00, reaching full weight at 40 at-bats
- **Matchup:** 5% per run of the opposing starter's ERA above or below 4.00, with small samples pulled toward 4.00

## Run it
    pip install -r requirements.txt
    ./run_daily.ps1

Or run each script with `python`. To rank a specific day: `python score.py --date 2026-08-05`.
To run the tests: `python -m pytest`.

## Backtest
`python backtest.py` scores each day using only earlier games, then checks whether the top 10 got a hit.

Data from July 22 to August 4, 2026 (9 testable days):

| Picks | Got at least one hit |
|---|---|
| Model top 10 | 64.4% (58/90) |
| Batting average top 10 | 61.1% (55/90) |
| All eligible hitters | 61.2% (820/1340) |

The gap is too small to show the model is better. A full season is needed to tell.

## Limitations
- No park factors or platoon splits in the score yet
- The backtest leaves out the pitcher adjustment, because only season-to-date ERA is stored
- The weights were chosen by judgment, not fitted to data
