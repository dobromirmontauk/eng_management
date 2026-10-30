---
name: marcelo-team-review
description: Weekly team productivity review for Marcelo's team (Checkout & Cloud). Generates per-engineer reports + a manager rollup focused on time allocation across project work, on-call, kiosk non-critical support, meetings, and interviews. Replaces the older `mm-work-review` skill.
---

# Marcelo's Team Review

## When to trigger

- "review marcelo's team", "review marcelo's week", "weekly review for marcelo's team"
- "/marcelo-team-review", "/marcelo-team-review week", "/marcelo-team-review month"

## What this skill does

Runs the shared review playbook scoped to Marcelo's team. Produces:
- One per-engineer report for every roster entry (incl. Marcelo as IC if `analyze_manager: true`)
- One manager rollup synthesizing the team's week
- Slack-DM summary to the operator (`U06C42B2MK9`, Dobromir Montauk)
- Git commit + push of all generated files

## Steps (load these files, then follow them)

1. Read `team-context.md` at the repo root for org-wide context (operator identity, time-bucket framework, default signal sources, integrations, output paths).
2. Read `teams/marcelo/team-config.md` for Marcelo's team-owned roster, projects, signal sources, and "what I want surfaced" preferences.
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
- `work-review/marcelo/analysis/YYYY-WXX-rollup.md` (manager rollup)

Slack DM the rollup summary to **`U06C42B2MK9`** (operator). Never DM the manager being reviewed. Never DM a team member being reviewed.

## Notes specific to Marcelo's team

- Marcelo is also analyzed as an IC. The roster includes him.
- This skill replaces the older `mm-work-review` skill. The DM-feedback extraction and grading logic from that older skill have been intentionally removed (operator does not have DM access; CEO wants signals over labels).
- Marcelo may add team-specific overrides (Slack channels, Linear projects, "what I want surfaced") in `teams/marcelo/team-config.md` without touching this skill.
