---
name: mm-work-review
description: Work review skill for analyzing work patterns for Marcelo or any team member. Supports weekly/monthly analysis, sparse note-taking, and structured goal management.
---

# Work Review

Before doing anything, read the file `mm-overall-context.md` located in the same directory as this SKILL.md. It contains identity, team roster, values, and communication preferences that apply to all `mm-*` skills.

## When to Trigger

Use this skill when the user:
- Wants to analyze or review work for a week or month (for themselves or a team member)
- Says "review my week", "review my month", "how did I spend my time"
- Says "review [name]'s week/month" (e.g., "review william's week", "how did diego spend his time")
- Wants to add a note for the next review (e.g., "note for my review: ...")
- Wants to add, review, or delete a goal

---

## Repository Root

All file operations and git commands MUST use this absolute path as the working directory:

```
{{REPO_ROOT}}
```

Always pass `-C {{REPO_ROOT}}` to git commands or `cd` to this path before running them. Do not assume the current shell directory is correct.

---

## Data Directories

All data lives under `work-review/` at the repository root, organized per person:

```
work-review/
  <short_name>/     # One folder per person (e.g., marcelo/, william/, diego/)
    goals/          # Structured goal files
    notes/          # Daily sparse notes — YYYY-MM-DD.md
    analysis/       # Generated review reports
```

## Integration Policy

This skill should rely only on these integrations:
- **Linear MCP**
- **Slack MCP**
- **Google Calendar MCP**
- **glab CLI + local git**

---

## Target Person Resolution

The skill operates on a **target person**. By default the target is **Marcelo** (self-review). If the user names a team member, resolve the target using the **Team Platform Identifiers** table in `mm-overall-context.md`.

### How to resolve the target

1. Check the invocation for a name or short name (e.g., "william", "diego", "review jose's week").
2. Look up the short name in the Platform Identifiers table to get:
   - `SLACK_USER_ID`
   - `GITLAB_USERNAME`
   - `GITLAB_USER_ID` (numeric)
   - `LINEAR_ASSIGNEE` (full name string)
3. If no name is given, default to Marcelo's identifiers.

### Capabilities by target

| Capability | Marcelo (self) | Team member |
|---|---|---|
| Slack analysis | Yes — `from:<@SLACK_USER_ID>` | Yes — use their Slack user ID |
| GitLab analysis | Yes | Yes — use their username/user ID |
| Linear analysis | Yes — `assignee="me"` | Yes — `assignee="LINEAR_ASSIGNEE"` |
| Calendar analysis | Yes — use `primary` as `calendarId` | Yes — use `<email>@mashgin.com` as `calendarId` |
| Notes (Step 4) | Yes — load from `work-review/marcelo/notes/` | Yes — load from `work-review/<short_name>/notes/` |
| Goals (Step 5 & Section 3) | Yes — load from `work-review/<short_name>/goals/` | Yes — load from `work-review/<short_name>/goals/` |
| Report save path | `work-review/marcelo/analysis/` | `work-review/<short_name>/analysis/` |

---

## Mode 1: Analyze Work

**Invocation:** `/mm-work-review analyze week [name]` or `/mm-work-review analyze month [name]`

Examples:
- `/mm-work-review analyze week` → Marcelo's current week
- `/mm-work-review analyze week william` → William's current week
- `review diego's month` → Diego's current month

By default, analyze the **current** week or month. The user may specify a different period (e.g., "analyze last week", "analyze February"). Parse the intent and resolve to a concrete date range.

This mode is **non-interactive**. Do not ask questions or request permissions. Proceed autonomously from start to finish.

### Required Tool Check (Pre-flight)

Before starting any data collection, run a **pre-flight check** with a small, lightweight query to each required integration. Required tools differ by target:

| Tool | Pre-flight test | Required for |
|------|----------------|-------------|
| **Slack MCP** | `slack_search_public_and_private(query="from:<@SLACK_USER_ID> after:YYYY-MM-DD", limit=1)` | All targets |
| **glab CLI** | `glab api /user` (via Bash) | All targets |
| **Linear MCP** | `list_issues(assignee="me", limit=1)` | All targets |
| **Google Calendar MCP** | `gcal_list_events(calendarId=TARGET_EMAIL, timeMin=TODAY_START, timeMax=TODAY_END, maxResults=1)` | All targets |

