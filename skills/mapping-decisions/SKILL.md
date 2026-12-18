---
name: mapping-decisions
description: List the architecture decisions an app needs to grow to its scale target, and which are recorded, made but not recorded, recommended, open now, or waiting for a signal. Use when a new app's intent is accepted and its stack and structure are next, when asked what stack a project should use or what an app should decide, when an app has to scale, handle much more traffic, or grow to many screens and features, when asked to write ADRs or document an existing app's architecture, or before work that needs a choice no record covers.
---

Find the decisions this app needs to reach its scale target, and show where each one stands. Don't write any of the app.

## 1. Read what's there

For an existing app: the dependency and lock files, config and infrastructure files (hosting, CI, database, auth),
`CLAUDE.md`, `AGENTS.md`, the README, and the records the session note lists (`docs/decisions/`, `docs/adr/` or
`doc/adr/`).

## 2. Read the guides

Before asking anything, read two guides, for every app: `${CLAUDE_SKILL_DIR}/scale.md` for load and data, and
`${CLAUDE_SKILL_DIR}/app-size.md` for many screens, features and people. Each stack guide lists the decisions worth
making on one stack and what separates the options:

| Guide | Use when |
|---|---|
| `${CLAUDE_SKILL_DIR}/stacks/rails.md` | `Gemfile` lists `rails` |
| `${CLAUDE_SKILL_DIR}/stacks/flutter-firebase.md` | `pubspec.yaml` depends on `flutter`, and on `firebase_core` or a `firebase.json` exists beside it |
| `${CLAUDE_SKILL_DIR}/stacks/react-supabase.md` | `package.json` lists `react`, and `@supabase/supabase-js` or a `supabase/config.toml` exists |

Read the guide for each stack the project's files show, the user names, or a recorded choice settles. When a choice
settles the stack later, read that guide and add its decisions to the map. When a shared guide and a stack guide
cover the same decision, list it once, in the stack guide's words. For anything no guide covers, work out the decisions
the same way: what is expensive to undo, and what other choices depend on.

## 3. Ask what's missing

One message, only what you couldn't read, three questions at most:

- For a new app: what it does, who uses it and where. If its stack isn't chosen yet, the first decisions are the
  stack's layers that this app needs, such as screens, server, data, sign-in, payments and hosting.
- The scale target, unless a record holds it, as one question: how many users, how much data, reads against writes,
  where the users are, the busiest moment, how many screens and features, and how many people build it, over what
  time. If they don't know, ask for their best guess and say the record can change.

When they answer, read any stack guide the answer settles.

## 4. Sort them

Give each decision one status:

- **Recorded:** a record settles it. Give its number.
- **In the code:** the app has made it, but no record says so. Name the files that show it.
- **Recommended:** a rule from a guide that the app doesn't record yet.
- **Open:** nothing settles it, and this app needs it now, because it would cost a rewrite once the app reaches its
  target.
- **Later:** nothing settles it, and it can wait until its signal shows. It is still recorded now: what the app does
  today, and the signal that reopens it.

Use the target to sort Open from Later. Leave out what doesn't apply to this app, and small choices that are easy to
change later. Make those yourself and say so in a line.

## 5. Show the map

The target first, then one list in two parts: decide now, and later on a signal. Within each, the order the decisions
depend on each other, each with its status and a few words, and for Later its signal. Mark the one the work in hand
needs first. Ask which to take on, and write nothing until they answer. Then:

- The target: `craft:recording` writes it as its own record, first.
- Open: `craft:choosing`, one at a time.
- In the code, Recommended and Later: `craft:recording`, for the ones they confirm.
