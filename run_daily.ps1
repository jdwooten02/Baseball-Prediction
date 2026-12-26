# Refresh the data and print today's ranking
Set-Location $PSScriptRoot
foreach ($script in "pull_players", "pull_pitchers", "pull_batting_logs",
                    "backfill_teams", "pull_today_schedule", "score") {
    python "$script.py"
    if ($LASTEXITCODE -ne 0) { throw "$script failed" }
}