**If any required tool fails the pre-flight check**, do NOT proceed. Instead:
1. **Slack DM:** Send a Slack DM to **`U05P9PDAWN4`** (Marcelo) with the failure details: `Work Review FAILED: [tool name] unreachable`.
2. **Tell the user in the chat** what failed and that the review was aborted.
3. **Stop.** Do not attempt partial data collection.

### Step 1: Determine the Period

- For **week**: resolve to ISO week boundaries (Monday to Sunday). Use the current week unless told otherwise.
- For **month**: resolve to calendar month boundaries (1st to last day). Use the current month unless told otherwise.
- If analyzing the **current** week or **current** month, clamp the end date to **today**. Do not include future days.

### Step 2: Resolve Target Person

Apply the **Target Person Resolution** logic above. Note the `short_name` (e.g., `marcelo`, `william`) — it is used for file paths and report headers throughout.

### Step 3: Check for Existing Analysis

Look in `work-review/<short_name>/analysis/` for files matching this period. File naming convention:

- Weekly: `YYYY-WXX-weekly.md` (e.g., `2026-W13-weekly.md`)
- Monthly: `YYYY-MM-monthly.md` (e.g., `2026-03-monthly.md`)

If a file already exists, name the new file with a version suffix:
- `2026-W13-weekly-v2.md`, `2026-W13-weekly-v3.md`, etc.

### Step 4: Collect Data (Parallel)

Launch parallel data collection across all applicable sources. For each source, gather **day-by-day** data for every day in the period. If a day had no activity in a category, note that explicitly.

> **Timestamp tracking:** As you collect data from each source, record the **earliest** and **latest** timestamps of any activity per day across all sources combined. These are used in Step 4e to estimate working hours.

#### 4a: Communication Analysis (Slack MCP)

> **IMPORTANT:** Use `from:<@SLACK_USER_ID>` with the resolved Slack user ID. NOT `from:@username`. Using the wrong format returns zero results.
>
> **LANGUAGE:** Team communication happens in both **English and Portuguese** (Brazilian). Messages, feedback, and context may be in either language. Parse and understand both. Do not skip or misinterpret messages because they are in Portuguese.

**Public and private channel messages:**

Search for messages sent by the target across all channels:
```
slack_search_public_and_private(query="from:<@SLACK_USER_ID> after:YYYY-MM-DD", sort="timestamp")
```

**Direct messages with Marcelo (critical for team member reviews):**

> When the target is a **team member** (not Marcelo), you MUST also read the full DM history between Marcelo and the target for the analysis period. This is where manager feedback, corrections, and coaching happen. Skipping this makes the analysis blind to the most important performance signals.

Use `slack_read_channel` with the target's Slack user ID as `channel_id` to read the DM conversation:
```
slack_read_channel(channel_id="TARGET_SLACK_USER_ID", oldest=PERIOD_START_UNIX, latest=PERIOD_END_UNIX, limit=100)
```
Paginate with `cursor` if there are more messages. Read **all** DM messages in the period.

From the DMs, extract:
- Topics discussed between Marcelo and the target
- Any feedback Marcelo gave (positive or corrective) — see **Step 4f**
- Requests or directives from Marcelo
- How the target responded to feedback (receptive, defensive, dismissive)

For each day, collect:
- Every topic/subject engaged with
- Who the communication was with
- Estimated time spent per conversation (based on message volume, thread length, response gaps)
- Threads initiated vs. threads responded to

#### 4b: Code Contribution Analysis (glab CLI)

Use the resolved `GITLAB_USERNAME` and `GITLAB_USER_ID` (numeric). All dates in ISO 8601: `YYYY-MM-DDT00:00:00Z`.

**Fetching MRs authored:**
```bash
glab api "groups/mashgin/merge_requests?author_username=GITLAB_USERNAME&updated_after=YYYY-MM-DDT00:00:00Z&updated_before=YYYY-MM-DDT23:59:59Z&scope=all&state=all&per_page=100"
```

**Fetching MRs reviewed:**
```bash
glab api "groups/mashgin/merge_requests?reviewer_username=GITLAB_USERNAME&updated_after=YYYY-MM-DDT00:00:00Z&updated_before=YYYY-MM-DDT23:59:59Z&scope=all&state=all&per_page=100"
```

