# Team Context — Engineering Org

> Shared knowledge base for all team-review skills. Every per-manager skill in `skills/` reads this file first, then layers on the manager's own `teams/<short>/team-config.md` (which the EM owns and edits), then runs the analysis defined in `review-playbook.md`.

This file is **org-wide**. Things that apply to a single team belong in that team's `team-config.md`, not here.

---

## Operator (the person running these skills)

| Field | Value |
|-------|-------|
| Name | Dobromir Montauk |
| Slack user ID | `U06C42B2MK9` |
| Email (work) | `dobromir.montauk@mashgin.com` |
| Email (personal) | `dmontauk@gmail.com` |
| GitLab username | `dobromir.montauk` |
| GitLab user ID | `19581996` |
| Linear name | `Dobromir Montauk` |
| Role | VP Engineering (manager of the 4 EMs below) |

All Slack DMs from these skills (delivery, alerts) go to `U06C42B2MK9`.

---

## Managers in scope

| Short | Full name | Slack ID | Email | Team config |
|-------|-----------|----------|-------|-------------|
| `saurabh` | Saurabh Mitra | `U065U0NU4BW` | `saurabh.mitra@mashgin.com` | `teams/saurabh/team-config.md` |
| `tomasz` | Tomasz Finc | `U092N99914P` | `tomasz.finc@mashgin.com` | `teams/tomasz/team-config.md` |
| `david` | David Cottrell | `U08JZKG8PQR` | `david.cottrell@mashgin.com` | `teams/david/team-config.md` |
| `marcelo` | Marcelo Magnani | `U05P9PDAWN4` | `marcelo.magnani@mashgin.com` | `teams/marcelo/team-config.md` |

Each manager owns their own `team-config.md` and can edit it directly. The skill runtime treats those configs as the source of truth for roster, signals, and reporting preferences.

---

## What the CEO wants to know

The reason these skills exist: the CEO needs a bird's-eye view of where engineering time goes. For every engineer the question is **"are they being impactful, are they working hard, and is their productivity getting eaten by something other than project work?"**

That maps to the time buckets below.

---

## Time buckets (the canonical framework)

Every engineer's week is categorized into these six buckets. The shared `review-playbook.md` enforces this taxonomy across all 4 manager skills so the rollup is comparable.

1. **Project work / impactful shipping** — MRs merged on planned project tickets, features built, cycle commitments closed. The "did they move the ball" bucket.
2. **On-call / incidents / firefighting** — paged incidents, urgent bugs, after-hours response. Reactive work that displaces project time.
3. **Kiosk non-critical / support / maintenance** — customer-reported issues, escalations, one-off bug fixes that aren't paged but still pull people off projects.
4. **Meetings, interruptions, code review** — scheduled meetings, ad-hoc Slack engagement, MR reviews. The "context-switching tax."
5. **Interviews** — hiring loops detected via the Eng Hiring calendars.
6. **Other** — PTO, training, offsites, unclassified. Use sparingly; chase down anything that lands here in volume.

---

## Default signal sources (org-wide heuristics)

These are baselines. Each `team-config.md` may override or extend.

### On-call signals
- Calendar overlap with **On Call Schedule for mashgin primary** (`mrufpmd21hpr4ps2jkv38ohj334bj77v@import.calendar.google.com`)
- Calendar overlap with **On Call Schedule for mashgin secondary** (`nh7e0nlkrso8pk06tlgs5dlp2fk65e3c@import.calendar.google.com`)
- Activity in `#incidents`, `#oncall`, `#alerts` Slack channels
- Linear tickets labeled `incident`, `URGENT`, `dobromir-fires`
- After-hours timestamps (>20:00 local or weekend) on incident-shaped activity

### Kiosk non-critical / support signals
- Slack channels: `#kiosk-non-critical` (primary), `#esc-*` (escalations), `#kiosk-support`, `#customer-issues`
- Linear labels: `kiosk-support`, `customer-issue`, `bug`, `URGENT`, `dobromir-fires`
- MRs that are single-day hotfixes without a project association

