---
name: david-team-review
description: Weekly team productivity review for David Cottrell's team. Generates per-engineer reports + a manager rollup focused on time allocation across project work, on-call, kiosk non-critical support, meetings, and interviews.
---

# David's Team Review

## When to trigger

- "review david's team", "review david cottrell's week", "weekly review for david's team"
- "/david-team-review", "/david-team-review week", "/david-team-review month"

> **Disambiguation:** "david" here refers to David Cottrell (`U08JZKG8PQR`, `david.cottrell@mashgin.com`), the Engineering Manager. NOT David Spiegelglass (Circle K, external) or David Fernandez.

## What this skill does

Runs the shared review playbook scoped to David Cottrell's team. Produces:
- One per-engineer report for every roster entry (incl. David as IC if `analyze_manager: true`)
- One manager rollup synthesizing the team's week
- Slack-DM summary to the operator (`U06C42B2MK9`, Dobromir Montauk)
- Git commit + push of all generated files

## Steps (load these files, then follow them)

1. Read `team-context.md` at the repo root for org-wide context (operator identity, time-bucket framework, default signal sources, integrations, output paths).
2. Read `teams/david/team-config.md` for David's team-owned roster, projects, signal sources, and "what I want surfaced" preferences.
3. Read `review-playbook.md` at the repo root for the analysis logic. Follow Steps 0–8 in that file using the inputs from (1) and (2).

## Repo root

```
/Users/dmontauk/src-personal/eng_management/eng-productivity/marcelo-claude-skill
```

## Period

Default: current ISO week (Mon–Sun, clamped to today). Operator may say "last week", "month", "March", etc. — parse to a concrete date range.

## Required integrations

Slack MCP, Linear MCP, Google Calendar MCP, `glab` CLI. Pre-flight per `review-playbook.md` Step 0. If any required tool fails, DM the operator and stop.

## Delivery

Reports save to:
- `work-review/<engineer_short>/analysis/YYYY-WXX-weekly.md` (per engineer)
- `work-review/david/analysis/YYYY-WXX-rollup.md` (manager rollup)

Slack DM the rollup summary to **`U06C42B2MK9`** (operator). Never DM the manager being reviewed. Never DM a team member being reviewed.

## Notes specific to David's team

- If `teams/david/team-config.md` still has `TODO` placeholders for GitLab usernames or Linear assignees, ask the operator (or David) before running, OR run with what's available and clearly mark unresolved engineers in the report.
- David may edit `teams/david/team-config.md` at any time to update roster, signal sources, or preferences.
- The `min` short name maps to Minjung Kim. Linear assignee may be stored as `min` or `Minjung Kim` — verify on first run and update `team-config.md`.