**Fetching user events (commits, comments, MR actions):**
```bash
glab api "users/GITLAB_USER_ID/events?after=YYYY-MM-DD&before=YYYY-MM-DD&per_page=100"
```

> **Note:** The events endpoint requires the **numeric user ID**, not the username.

**Pagination:** If a response returns 100 items, check the `x-next-page` response header or append `&page=N`. Keep fetching until a page returns fewer than `per_page` items.

For each day, extract:
- Merge requests created (with brief description)
- Commits authored (with brief description)
- Merge requests reviewed (with brief description)
- Comments on other people's MRs

#### 4c: Task & Project Analysis (Linear MCP)

Use `assignee="me"` for Marcelo; use `assignee="LINEAR_ASSIGNEE"` (full name) for team members. Do **not** scope by team — the target may interact with tickets from any team.

**Step 1 — Tickets assigned to target, updated in the period:**
```
list_issues(assignee=TARGET_ASSIGNEE, updatedAt="PERIOD_START_ISO", limit=250, orderBy="updatedAt")
```

**Step 2 — All tickets updated in the period (broad net, no team filter):**
```
list_issues(updatedAt="PERIOD_START_ISO", limit=250, orderBy="updatedAt")
```
From this broader set, identify:
- Tickets the target created (check creator field)
- Tickets the target may have commented on (go to Step 3)

If results return 250 items, paginate using the `cursor` field.

**Step 3 — Comments left by target:**
For each unique issue from Steps 1 and 2, fetch comments:
```
list_comments(issueId="CNC-XXX", limit=250, orderBy="createdAt")
```
Filter by the target's name/ID.

> **Optimization:** For weekly reviews, the team ticket count is usually manageable (< 100). For monthly reviews, process in batches.

**Step 4 — Project status updates authored by target:**
```
get_status_updates(type="project", user=TARGET_ASSIGNEE, createdAt="PERIOD_START_ISO")
```

**Step 5 — Detailed issue data:**
For each issue "touched" by the target, call `get_issue(id="CNC-XXX")`.

**Summary of interactions to track per day:**
- Tickets created
- Tickets commented on (with comment content summary)
- Tickets where status was changed
- Tickets where priority, labels, or assignee was changed
- Tickets triaged
- Project status updates authored

#### 4d: Meetings & Calendar Analysis (Google Calendar MCP)

Use `calendarId=<short_name>@mashgin.com` (e.g., `douglas.camargo@mashgin.com`). For Marcelo use `primary`.

For each day collect:
- Every meeting or event
- Duration of each
- Attendees
- Type: 1:1, team sync, external call, focus block, etc.

#### 4e: Working Hours Estimate (derived)

Using the timestamps collected across all sources (Slack messages, GitLab events/commits, Linear updates, Calendar events), compute a rough active window per day:

- **First signal:** earliest timestamp from any source on that day
- **Last signal:** latest timestamp from any source on that day
- **Estimated active hours:** `last_signal - first_signal` (raw span, not precise time-on-task)

> This is a signal, not a measurement. A 9-hour span does not mean 9 hours of work. A short span may mean focused deep work or a light day. Use it as context, not a verdict.

Exclude calendar events that are all-day events (no meaningful start time signal). For meetings, use the meeting end time as the "last signal" only if it is the latest activity of the day.

Per day, record:
- First signal time + source (e.g., `08:42 — Slack message`)
- Last signal time + source (e.g., `19:15 — GitLab commit`)
- Estimated span (e.g., `~10h 33m`)

#### 4f: Manager Feedback Extraction (from DMs — team members only)

> Skip this step when analyzing Marcelo. This only applies to team member reviews.

From the DM messages collected in Step 4a, identify and classify **every instance** of manager feedback from Marcelo. Feedback can be in English or Portuguese. Look for:

**Corrective feedback indicators** (either language):
- Direct corrections: "investiga primeiro", "investigate first", "não pode se repetir", "this cannot happen again"
- Questioning decisions: "como assim?", "por que você fez X?", "why did you do X?"
- Expressing concern: "estou sentindo falta de", "acho que você tá", "I think you are"
- Structured written feedback (numbered points, bullet lists with specific issues)
- Requests to redo or redo work: "refaça", "redo this", "use X instead"
- Pointing out mistakes: dangerous queries, wrong escalation paths, incomplete investigation