### Interview signals
- Calendar overlap with **Eng Hiring** (`c_d552a7f43b6fbb925a0a6fe73e2d496d0f5a24f3924353c0b7b35de70011b6d5@group.calendar.google.com`)
- Calendar overlap with **Eng Hiring - dB** (`c_83df340913725028856ecac0831631675817be7959aed398c4477af3f7043113@group.calendar.google.com`)
- Calendar event titles matching `interview`, `phone screen`, `onsite`, `debrief`, `hiring sync`

### Meeting signals
- Anything on the engineer's calendar that is not on-call and not an interview
- Includes: 1:1s, team syncs, planning, reviews, demos, all-hands, standups

### Project work signals (default)
- What's left after subtracting the above
- MRs in repos/projects not flagged kiosk-support
- Linear tickets in the engineer's primary team's active cycle
- Each `team-config.md` should explicitly name the team's "project work" sources to avoid relying on subtraction alone

---

## Linear teams (workspace)

Visible Linear teams at Mashgin: `Internal Tools`, `Cafeteria`, `Integrations`, `Infrastructure`, `Mashgin`, `Checkout & Cloud`, `Design`, `Vision`. Each manager's `team-config.md` declares which Linear team(s) own their work.

---

## Integrations

| Tool | Purpose | Status |
|------|---------|--------|
| Slack MCP | Channel/thread signals, DM delivery to `U06C42B2MK9` | Required |
| Linear MCP | Tickets, labels, projects, cycles, status updates | Required |
| Google Calendar MCP | Meetings, on-call overlap, interview overlap | Required |
| `glab` CLI + git | MRs, commits, reviews | Required |
| PagerDuty MCP | Paged incidents, ack times | **TODO — not wired up in v1.** Falls back to on-call calendars + Slack channel heuristics. |

---

## Known blind spots (v1)

| Blind spot | Why | Mitigation |
|------------|-----|------------|
| Private DMs / 1:1s | Operator does not have access to managers' DMs | Each EM can manually note relevant 1:1 context in their `team-config.md` or in `work-review/<short>/notes/` |
| PagerDuty paged-incident detail | MCP not wired | Use on-call calendars + `#incidents` Slack as proxy |
| Notion edits | No Notion time tracking | Out of scope |
| Linear tickets viewed but not interacted with | No view tracking | Out of scope |
| Slack messages read but not replied to | No read-receipt API | Out of scope |

---

## Output paths

```
work-review/
  <engineer_short_name>/
    notes/        YYYY-MM-DD.md           (manual notes)
    goals/        general.md / yearly / monthly / weekly
    analysis/     YYYY-WXX-weekly.md      (per-engineer report)
  <manager_short_name>/
    analysis/     YYYY-WXX-rollup.md      (manager rollup of their team)
  _eng-org/
    YYYY-WXX-rollup.md                    (org-wide CEO rollup)
```

Engineers and managers share the same `work-review/<short>/` folder when the manager is also being analyzed as an individual contributor (e.g. Marcelo).

---

## Repo root

All file operations and git commands MUST use this absolute path:

```
/Users/dmontauk/src-personal/eng_management/eng-productivity/marcelo-claude-skill
```

---

## Style for generated reports

Default style for reports is **factual, observational, manager-perspective**. No grading verdicts ("Didn't meet / Meet / Exceeded") — the operator and the CEO want signals, not labels. Each manager may override tone in their own `team-config.md` if they want a different voice for their team's reports.

Avoid:
- Performative language ("crushed it", "rockstar")
- Hedging that buries the lead ("it might be worth considering whether...")
- Em dashes (use commas, periods, parentheses)
- Slack strikethrough triggers (`~`) in messages destined for Slack

Prefer:
- Numbers and concrete artifacts (MR titles, ticket IDs, channel names)
- Short, declarative sentences
- Direct flagging of anomalies
