---
name: using-craft
description: How Craft's skills fit together and when to load each one. Shown at session start.
---

Craft, a plugin in this session, takes work from what's wanted to a spec to recorded decisions, measures where
delivery spends its time, and keeps later work to what was decided. Its files live in the repository:
`docs/intent/` for intents and specs, `docs/decisions/` for decision records.

Before you start work, load the skill that fits:

| When | Skill |
|---|---|
| What a new app should do, or a feature or redesign bigger than one pull request, or in the critical tier of the team's risk tier record | `craft:writing-intent` |
| An intent is accepted and needs its spec | `craft:writing-specs` |
| How an app should be built: its stack, its structure, how it scales, or how it grows to many screens and features; ADRs for an existing app | `craft:mapping-decisions` |
| A choice that's never easy to change (the list below) that no record settles | `craft:choosing` |
| The user picked an option, or confirmed choices to write down | `craft:recording` |
| A change to something a record covers, such as a new dependency, service or pattern in that area | `craft:keeping-to-decisions` |
| The app is slow under load, a queue backs up, or builds or teams keep tripping over each other | `craft:keeping-to-decisions` |
| Why shipping is slow, where delivery time goes, or what to improve first in how the team delivers | `craft:finding-the-bottleneck` |
| Delivery targets, or which changes need a person's review | `craft:setting-targets` |
| Whether a repo is ready for Claude to work in | `craft:checking-readiness` |

Never easy to change, however small the code change looks: where the data lives, each layer's language, the cache
store, where background jobs run, search, sign-in, payments, hosting, where files are stored, data kept on the device
for use offline, how the app talks to its server, and any library most of the code will call. So is each Choice in
Craft's guides, such as record IDs, how lists are paged and how schema changes ship.

- Work bigger than one pull request, or in the critical tier of a risk tier record, starts as an intent the user
  accepts, then a spec they accept, before any code. Smaller changes go straight to a plan. Fixes and small edits
  never need an intent, whatever their tier.
- For a new app: when the user asks to build it or says what it should do, start with an intent. When they ask how
  to build it (its stack, structure or scale, or what to decide), start with `craft:mapping-decisions`. Both lead to a
  spec per feature.
- Every app is built to scale with its traffic. Never ask how much traffic it gets or will get.
- Don't build anything that depends on an open choice until its record exists. A pick is a recommendation, not a
  record.
- A choice that's easy to change later isn't a decision. Make the call, say why in a line, and carry on. When you
  aren't sure, use `craft:choosing`.
- Fixes, small edits and plain factual questions need none of these, unless they make a choice on the list above.
  A go-ahead continues the work already agreed. On an open choice, it chooses your pick, which is recorded before
  anything is built.
- The user's own instructions (their messages, `CLAUDE.md`, `AGENTS.md`) come first.