**Positive feedback indicators:**
- Explicit praise: "show!", "mandou bem", "great job", "well done"
- Recognition of initiative or ownership
- Approval of approach or decision

**Coaching/directive indicators:**
- Suggestions for how to handle situations: "o que eu espero daqui pra frente"
- Requests to use specific tools or processes
- Guidance on prioritization or approach

For each feedback instance, record:
- **Date and time**
- **Type:** corrective, positive, or coaching
- **Summary:** 1-2 sentences describing the feedback
- **Target's response:** how did they react (receptive, defensive, acknowledged, ignored)
- **Severity:** low (minor correction), medium (process issue), high (serious mistake requiring structured feedback)

**Impact on grading (Section 6):**
- 1+ high-severity corrective feedback in a week makes `Exceeded` **impossible**
- 2+ corrective feedbacks (any severity) means `Didn't meet`. If the manager had to correct the same person twice or more in one week, the week was not solid.
- The target's **response** to feedback matters: defensive responses are a separate concern; receptive responses that lead to visible change are positive
- Positive feedback and genuine initiative can offset minor corrections, but not high-severity ones

### Step 5: Load Notes

Read all files from `work-review/<short_name>/notes/` that fall within the analysis period. Incorporate them into the analysis.

### Step 6: Load Goals

Read all relevant goal files from `work-review/<short_name>/goals/`:
- `general.md` (evergreen goals, if exists)
- `YYYY-yearly.md` (yearly goals for the year being analyzed)
- `YYYY-MM-monthly.md` (monthly goals, if analyzing that month or a week within it)
- `YYYY-WXX-weekly.md` (weekly goals, if analyzing that specific week)

### Step 7: Load Previous Analyses (Trends)

Before generating the report, load the **last 4 completed analysis files** for the same target person from `work-review/<short_name>/analysis/`. Combined with the current period, this gives a 5-week (or 5-month) window for trend comparison.

- For weekly reviews: look for the 4 most recent `*-weekly.md` files (excluding versioned files like `-v2.md`)
- For monthly reviews: look for the 4 most recent `*-monthly.md` files
- If fewer than 4 prior analyses exist, use what is available. Note gaps.
- Extract from each: time split percentages, active window avg, meeting load, shipping output, grade (if present)

This data feeds Section 5 of the report.

### Step 8: Generate the Report

Produce a report with the following structure. When analyzing Marcelo, write in his personal style (see `mm-overall-context.md`). For team members, write in a factual, manager-perspective tone — observations, not judgments.

#### Header

```markdown
# Work Review: [Name] — [Week X, YYYY] or [Month YYYY]
**Person:** [Full Name] (@short_name)
**Period:** YYYY-MM-DD to YYYY-MM-DD
**Generated:** YYYY-MM-DD
```

#### Section 0: Executive Summary

This section is also used as the **Slack DM delivery message**. Format it exactly as shown below — no markdown tables, no headers with `#`, no `---` dividers. Use `**bold**` for labels. Avoid `~` in text (triggers strikethrough).

```
**[NAME IN CAPS] — WEEK XX, YYYY — Mon DD–DD** (or MONTH YYYY for monthly)

**Summary:** [1-2 sentence high-signal overview. What kind of week was it? What was the biggest theme? What got done despite it?]

⏱ **Active window:** min: Xh (Day) · max: Xh (Day) · avg: Xh Xm
🔥 **Incidents:** [list or "None"]
🚢 **Shipped:** X MRs merged · X MRs reviewed · [other concrete deliverable]
🤝 **Meetings:** Xh Xmin (XX% of week)
👥 **Top people:** [Name] · [Name] · [Name] · [Name]

**Time split:**
(wrap the 7 lines below in triple backticks to render as a Slack code block — the opening and closing triple backticks MUST be on their own lines, separate from the data)
Meetings        XX%  XXh XXm
Communication   XX%  XXh XXm
Code review     XX%  XXh XXm
Coding          XX%  XXh XXm
Incidents       XX%  XXh XXm
Planning        XX%  XXh XXm
Others          XX%      —

**Trends (last 5 weeks):** [1 sentence — is the pattern improving, stable, or degrading? Call out the sharpest signal, e.g. "Meeting load up 3 weeks in a row" or "Coding output recovering after 2 slow weeks"]

**Grade:** [Didn't meet | Meet | Exceeded] — [one sentence justification, honest and direct]

🏆 **Big win:** [Only include if something truly deserves kudos. Omit if nothing stands out.]
📌 **1:1 agenda:** [1-2 items that need a real conversation. Only include if there is something worth flagging.]

⚠️ **Watch this:**
• [Flag 1 — one punchy sentence]
• [Flag 2 — one punchy sentence]
```

