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
| How a new app should be built: its stack, its structure, the scale it must reach in traffic or in screens and features; ADRs for an existing app | `craft:mapping-decisions` |
| A choice that's expensive to undo (database, sign-in, payments, hosting, background jobs, a library most of the code will depend on) that no record settles | `craft:choosing` |
| The user picked an option, or confirmed choices to write down | `craft:recording` |
| A change to something a record covers, such as a new dependency, service or pattern in that area | `craft:keeping-to-decisions` |
| The app is slow under load, a queue backs up, builds or teams keep tripping over each other, or the app nears its scale target | `craft:keeping-to-decisions` |
| Why shipping is slow, where delivery time goes, or what to improve first in how the team delivers | `craft:finding-the-bottleneck` |
| Delivery targets, or which changes need a person's review | `craft:setting-targets` |
| Whether a repo is ready for Claude to work in | `craft:checking-readiness` |
| Adding or correcting one of Craft's guides | `craft:writing-stack-guides` |

- Work bigger than one pull request, or in the critical tier of a risk tier record, starts as an intent the user
  accepts, then a spec they accept, before any code. Smaller changes go straight to a plan. Fixes and small edits
  never need an intent, whatever their tier.
- For a new app: when the user asks to build it or says what it should do, start with an intent. When they ask how
  to build it (its stack, structure or scale, or what to decide), start with `craft:mapping-decisions`. Both lead to a
  spec per feature.
- Don't build anything that depends on an open choice until its record exists. A guide's pick is a recommendation, not
  a record.
- A choice that's easy to change later isn't a decision. Make the call, say why in a line, and carry on. Anything a
  guide lists under Choices is not easy to change: when you aren't sure, use `craft:choosing`, which opens the
  guide.
- Fixes, small edits and plain factual questions need none of these. A go-ahead continues the work already agreed. On an open
  choice, it chooses your pick, which is recorded before anything is built.
- The user's own instructions (their messages, `CLAUDE.md`, `AGENTS.md`) come first.
