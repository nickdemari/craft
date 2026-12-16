---
name: mapping-decisions
description: List the architecture decisions an app's stack needs, and which are recorded, made but not recorded, recommended, or still open. Use when starting a new app, site or game, when asked what stack a project should use or what an app should decide, when asked to write ADRs or document an existing app's architecture, or before work that needs a choice no record covers.
---

Find the decisions this app's stack needs and show where each one stands. Don't write any of the app.

## 1. Read the stack

- **An existing app:** read the dependency and lock files, config and infrastructure files (hosting, CI, database,
  auth), `CLAUDE.md`, `AGENTS.md`, the README, and the records the session note lists (`docs/decisions/`, `docs/adr/`
  or `doc/adr/`).
- **A new app:** if you don't know what it does, who uses it and where, ask. One message, three questions at most. If
  its stack isn't chosen yet, the first decisions are the stack's layers that this app needs, such as screens, server,
  data, sign-in, payments and hosting.

## 2. Read the guides

Each guide lists the decisions worth making on one stack and what separates the options:

| Guide | Use when |
|---|---|
| `${CLAUDE_SKILL_DIR}/stacks/rails.md` | `Gemfile` lists `rails` |
| `${CLAUDE_SKILL_DIR}/stacks/flutter-firebase.md` | `pubspec.yaml` depends on `flutter`, and on `firebase_core` or a `firebase.json` exists beside it |
| `${CLAUDE_SKILL_DIR}/stacks/react-supabase.md` | `package.json` lists `react`, and `@supabase/supabase-js` or a `supabase/config.toml` exists |

Read the guide for each stack the project's files show, the user names, or a recorded choice settles. When a choice
settles the stack later, read that guide and add its decisions to the map. For anything no guide covers, work out the
decisions the same way: what is expensive to undo, and what other choices depend on.

## 3. Sort them

Give each decision one status:

- **Recorded:** a record settles it. Give its number.
- **In the code:** the app has made it, but no record says so. Name the files that show it.
- **Recommended:** a rule from a guide that the app doesn't record yet.
- **Open:** nothing settles it, and this app needs it.

Leave out what doesn't apply to this app, and small choices that are easy to change later. Make those yourself and say
so in a line.

## 4. Show the map

One list in the order the decisions depend on each other, each with its status and a few words. Mark the one the work
in hand needs first. Ask which to take on, and write nothing until they answer. Then:

- Open: `craft:choosing`, one at a time.
- In the code and Recommended: `craft:recording`, for the ones they confirm.
