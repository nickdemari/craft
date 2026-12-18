---
name: mapping-decisions
description: List the architecture decisions an app needs to grow to its scale target, and which are recorded, made but not recorded, guide rules not yet recorded, open now, or waiting for a signal. Use when a new app's intent is accepted and its stack and structure are next, when asked what stack a project should use or what an app should decide, when an app has to scale, handle much more traffic, or grow to many screens and features, or when asked to write ADRs or document an existing app's architecture.
---

Find the decisions this app needs to reach its scale target, and show where each one stands. Don't write any of the app.

## 1. Read what's there

For an existing app: the dependency and lock files, config and infrastructure files (hosting, CI, database, auth),
`CLAUDE.md`, `AGENTS.md`, the README, and the records the session note lists (`docs/decisions/`, `docs/adr/` or
`doc/adr/`).

## 2. Read the guides

Before asking anything, read two guides, for every app: `${CLAUDE_SKILL_DIR}/scale.md` for load and data, and
`${CLAUDE_SKILL_DIR}/app-size.md` for many screens, features and people. Each stack guide covers one layer, the
client or the backend, with a pick for each decision and when to leave it:

| Guide | Layer | Use when |
|---|---|---|
| `${CLAUDE_SKILL_DIR}/stacks/flutter.md` | Client | `pubspec.yaml` depends on `flutter` |
| `${CLAUDE_SKILL_DIR}/stacks/react.md` | Client | `package.json` lists `react-dom` and not `react-native` or `next` |
| `${CLAUDE_SKILL_DIR}/stacks/firebase.md` | Backend | The app uses Firestore or Firebase Auth: it depends on `cloud_firestore` or `firebase_auth`, imports `firebase/firestore` or `firebase/auth` or their `firebase/compat/` forms, or `firebase.json` has a `firestore`, `database` or `functions` entry |
| `${CLAUDE_SKILL_DIR}/stacks/supabase.md` | Backend | `supabase/config.toml` exists, or the app depends on `supabase_flutter` or `@supabase/supabase-js` |
| `${CLAUDE_SKILL_DIR}/stacks/rails.md` | Backend, and the client when Rails renders the pages | `Gemfile` lists `rails` |

Read the guide for each layer the project's files show, the user names, or a recorded choice settles: at most one
client guide and one backend guide. The backend is where the app's data and sign-in live. Firebase used only for
Cloud Messaging, Analytics, Crashlytics or Remote Config is not the backend, so don't open `firebase.md` for it;
`flutter.md` covers push. If two backend rows match, the one that holds the app's data wins: name the other in a
line. When a choice settles a layer later, read that guide and add its decisions to the map.
When a shared guide and a stack guide cover the same decision, list it once, in the stack guide's words. When two
stack guides cover the same decision, list it once, in the words of the guide whose layer owns it: data, sign-in,
server code, files and offline sync belong to the backend; screens, state, routing, builds and packages to the
client. When no guide covers a layer, such as Vue, Next.js, Django or a native app, say so, and give each
of that layer's decisions your own pick, checked against current docs and marked "no guide": work the decisions out
the same way, from what is expensive to undo and what other choices depend on.

## 3. Ask what's missing

Ask first only when you don't know what the app does or its scale target. Then send one message, only what you
couldn't read, three questions at most:

- For a new app: what it does, who uses it and where. If its stack isn't chosen yet, the first decisions are the
  stack's layers that this app needs, such as screens, server, data, sign-in, payments and hosting.
- The scale target, unless a record holds it, as one question: how many users, how much data, reads against writes,
  where the users are, the busiest moment, how many screens and features, and how many people build it, over what
  time. If they don't know, ask for their best guess and say the record can change.

When they answer, read any stack guide the answer settles. If they give no figures, map against what the app does
today: write no target record, keep the guides' Later items Later, and say which picks a target would change. Anything else a pick turns on, such as what the team already
runs in production, doesn't hold up the map: give each pick from what you know, and ask after the map, saying which
pick each answer would change.

## 4. Sort them

Give each decision one status:

- **Recorded:** a record settles it. Give its number.
- **In the code:** the app has made it, but no record says so. Name the files that show it.
- **Rule:** a rule worth recording from a guide that the app doesn't record yet.
- **Open:** nothing settles it, and this app needs it now, because it would cost a rewrite once the app reaches its
  target.
- **Later:** nothing settles it, and it can wait until its signal shows. It is still recorded now: what the app does
  today, and the signal that reopens it.

Use the target to sort Open from Later. Leave out what doesn't apply to this app, and small choices that are easy to
change later. Make those yourself and say so in a line. Nothing a guide lists under Choices is easy to change.

For each Open and Later decision, give one pick, never "if this, A; otherwise B". When an answer you don't have would
flip it, give the guide's pick and name that answer. Start from the guide's. Check an Open pick's "Leave it when"
against this app's code, its target and what the team already runs, and the pick against current docs for the versions
the app pins. If either fails, pick again and say why in a line. A pick is your recommendation, not a decision: only a
record decides.

## 5. Show the map

The target first, then one list in two parts: decide now, and later on a signal. Within each, the order the decisions
depend on each other, each with its status and a few words: for Open its pick, and for Later its signal and its
pick. Mark the one the work in hand needs first. Ask which to take on, and write nothing until they answer. Then:

- The target: `craft:recording` writes it as its own record, first.
- Open: `craft:choosing`, one at a time. One they accept as the map shows it goes to `craft:recording`, with the
  guide's Others as its options.
- A go-ahead on the whole map accepts every pick as the map shows it: the target first when the user gave figures, then
  each In the code, Open, Rule and Later item. The target record holds only the user's figures; any load you worked out from them stays out of it.
- In the code, Rule and Later: `craft:recording`, for the ones they confirm.
