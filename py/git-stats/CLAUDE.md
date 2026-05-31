# CLAUDE.md — git-stats

A small Python tool for an **engineering manager** to analyze git history across one or
more repos: commits, lines added/deleted, and net lines, aggregated by time period
(day/week/month) and contributor. Output is a terminal summary, JSON/CSV export, or an
interactive Streamlit dashboard.

The goal of this tool is team-level insight: who is contributing where, activity trends
over time, and per-contributor breakdowns — not a performance scoreboard. Keep that framing
in mind; raw commit/LoC counts are noisy proxies (see "Caveats" below).

## Layout

| File | Role |
|------|------|
| `git_analyzer.py` | Core. `GitAnalyzer` class: discovers repos (glob), runs `git log` + `git show --stat` per commit, builds a pandas DataFrame, aggregates by period/author. **Imports cleanly standalone.** |
| `cli.py` | Argparse-free CLI (`--json`, `--csv`, `--summary`, `--since`, `--graph`). Uses a relative import. |
| `streamlit_app.py` | Interactive dashboard: metrics, stacked commit bars, contributor charts, raw-data download, global contributor/date filters. Uses a relative import. |
| `start_dashboard.sh` | **The reliable way to launch the dashboard.** Creates `venv/`, installs deps, kills stale streamlit on :8501, starts headless on `0.0.0.0:8501`, logs to `streamlit.log`. |
| `__init__.py` | Exports `GitAnalyzer`, `__version__`. |
| `requirements.txt` / `setup.py` | pandas, streamlit, plotly. Python ≥3.8. |
| `venv/` | Committed-ignored local virtualenv. |

## Running it

Runnable from anywhere (including the `eng_management` repo root) via full path. All modules
use **flat absolute imports** (`from git_analyzer import ...`), matching sibling dirs
(`lever`, `candidate_outreach`). Python and Streamlit both put the script's own directory on
`sys.path`, so no package install or `cd` is required.

```bash
# From the eng_management repo root — CLI summary of any repo(s):
py/git-stats/venv/bin/python py/git-stats/cli.py /path/to/repo --since "1 year ago" --summary
py/git-stats/venv/bin/python py/git-stats/cli.py ~/src/*-service --json out.json --csv out.csv

# Dashboard (self-locating; works from any CWD):
py/git-stats/start_dashboard.sh         # → http://localhost:8501, logs in streamlit.log

# Programmatic:
py/git-stats/venv/bin/python -c "
import sys; sys.path.insert(0, 'py/git-stats')
from git_analyzer import GitAnalyzer
a = GitAnalyzer(['~/src/repo-a', '~/src/*-service'], since_date='1 year ago')
a.analyze_repositories(); a.print_summary(); a.export_to_csv('out.csv')
"
```

Imports were converted from package-relative (`from .git_analyzer`) to flat absolute in
Sept 2025 — the hyphenated dir name made `python -m git_stats.cli` impossible, and relative
imports threw `ImportError` under both `python cli.py` and `streamlit run`. The package is
intentionally **not** installed/importable as `git_stats`; treat these as scripts.

## How metrics are computed (and their limits)

- **Per-commit diff stats** come from parsing the human-readable summary line of
  `git show --stat --format=` (`"N insertions(+), M deletions(-)"`). One subprocess **per
  commit** → slow on large/old repos; always pass `since_date` to bound the work.
- **Contributors are keyed on the raw `%an` author name** — no email or `.mailmap`
  normalization. The same person under "Jane D" vs "Jane Doe" counts as two contributors.
  This is the #1 thing to fix before trusting per-person numbers.
- **Weeks start Monday** (`date - weekday()`).
- Commits are de-duplicated by hash. Merge commits are **not** excluded and can inflate or
  zero-out line counts. Binary files / renames are not specially handled.
- Timezone offsets are stripped before parsing dates (commits bucketed by local commit time).

## Caveats for the EM use case

Commit count and LoC are **activity signals, not productivity**. A refactor that deletes 2k
lines, a generated-file commit, or a vendored dependency will all skew the picture. Use this
for trends and "where is effort going," pair it with context, and never rank people by LoC.

## Conventions when editing

- Keep `git_analyzer.py` import-clean (no relative imports) so it stays usable standalone.
- Aggregation flows through `get_grouped_dataframe(group_by)` — add new groupings there, not
  in callers. `get_weekly_dataframe()` is a thin wrapper over it.
- Both the CLI summary and the dashboard's Summary tab call `print_summary()`; changes there
  affect both surfaces.