> - Only include `⚠️ Watch this` if there are actual flags. Omit if the week was clean.
> - Only include `🏆 Big win` if something genuinely stands out — not every week deserves one.
> - Only include `📌 1:1 agenda` if there is something real to discuss. Do not pad it.
> - The `~` character must never appear in the message text — it triggers strikethrough in Slack. Write "approx" or just omit it.
> - Be honest and critical on the grade. A `Meet` is not a compliment — it is neutral. Reserve `Exceeded` for weeks that genuinely stand out.
> - **For team members:** The grade in the executive summary MUST be consistent with the grade in Section 6. Apply the same grading constraints from Step 4f (manager feedback). If Marcelo had to give corrective feedback in DMs, the executive summary grade must reflect that.

When the report is complete, echo the full **Section 0 block** (not just the Summary line) in the conversational response to the user. This is what they will see in chat.

#### Section 1: Daily Breakdown

For each day, merge data from all applicable sources:
- **Active window:** first signal → last signal, estimated span (from Step 4e)
- What was discussed (Slack)
- What was built or reviewed (GitLab)
- What was tracked or triaged (Linear)
- What was attended (Calendar)
- Any explicit notes from `work-review/<short_name>/notes/`

For monthly reviews, keep daily entries concise (3-5 bullet points). For weekly, more detail is fine.

#### Section 2: Energy Distribution

Aggregate across the period:
- **Working hours estimate per day:** table of first signal, last signal, and span for each day with activity
- **Total estimated time per category:** communication, coding, code review, task management, meetings
- **Percentage split** across categories
- **Top topics and projects** by time consumed
- **Top people** interacted with most frequently
- **Patterns or anomalies** (e.g., "Tuesday and Thursday were meeting-heavy", "worked past 20:00 on 3 days")

For monthly reports, also break down per week.

#### Section 3: Goal Alignment

For each loaded goal:
- State the goal
- Assess whether the work done moved toward or away from it
- Provide specific evidence
- Give a **verdict**: On Track, Needs Attention, Off Track, or Not Started
- If Off Track: explain what consumed the time instead

Be honest and direct. Do not sugarcoat.

#### Section 4: Key Takeaways

5-8 items covering:
- Biggest energy sinks
- Surprises (things that took more time than expected)
- Wins (goals advanced, problems solved)
- Risks (patterns that, if continued, will cause problems)
- Concrete suggestions for the next period

#### Section 5: Trends (Last 5 Weeks)

Compare the current period against the last 4 analyses loaded in Step 7. If fewer than 4 prior analyses exist, note how many weeks of data are available and proceed.

Structure:

**5-week comparison table:**

| Week | Avg day | Meetings | Coding | Code review | Incidents | MRs shipped | Grade |
|------|---------|----------|--------|-------------|-----------|-------------|-------|
| W09  | ...     | ...      | ...    | ...         | ...       | ...         | ...   |
| W10  | ...     | ...      | ...    | ...         | ...       | ...         | ...   |
| ...  | ...     | ...      | ...    | ...         | ...       | ...         | ...   |
| **W13 (current)** | ... | ... | ... | ... | ... | ... | ... |

**Trend signals** — for each dimension, call out the direction:
- Meeting load: increasing / stable / decreasing
- Coding output: recovering / stable / declining
- Code review volume: ...
- Incident load: ...
- Active window (workload signal): ...
- Grade trajectory: ...

**Pattern narrative:** 2-4 sentences synthesizing what the trend line is saying. Is the person burning out? Is output recovering? Is meeting load crowding out deep work? Be specific — point to the data.

#### Section 6: Performance Assessment

> **Only include this section when the target is a team member.** Skip entirely when analyzing Marcelo's own week.

This section is Marcelo's private management record. Write in a direct, manager-to-manager tone. No softening.

