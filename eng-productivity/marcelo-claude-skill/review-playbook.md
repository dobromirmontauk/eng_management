# Review Playbook

> The shared analysis logic invoked by every per-manager skill (`skills/<manager>-team-review/SKILL.md`). Reads `team-context.md` (org-wide) and the calling manager's `teams/<short>/team-config.md` (team-specific), then runs per-engineer reports + a manager rollup.
>
> This file describes **what to do** for one team. The per-manager `SKILL.md` files are thin wrappers that load this playbook and the right team-config.

---

## Inputs the calling skill must provide

When a per-manager skill loads this playbook, it has already:
1. Read `team-context.md`
2. Read `teams/<manager_short>/team-config.md`
3. Resolved the manager's roster (list of engineer short names + identifiers)
4. Resolved the period (current week unless specified)

This playbook then runs steps 1–8 below.

---

## Repo root

```
/Users/dmontauk/src-personal/eng_management/eng-productivity/marcelo-claude-skill
```

Pass `-C <repo_root>` to all git commands.

---

## Step 0: Pre-flight check

Before any data collection, verify each integration with a lightweight call:

| Tool | Pre-flight |
|------|-----------|
| Slack MCP | `slack_search_public_and_private(query="from:<@U06C42B2MK9> after:YYYY-MM-DD", limit=1)` |
| `glab` CLI | `glab api /user` |
| Linear MCP | `list_issues(assignee="me", limit=1)` |
| Google Calendar MCP | `list_events(calendarId="dobromir.montauk@mashgin.com", startTime=TODAY_START, endTime=TODAY_END, pageSize=1)` |

If any required tool fails: send a Slack DM to `U06C42B2MK9` saying `Team Review FAILED for <manager_short>: <tool> unreachable`, tell the operator in chat, stop. Do not produce partial reports.

---

## Step 1: Resolve the period

- **Week** (default): ISO week, Monday–Sunday. Clamp end to today if mid-week.
- **Month**: calendar month, 1st to last day. Clamp end to today if mid-month.

Record `PERIOD_START` (ISO date) and `PERIOD_END` (ISO date).

---

## Step 2: Check for existing reports

For each engineer in the roster, look in `work-review/<engineer_short>/analysis/` for a file matching the period:
- Weekly: `YYYY-WXX-weekly.md`
- Monthly: `YYYY-MM-monthly.md`

If a file exists, version-suffix the new one: `YYYY-WXX-weekly-v2.md`, `-v3.md`, etc.

Same convention for the manager rollup: `YYYY-WXX-rollup.md` in `work-review/<manager_short>/analysis/`.

---

## Step 3: For each engineer, collect data in parallel

Run the following per engineer. The engineer's identifiers come from the manager's `team-config.md`:
- `slack_id`, `email`, `gitlab_username`, `gitlab_user_id`, `linear_assignee`

Launch all 5 sub-collections in parallel for a single engineer. When time permits, also parallelize across engineers.

### 3a: Slack public/private channel activity

```
slack_search_public_and_private(
  query="from:<@SLACK_ID> after:PERIOD_START before:PERIOD_END",
  sort="timestamp", limit=100
)
```

For each message, capture: timestamp, channel, thread/standalone, content summary (1 line). Bucket the channel into one of the time buckets using the manager's `team-config.md` channel mapping (with org-wide defaults from `team-context.md` as fallback).

> Do **not** read DMs. The operator does not have access. Skip the DM collection and feedback-extraction steps from any older version of this skill.

### 3b: GitLab activity (`glab` CLI)

```bash
# Authored MRs
glab api "groups/mashgin/merge_requests?author_username=<GITLAB_USERNAME>&updated_after=PERIOD_START_ISO&updated_before=PERIOD_END_ISO&scope=all&state=all&per_page=100"

# Reviewed MRs
glab api "groups/mashgin/merge_requests?reviewer_username=<GITLAB_USERNAME>&updated_after=PERIOD_START_ISO&updated_before=PERIOD_END_ISO&scope=all&state=all&per_page=100"

# Events (commits, comments, MR actions)
glab api "users/<GITLAB_USER_ID>/events?after=PERIOD_START&before=PERIOD_END&per_page=100"
```

Paginate while a page returns 100 items.

For each MR/commit, classify:
- **Project work** if the MR is associated with a planned cycle ticket (Linear cycle current/upcoming) and not labeled support/bug
- **Kiosk non-critical** if the MR is a single-day hotfix, labeled `bug`/`kiosk-support`, or in a `#kiosk-non-critical`-adjacent project
- **On-call** if the MR is tied to an `incident`/`URGENT` ticket or merged off-hours during an active on-call shift
- **Code review** for reviewed MRs (always)

### 3c: Linear activity

