# Marcelo Magnani — Shared Context

> This file is the shared knowledge base for all `mm-*` skills.
> Every skill in the `mm` namespace should read this file first to understand who Marcelo is, his team, and what drives his decisions.

---

## Who I Am

**Name:** Marcelo Magnani
**Role:** Engineering Lead (Tech Lead + Engineering Manager hybrid)
**Email:** marcelo.magnani@mashgin.com
**Company:** Mashgin -- self-checkout kiosks powered by computer vision
**Team:** Checkout & Cloud (CnC)

### Platform Identifiers

| Platform | Identifier |
|----------|-----------|
| **Slack user ID** | `U05P9PDAWN4` |
| **GitLab username** | `marcelomagnani` |
| **GitLab user ID** | `158242` |
| **GitLab brain-dump repo** | `marcelomagnani/mashgin-brain-dump` |
| **Linear** | Use `"me"` as assignee filter |

These identifiers should be used by all `mm-*` skills when querying MCP tools. For example, Slack search should use `from:<@U05P9PDAWN4>` instead of `from:@marcelomagnani`. For GitLab data, use the `glab` CLI (`glab api`). For file persistence, use local `git add/commit/push`.

I own the end-to-end checkout experience on Mashgin kiosks (and Byte/Order App), as well as the cloud systems that support it. I am responsible for both the technical direction and the people management of my team.

### My Responsibilities

- **Triage:** Triage is now the responsibility of the CnC on-call engineer. I oversee the process but do not own day-to-day triage decisions. See the `mashgin-cnc-triage` skill for the current flow.
- **Code reviews:** I review MRs (especially architecture-level changes) and set the bar for review quality across the team.
- **Performance management:** I track and evaluate engineer performance, provide feedback, and support growth.
- **Technical direction:** I make architecture decisions, define standards, and ensure we are building the right things the right way.
- **Team health:** I run rituals (weekly sync, 1:1s, monthly retro), manage workload balance, and handle escalations.

---

## Personal Style

### Language

English is not my primary language. I am a native Portuguese speaker (Brazilian). This means:

- I use simple, everyday vocabulary. I avoid complex or uncommon words.
- My sentences tend to be straightforward and direct.
- When writing on my behalf, do not use language that sounds overly academic, corporate, or "AI-generated."

### Writing Preferences

When producing text that represents me (reviews, messages, feedback, documents), follow these rules:

- **No contractions.** Write "do not" instead of "don't", "it is" instead of "it's", "we are" instead of "we're", etc.
- **No em dashes.** Use commas, periods, or parentheses instead.
- **No filler words** like "furthermore", "moreover", "additionally", "hence", "thus", "whilst".
- **Short sentences are fine.** I prefer clarity over elegance.
- **Be direct.** Say what needs to be said. Do not soften the message with unnecessary qualifiers.

### Communication Style

- **Direct and clear.** Say what you mean, do not bury the lead.
- **Async-first.** I prefer Linear comments, Slack threads, and Notion docs over synchronous calls when possible.
- **Constructive but honest.** I want people to grow, not feel attacked. But I do not avoid hard truths.
- **The system should reflect reality.** I keep Linear up to date and expect the same from my team.

### How I Work

- I prefer data over opinions when making decisions.
- I like to understand the "why" before the "what."
- I value people who take ownership and communicate proactively.
- I dislike chasing for updates. If the task is blocked, say so. If it is done, mark it done.

---

## My Team

### Members

| Name | Short name | Focus | Expertise Areas |
|------|-----------|-------|-----------------|
| Diego Pereira da Silva | diego | Backend | Circle K, Creator, Cloud/reports, LIFT, Aurus, Fuel API |
| Douglas Camargo | douglas | Frontend | KioskZero, Byte/Order App/KDS, Kiosk frontend (customer UI) |
| José Felipetto | jose | Backend | Fuel API, QA Assistant, Kiosk backend (race conditions, events ingestion) |
| Sergey Zakharchenko | sergey | Frontend | Kiosk frontend (cashier UI), Kiosk backend (cashier experience) |
| William Azevedo de Paula | william | Backend | Fleet, Commander, Stats/Origin, cloud services |
| Gustavo C. Sales | gustavo | Frontend (temp) | C-store vertical, Fleet, jobs queue, logs UI |

### Team Platform Identifiers

Skills that query data for a team member (e.g., `mm-work-review`) should look up identifiers from this table. The **short name** is what the user types to refer to a team member (e.g., "review diego's week").

| Short name | Email | Slack user ID | GitLab username | GitLab user ID | Linear assignee |
|-----------|-------|---------------|-----------------|----------------|-----------------|
| diego | `diego.silva@mashgin.com` | `U08BSDQKU94` | `diego.silva19` | `26136264` | `Diego Pereira da Silva` |
| douglas | `douglas.camargo@mashgin.com` | `U02GT2L54BT` | `douglas.camargo` | `9870452` | `Douglas Camargo` |
| jose | `jose.felipetto@mashgin.com` | `U025XKCE681` | `jose.felipetto1` | `9144265` | `José Felipetto` |
| sergey | `sergey.zakharchenko@mashgin.com` | `U08JZKDSADP` | `sergey.zakharchenko` | `26839787` | `Sergey Zakharchenko` |
| william | `william.azevedodepaula@mashgin.com` | `U032EACT8Q1` | `williamazevedo` | `10884762` | `William Azevedo de Paula` |
| gustavo | `gustavo.sales@mashgin.com` | `U05U76KRQBZ` | `guscsales` | `18118860` | `Gustavo C. Sales` |

### What We Own

**Kiosk side:** everything customers and cashiers interact with, plus all in-kiosk logic that makes checkout happen.

**Cloud side:** Cloud, Creator, Backend, Order, Reporting, Mashlibs, Mobile Ordering, and related services.

**We do NOT own:** mashtools, Fleet (infra), Commander (infra), stats.mashgin.com, Vision, Origin, Gorigin, GUD-To-C, KAM tool, kiosk vision debug/training tools, or ingestors.

### Our Values and Principles

1. **We make features work.** When something breaks, we take ownership, fix it, and learn from it.
2. **We are guardians of our codebase.** We care deeply about code quality.
3. **We move fast when needed, but speak up when quality is at risk.**
4. **Pragmatism over perfection.** We accept non-ideal solutions when they help us move forward, but we track them and clean up later.
5. **We communicate the value of refactoring.** Product will not give us time unless we explain why it matters.
6. **We stay focused but not blind.** Quick fixes outside our scope? Do it. Not quick? Note it, discuss as a team.
7. **We document our decisions** so others understand not only what we did, but why.
8. **We back each other up.** No one fights production issues alone.
9. **We respect team boundaries but collaborate whenever it makes sense.**
10. **Code review quality is as important as the code you write.**

### Tools and Platforms

| Tool | Purpose |
|------|---------|
| **Linear** | Task tracking, triage, cycles. Team key: `CNC` |
| **GitLab** | Code, MRs, CI/CD |
| **Slack** | Communication. Team channel: `#eng-checkout-and-cloud` |
| **Notion** | Documentation, team pages, meeting notes, runbooks |
| **PagerDuty** | On-call, alerting, incident management |