**Wins:**
List concrete things that went well this period. Focus on things that were genuinely good — not just "did their job." Each win should have a brief explanation of why it matters.

**Attention points:**
List things that need improvement, follow-up, or a direct conversation. Be specific. Avoid vague observations like "could communicate better." Instead: "Sent incomplete information to Circle K QA before understanding root cause — created confusion that required correction."

**Manager feedback summary (from Step 4f):**
List every feedback instance extracted from DMs, with date, type, summary, and the target's response. This section ensures that DM-based coaching and corrections are visible in the written record and directly inform the grade.

**Grade: [Didn't meet | Meet | Exceeded]**

Grading rubric:
- **Didn't meet:** dropped the ball on something important, had to be chased for updates, made public mistakes that required correction, needed excessive guidance, did not follow process, let a team or customer down.
- **Meet:** solid week, expected output delivered, nothing outstanding, nothing broken. The baseline.
- **Exceeded:** went above and beyond in a way that was visible and meaningful — took initiative, unblocked others, shipped more than expected, handled a crisis exceptionally well, or demonstrated clear growth.

> **Grading constraints from manager feedback (Step 4f):**
> - If Marcelo gave **any high-severity corrective feedback** during the period, the grade CANNOT be `Exceeded`. Period.
> - If Marcelo gave **2 or more corrective feedbacks** (any severity), the grade is `Didn't meet`. Two corrections in one week means the week was not solid.
> - If the target was **defensive** when receiving feedback, that is an additional negative signal (separate from the original issue).
> - If the target **acknowledged mistakes and visibly improved** within the same period, that is a positive signal but does not erase the original issue.
> - Output volume (MRs shipped, tickets created) does NOT compensate for process failures, dangerous mistakes, or poor incident response that required manager intervention.
>
> The DM channel between Marcelo and a team member is the most reliable signal for how the week actually went. Public channel activity shows what was visible to others. DMs show what Marcelo had to correct privately. Both matter, but when they conflict, DMs take precedence for grading.

> Be very honest and critical. A `Meet` is not a compliment — it is a neutral rating. `Exceeded` should be rare and earned. If the grade is `Didn't meet`, name specifically what was missed.

**Justification:** 2-4 sentences explaining the grade with specific evidence from the period.

**Suggestions for next period:**
2-3 concrete, actionable suggestions. Not generic advice. Tied to what was observed this week.

**1:1 agenda items:**
Topics that should be discussed in the next 1:1. Only include if there is something real — a pattern to address, a win to recognize formally, a decision that needs alignment. Do not pad this list.

### Step 9: Save the Report

Write the report to `{{REPO_ROOT}}/work-review/<short_name>/analysis/` using the naming convention from Step 3. Create the directory if it doesn't exist.

### Step 10: Deliver the Report

> ⚠️ **ALWAYS send to Marcelo only.** Never send to the person being reviewed. This applies regardless of who the target person is.

1. **Slack DM:** Send the executive summary as a Slack DM to **`U05P9PDAWN4`** (Marcelo's Slack user ID — hardcoded, never inferred from target).
3. **Commit and push to GitLab:**
   ```bash
   git -C {{REPO_ROOT}} pull --rebase
   git -C {{REPO_ROOT}} add work-review/<short_name>/analysis/<filename>.md
   git -C {{REPO_ROOT}} commit -m "Work Review: [Name] — <period description>"
   git -C {{REPO_ROOT}} push
   ```
4. **Always:** Print a summary to the terminal confirming the report was saved, delivered, and pushed.

---

## Mode 2: Add a Note

**Invocation:** `/mm-work-review note <text>` or "note for my review: ..."

Quick capture mode. If no target is specified, defaults to Marcelo.

### Steps

1. Determine today's date.
2. Resolve the target person using the **Target Person Resolution** logic defined above (default: `marcelo`). Target file: `{{REPO_ROOT}}/work-review/<short_name>/notes/YYYY-MM-DD.md`
3. If the file does not exist, create it with a header:
   ```markdown
   # Notes for YYYY-MM-DD
   ```
4. **Append** the note. Never overwrite existing content. Format:
   ```markdown

   ## HH:MM
   <note text>
   ```
5. Commit and push:
   ```bash
   git -C {{REPO_ROOT}} pull --rebase
   git -C {{REPO_ROOT}} add work-review/<short_name>/notes/YYYY-MM-DD.md
   git -C {{REPO_ROOT}} commit -m "Note: YYYY-MM-DD"
   git -C {{REPO_ROOT}} push
   ```
6. Confirm to the user.

---

## Mode 3: Goal Management

Goals apply to any team member. If no target is specified, defaults to Marcelo.

### Add a Goal

**Invocation:** `/mm-work-review goal add` or "add a goal"

Help structure a goal that is clear, achievable, trackable, and time-bound.

#### Goal File Format

```markdown
# [Goal Title]

**Period:** [weekly YYYY-WXX | monthly YYYY-MM | yearly YYYY | general]
**Created:** YYYY-MM-DD
**Status:** Active

## Description
[1-3 sentences describing the goal]

## Success Criteria
- [ ] [Specific, measurable criterion 1]
- [ ] [Specific, measurable criterion 2]
- [ ] [Specific, measurable criterion 3]

## Key Results / Indicators
- [How you will know you are making progress]
- [What data or artifacts to look at]

## Notes
[Any context, constraints, or dependencies]
```

#### File Naming

| Period | File Name | Example |
|--------|-----------|---------|
| General | `general.md` | `general.md` |
| Yearly | `YYYY-yearly.md` | `2026-yearly.md` |
| Monthly | `YYYY-MM-monthly.md` | `2026-03-monthly.md` |
| Weekly | `YYYY-WXX-weekly.md` | `2026-W13-weekly.md` |

If a file for that period already exists, **append** the new goal (separated by `---`).

After saving, commit and push:
```bash
git -C {{REPO_ROOT}} pull --rebase
git -C {{REPO_ROOT}} add work-review/<short_name>/goals/<filename>
git -C {{REPO_ROOT}} commit -m "Goal: <goal title>"
git -C {{REPO_ROOT}} push
```

### Review Goals

**Invocation:** `/mm-work-review goal review` or "review my goals"

1. Read all files in `{{REPO_ROOT}}/work-review/<short_name>/goals/`.
2. Present a summary table:
   ```
   | Period | Goal | Status | Created |
   |--------|------|--------|---------|
   ```
3. For each active goal, briefly assess current alignment.

### Delete a Goal

**Invocation:** `/mm-work-review goal delete` or "delete a goal"

1. Read all files in `{{REPO_ROOT}}/work-review/<short_name>/goals/`.
2. List all goals with an index number.
3. Ask the user which goal to delete.
4. If the file contains only one goal, delete the file.
5. If the file contains multiple goals (separated by `---`), remove only the specified goal.
6. Commit and push:
   ```bash
   git -C {{REPO_ROOT}} pull --rebase
   git -C {{REPO_ROOT}} add -A work-review/<short_name>/goals/
   git -C {{REPO_ROOT}} commit -m "Remove goal: <goal title>"
   git -C {{REPO_ROOT}} push
   ```
7. Confirm the deletion.

---

## Required Integrations

| Tool | Required For | Required? |
|------|-------------|-----------|
| **Slack MCP** | Communication analysis, fallback delivery | Required for analyze |
| **glab CLI** | Code contribution analysis | Required for analyze |
| **Linear MCP** | Task and project analysis | Required for analyze |
| **Google Calendar MCP** | Meeting analysis (all targets) | Required for analyze |
| **Slack MCP** | Delivery of reports via DM | Required for delivery |
| **git** | Committing and pushing files | Required for all modes |

---

## Known Blind Spots

| Blind spot | Why | Future improvement? |
|---|---|---|
| **Notion edits** | No Notion MCP integrated for tracking doc writing/editing time | Could add Notion MCP and scan page edit history |
| **PagerDuty on-call work** | PagerDuty MCP is connected but not queried | Could add: incidents paged, alerts acked, time-to-ack |
| **Slack messages read but not replied to** | Slack search only indexes sent messages | Out of scope (no read receipt API) |
| **Linear tickets viewed without interaction** | No view tracking in Linear API | Out of scope |
| **Linear comment scan is N+1** | No "all my comments" query; we call `list_comments` per team ticket | Acceptable for weekly (~50 tickets), monitor for monthly |

---

Built on: {{BUILD_DATE}}