```
list_issues(assignee="<LINEAR_ASSIGNEE>", updatedAt="-PERIOD_DURATION", limit=250, orderBy="updatedAt")
```

Plus a broad-net pull (no assignee filter) to catch tickets the engineer commented on or created without ownership:
```
list_issues(updatedAt="-PERIOD_DURATION", limit=250, orderBy="updatedAt")
```

For tickets in the broad-net set, fetch comments only when the engineer is plausibly involved (in the project, on the team, mentioned in title). Do not N+1 across the entire workspace.

For each ticket: state changes, label changes, priority changes, comment count by this engineer, status updates authored.

Bucket using labels:
- `incident`, `URGENT`, `dobromir-fires` → on-call/firefighting
- `bug`, `kiosk-support`, `customer-issue` → kiosk non-critical
- Project-cycle tickets (in current cycle of the team's primary Linear team) → project work
- Triage/grooming activity → meetings & overhead

### 3d: Calendar

Use `calendarId=<engineer_email>` (e.g. `noah.young@mashgin.com`).

```
list_events(
  calendarId="<email>",
  startTime=PERIOD_START_ISO,
  endTime=PERIOD_END_ISO,
  pageSize=250
)
```

For each event, classify:
- **Interview** if event overlaps the Eng Hiring or Eng Hiring - dB calendars, or title matches `interview|phone screen|onsite|debrief|hiring sync`
- **On-call** if the engineer is the listed primary/secondary on the on-call schedule calendar for that day
- **Meeting** otherwise

Sum durations per bucket per day.

### 3e: Working window estimate

Across all sources for that engineer that day, record:
- First signal (earliest timestamp + source)
- Last signal (latest timestamp + source)
- Span = last − first (raw, not time-on-task)

Skip all-day events (no meaningful start time).

---

## Step 4: Bucket the time

For each engineer, sum estimated time per bucket across the period:

| Bucket | What counts |
|--------|------------|
| Project work | Project-cycle MRs, project-cycle Linear tickets, project channel Slack activity |
| On-call / incidents | On-call calendar overlap, `#incidents`/`#oncall` channels, `incident`/`URGENT` tickets, after-hours response |
| Kiosk non-critical / support | `#kiosk-non-critical`/`#esc-*` channels, `bug`/`kiosk-support` tickets, hotfix MRs |
| Meetings, interruptions, code review | Calendar meetings (excl. on-call/interview), code reviews, Slack threads not bucketed elsewhere |
| Interviews | Eng Hiring calendar overlap, interview-titled events |
| Other | Everything not classified |

Time estimation is rough. Use:
- Calendar duration directly for meetings, interviews, on-call shifts
- A standard 30 minutes per nontrivial Slack thread, 5 minutes per single message
- A rough estimate per MR (small: 30m, medium: 2h, large: half-day) for code work — do **not** overclaim
- Time-on-ticket is not measurable; use ticket-touch counts as a proxy and label volume

Express bucket totals as **percent of total** plus **estimated hours**. Do not pretend this is precise — it's directional.

---

## Step 5: Load notes and previous reports

Per engineer:
- Read `work-review/<short>/notes/` for any files in the period
- Read up to the last 4 `<short>/analysis/*-weekly.md` files (excluding `-vN`) for trend comparison

Per manager:
- Read up to the last 4 `<manager_short>/analysis/*-rollup.md` files for the team-level trend

---

## Step 6: Generate per-engineer report

Save to `work-review/<engineer_short>/analysis/YYYY-WXX-weekly.md`.

```markdown
# Engineer Review: <Full Name> — Week XX, YYYY
**Manager:** <Manager Full Name> (@<manager_short>)
**Period:** YYYY-MM-DD to YYYY-MM-DD
**Generated:** YYYY-MM-DD

## Time allocation

| Bucket | % | Est. hours |
|--------|---|-----------|
| Project work | XX% | Xh Xm |
| On-call / incidents | XX% | Xh Xm |
| Kiosk non-critical | XX% | Xh Xm |
| Meetings + reviews | XX% | Xh Xm |
| Interviews | XX% | Xh Xm |
| Other | XX% | Xh Xm |

**Active window (avg):** Xh Xm/day · range Xh–Xh
**Days active:** N/M

## What shipped (project work)
- [MR title or ticket ID] — 1-line description
- ...

## On-call / firefighting
- [Incident/ticket] — what happened, when
- ...

## Kiosk non-critical / support
- [Ticket/issue] — what was pulled in
- ...

## Meetings & interruptions
- Top recurring meetings: [name] (Nh/wk)
- Heavy meeting days: [Day, Day]
- Code reviews: N MRs reviewed

## Interviews
- N interviews this week (Xh) — [if N>3, flag]

## Daily breakdown
[Day] — first signal HH:MM (source), last signal HH:MM (source), span Xh
- Project: [1-line summary]
- On-call: [1-line summary or "—"]
- Support: [1-line summary or "—"]
- Meetings: [count + names of notable]
- Interviews: [count or "—"]

## Trend (last 5 weeks)
| Week | Project% | On-call% | Support% | Mtg% | Active hrs | MRs |
|------|---------|----------|----------|------|-----------|-----|
| W09 | ... |
| ...
| **W13 (current)** | ... |

[2-3 sentences synthesizing the trend. Is project share shrinking? Is on-call eating their week? Is meeting load growing?]

## Flags (operator-facing)
- [Anything anomalous: workload spike, project share collapsed, after-hours pattern, etc.]
- Omit section if there's nothing to flag.

## Notes from EM (if any)
[Pulled from `teams/<manager_short>/team-config.md` "What I want surfaced" + per-engineer focus areas, applied to this engineer's data]
```

---

## Step 7: Generate manager rollup

Save to `work-review/<manager_short>/analysis/YYYY-WXX-rollup.md`.

```markdown
# Team Rollup: <Manager Name>'s Team — Week XX, YYYY
**Manager:** <Manager Full Name> (@<manager_short>)
**Period:** YYYY-MM-DD to YYYY-MM-DD
**Generated:** YYYY-MM-DD
**Team size:** N engineers (incl. manager: Y/N)

## Team time allocation (aggregate)

| Bucket | % | Est. hours (team total) |
|--------|---|------------------------|
| Project work | XX% | Xh |
| On-call / incidents | XX% | Xh |
| Kiosk non-critical | XX% | Xh |
| Meetings + reviews | XX% | Xh |
| Interviews | XX% | Xh |
| Other | XX% | Xh |

## Per-engineer summary

| Engineer | Project% | On-call% | Support% | Mtg% | Interviews | Active avg | Top output |
|----------|---------|----------|----------|------|-----------|------------|------------|
| @noah | ... | ... | ... | ... | ... | ... | [1 thing they shipped] |
| @tanya | ... | ... | ... | ... | ... | ... | [1 thing they shipped] |
| ...

## Where the team's time went
[2-4 sentences. What dominated the week? What's the biggest non-project sink?]

## Highest-impact shippers this week
- @engineer — [what they shipped, why it matters]
- ...

## Most reactive load this week
- @engineer — [on-call/support that dominated their week]

## Trend (last 5 weeks for this team)
| Week | Team Project% | On-call% | Support% | Mtg% | MRs shipped (team) |
|------|--------------|----------|----------|------|--------------------|
| ...

[2-3 sentences on team trajectory.]

## Manager-specific surfacing
[Pulled from this team's `team-config.md` "What I want surfaced" — only the items relevant to the period.]

## Flags
- [Cross-engineer patterns worth raising]
```

---

## Step 8: Save, commit, deliver

For each engineer report, the manager rollup, then:

```bash
git -C <repo_root> pull --rebase
git -C <repo_root> add work-review/
git -C <repo_root> commit -m "Team review: <manager_short> team — <period>"
git -C <repo_root> push
```

**Deliver to operator** (`U06C42B2MK9`):
1. Slack DM the **manager rollup's executive summary** (the "Where the team's time went" + per-engineer table compressed) to `U06C42B2MK9`.
2. Echo the same in chat.
3. Do **not** Slack-DM the manager being reviewed. Reports are operator-facing.

Format the Slack message as plain text with `**bold**` labels. No tables (use the per-engineer summary as a code block). No `~` (triggers strikethrough).

Example Slack delivery format:

```
**SAURABH'S TEAM — WEEK XX, YYYY — Mon DD–DD**

**Where time went:** [1-2 sentences]

**Time split (team):**
```
Project       XX%  Xh
On-call       XX%  Xh
Support       XX%  Xh
Meetings      XX%  Xh
Interviews    XX%  Xh
Other         XX%  Xh
```

**Top shippers:** @noah (...) · @tanya (...)
**Reactive load:** @niranjan (XX% on-call+support)
**Trend:** [1 sentence]

⚠️ **Flags:**
• [if any]
```

---

## Notes on intentional simplifications vs. the original Marcelo skill

This playbook deliberately **omits**:

- **DM ingestion** — operator has no access to managers' DMs, so the old "manager feedback extraction" step is gone.
- **Performance grading** (`Didn't meet / Meet / Exceeded`) — the operator and CEO want signals, not labels. Reports describe; the operator decides.
- **1:1 agenda generation** — that's between each EM and their reports. EMs can opt in via their `team-config.md` if they want it back.

Each manager's `team-config.md` may add back any of these for their own team.
