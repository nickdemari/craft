---
name: using-craft
description: How Craft's decision skills fit together and when to load each one. Shown at session start.
---

Craft, a plugin in this session, helps make the architecture decisions an app needs to grow to its scale target, and
keep to them. Each decision is saved as a record (an ADR) in the app's `docs/decisions/`.

Before you answer or write code, load the skill that fits:

| When | Skill |
|---|---|
| A new app, site or game; "what stack should this use?"; "what should this app decide?"; an app that has to scale in traffic or in screens and features; ADRs for an existing app | `craft:mapping-decisions` |
| A choice that's expensive to undo (database, sign-in, payments, hosting, background jobs, a major library) that no record settles | `craft:choosing` |
| The user picked an option, or confirmed choices to write down | `craft:recording` |
| A change to something a record covers, such as a new dependency, service or pattern in that area | `craft:keeping-to-decisions` |
| The app is slow under load, a queue backs up, builds or teams keep tripping over each other, or the app nears its scale target | `craft:keeping-to-decisions` |
| Adding or correcting one of Craft's stack guides | `craft:writing-stack-guides` |

- Don't build anything that depends on an open choice until its record exists.
- A choice that's easy to change later isn't a decision. Make the call, say why in a line, and carry on.
- Fixes, small edits, questions and go-aheads need none of these.
- The user's own instructions (their messages, `CLAUDE.md`, `AGENTS.md`) come first.
