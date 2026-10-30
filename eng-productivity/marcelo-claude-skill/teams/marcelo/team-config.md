# Marcelo's Team Config

> **Owner:** Marcelo Magnani. Edit this file directly to update your roster, focus areas, signal sources, or what you want the report to surface.
>
> The skill in `skills/marcelo-team-review/SKILL.md` reads this file plus `team-context.md` (org-wide) plus `review-playbook.md` (analysis logic).

---

## Manager

| Field | Value |
|-------|-------|
| Name | Marcelo Magnani |
| Short name | `marcelo` |
| Slack user ID | `U05P9PDAWN4` |
| Email | `marcelo.magnani@mashgin.com` |
| GitLab username | `marcelomagnani` |
| GitLab user ID | `158242` |
| GitLab brain-dump repo | `marcelomagnani/mashgin-brain-dump` |
| Linear assignee | `Marcelo Magnani` |
| Role | Engineering Lead — Tech Lead + EM hybrid for Checkout & Cloud |

---

## Roster

| Short | Full name | Email | Slack ID | GitLab user | GitLab ID | Linear assignee | Focus area |
|-------|-----------|-------|----------|-------------|-----------|-----------------|------------|
| `diego` | Diego Pereira da Silva | `diego.silva@mashgin.com` | `U08BSDQKU94` | `diego.silva19` | `26136264` | `Diego Pereira da Silva` | Backend — Circle K, Creator, Cloud/reports, LIFT, Aurus, Fuel API |
| `douglas` | Douglas Camargo | `douglas.camargo@mashgin.com` | `U02GT2L54BT` | `douglas.camargo` | `9870452` | `Douglas Camargo` | Frontend — KioskZero, Byte/Order App/KDS, Kiosk customer UI |
| `jose` | José Felipetto | `jose.felipetto@mashgin.com` | `U025XKCE681` | `jose.felipetto1` | `9144265` | `José Felipetto` | Backend — Fuel API, QA Assistant, Kiosk backend (race conditions, events) |
| `sergey` | Sergey Zakharchenko | `sergey.zakharchenko@mashgin.com` | `U08JZKDSADP` | `sergey.zakharchenko` | `26839787` | `Sergey Zakharchenko` | Frontend — Kiosk cashier UI, Kiosk backend (cashier experience) |
| `william` | William Azevedo de Paula | `william.azevedodepaula@mashgin.com` | `U032EACT8Q1` | `williamazevedo` | `10884762` | `William Azevedo de Paula` | Backend — Fleet, Commander, Stats/Origin, cloud services |
| `gustavo` | Gustavo C. Sales | `gustavo.sales@mashgin.com` (Slack) / `gustavo.campossales@mashgin.com` (Linear — different alias!) | `U05U76KRQBZ` | `guscsales` | `18118860` | `Gustavo Sales` (Linear stores as "Gustavo Sales", display name `gus`) | Frontend (temp) — C-store vertical, Fleet, jobs queue, logs UI |

**Manager-as-IC:** Marcelo is also analyzed as an individual contributor. Treat `marcelo` as a roster entry for per-engineer analysis.

---

## Current projects

- _Update this list weekly. Each project should map to the engineer(s) primarily on it._
- TODO Marcelo: list active C&C projects + owners.

---

## Team's signal sources

### Linear team(s)
- `Checkout & Cloud` (key: `CNC`)

### Slack channels — project work
- `#eng-checkout-and-cloud`
- TODO: list project-specific channels

### Slack channels — kiosk non-critical / interruptions (overrides org defaults)
- `#kiosk-non-critical` (org default)
- `#esc-circlek`
- `#esc-*` (other escalation channels)
- TODO: list any C&C-specific support channels

### Linear labels — kiosk non-critical
- `bug`, `kiosk-support`, `customer-issue`, `URGENT`, `dobromir-fires` (org defaults apply)

### What "project work" means for this team
- MRs in cycle tickets in the `CNC` Linear team
- MRs in repos: TODO list primary C&C repos

---

## What we own (Checkout & Cloud)

**Kiosk side:** everything customers and cashiers interact with, plus all in-kiosk logic that makes checkout happen.

**Cloud side:** Cloud, Creator, Backend, Order, Reporting, Mashlibs, Mobile Ordering, and related services.

**We do NOT own:** mashtools, Fleet (infra), Commander (infra), stats.mashgin.com, Vision, Origin, Gorigin, GUD-To-C, KAM tool, kiosk vision debug/training tools, or ingestors.

---

## Team values and principles

1. We make features work. When something breaks, we take ownership, fix it, and learn.
2. We are guardians of our codebase. We care about code quality.
3. We move fast when needed, but speak up when quality is at risk.
4. Pragmatism over perfection. We accept non-ideal solutions when they help us move forward, but we track them.
5. We communicate the value of refactoring.
6. We stay focused but not blind. Quick fixes outside our scope: do it. Not quick: note it, discuss as a team.
7. We document our decisions.
8. We back each other up. No one fights production issues alone.
9. We respect team boundaries but collaborate whenever it makes sense.
10. Code review quality is as important as the code you write.

---

## What I want surfaced (Marcelo's preferences)

- I prefer data over opinions. Show me numbers, ticket IDs, MR titles.
- I value people who take ownership and communicate proactively. Surface anyone who is consistently shipping without being chased.
- Flag anyone whose project share has dropped two weeks in a row — I want to know if they're stuck or pulled into firefighting.
- For team-member reports, I want a "DM follow-up needed" section if the data shows something I'd normally only catch in our 1:1. (TODO: I'll edit this section over time as I learn what's useful.)

### Writing style for my team's reports

- English is not my first language. Prefer simple, direct sentences.
- No contractions ("do not" not "don't"), no em dashes.
- Avoid filler ("furthermore", "moreover").
- Be honest. A neutral observation is better than padded praise.

### Per-engineer focus notes

| Engineer | Note |
|----------|------|
| diego | TODO |
| douglas | TODO |
| jose | TODO |
| sergey | TODO |
| william | TODO |
| gustavo | TODO |

(Edit as patterns emerge — these get appended to that engineer's individual report.)
