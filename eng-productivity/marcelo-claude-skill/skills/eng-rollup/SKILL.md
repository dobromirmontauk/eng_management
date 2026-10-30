---
name: eng-rollup
description: Cross-team engineering rollup for the CEO and VP Engineering. Aggregates the 4 manager rollups (saurabh, tomasz, david, marcelo) into one org-wide view of where engineering time is going and who is shipping vs. firefighting vs. meeting-saturated.
---

# Engineering Org Rollup

## When to trigger

- "engineering rollup", "how is engineering doing", "ceo rollup"
- "/eng-rollup", "/eng-rollup week", "/eng-rollup month"

## What this skill does

Synthesizes the 4 per-manager rollups into a single org-wide report for the CEO. The output answers:
- **Where is engineering's time going this period?** (org-level time-bucket split)
- **Who shipped meaningful project work?** (top impact across all 4 teams)
- **Who got buried by on-call, support, or meetings?** (reactive-load signal)
- **Are any teams trending in a worrying direction?** (multi-week comparison)

## Steps

1. Read `team-context.md` at the repo root for org-wide context.
2. Resolve the period (default current ISO week).
3. For each manager (`saurabh`, `tomasz`, `david`, `marcelo`):
   a. Look in `work-review/<manager_short>/analysis/` for the rollup file matching the period (e.g. `YYYY-WXX-rollup.md`).
   b. If the rollup is missing or stale, **invoke the corresponding `<manager>-team-review` skill** to generate it before continuing. Do not synthesize from incomplete data.
4. Aggregate across all 4 rollups:
   - Org-wide time-bucket totals (% and hours, weighted by team size)
   - Per-team comparison table
   - Top shippers across all teams (5–10 names with what they shipped)
   - Engineers with highest reactive load (on-call% + support% above threshold)
   - Engineers with highest meeting load
   - Anomalies: project share collapse, output drop, after-hours pattern
5. Compare against the last 4 org-rollup files (if they exist) for trend.
6. Save to `work-review/_eng-org/YYYY-WXX-rollup.md`.
7. Slack-DM the executive summary to **`U06C42B2MK9`** (operator).
8. Echo the summary in chat.
9. Commit and push.

## Repo root

```
/Users/dmontauk/src-personal/eng_management/eng-productivity/marcelo-claude-skill
```

## Output format

```markdown
# Engineering Org Rollup — Week XX, YYYY
**Period:** YYYY-MM-DD to YYYY-MM-DD
**Generated:** YYYY-MM-DD
**Engineers analyzed:** N across 4 teams

## Org-wide time allocation

| Bucket | % | Total hours |
|--------|---|------------|
| Project work | XX% | Xh |
| On-call / incidents | XX% | Xh |
| Kiosk non-critical | XX% | Xh |
| Meetings + reviews | XX% | Xh |
| Interviews | XX% | Xh |
| Other | XX% | Xh |

## Per-team comparison

| Team | Size | Project% | On-call% | Support% | Mtg% | Interview% | Top shipper |
|------|------|---------|----------|----------|------|-----------|-------------|
| Saurabh | 4 | ... |
| Tomasz  | 6 | ... |
| David   | 8 | ... |
| Marcelo | 7 | ... |

## Top shippers across all teams
1. @engineer (team) — [what they shipped, why it matters]
2. ...

## Highest reactive load
- @engineer (team) — XX% on-call+support [context]
- ...

## Heaviest meeting load
- @engineer (team) — XX% meetings [context]
- ...

## Trend (last 5 weeks, org-level)
| Week | Project% | On-call% | Support% | Mtg% | MRs shipped (org) |
|------|---------|----------|----------|------|-------------------|
| ...  |
| **Current** |

## Worth flagging for the CEO
- [Anomaly 1 — one sentence]
- [Anomaly 2 — one sentence]
```

## Slack delivery format

Send to `U06C42B2MK9` as plain text:

```
**ENGINEERING — WEEK XX, YYYY**

**Where time went (org):** [1-2 sentences]

**Time split:**
```
Project       XX%  Xh
On-call       XX%  Xh
Support       XX%  Xh
Meetings      XX%  Xh
Interviews    XX%  Xh
Other         XX%  Xh
```

**Per team:**
```
Saurabh   Proj XX%  React XX%
Tomasz    Proj XX%  React XX%
David     Proj XX%  React XX%
Marcelo   Proj XX%  React XX%
```

**Top shippers:** @a (team) · @b (team) · @c (team)
**Reactive load:** @x (XX%) · @y (XX%)
**Trend:** [1 sentence]

⚠️ **Worth flagging:**
• [if any]
```

No `~` (Slack strikethrough). No tables in the Slack message — use code blocks.

## Required integrations

Slack MCP (delivery), git (commit/push). The 4 underlying skills handle their own integrations.

## Notes

- Treat the manager rollups as the source of truth. Do **not** re-derive engineer-level numbers in this skill.
- If a team rollup is unavailable and re-running the team skill is undesirable, generate the org rollup with that team marked as "data unavailable" rather than skipping it silently.
- The operator's identity and the time-bucket framework live in `team-context.md` — never hardcode them here.
