---
name: mapping-decisions
description: List the architecture decisions an app needs to scale with its traffic and grow to many screens and features, and which are recorded, made but not recorded, guide rules not yet recorded, open now, or waiting for a signal. Use when a new app's intent is accepted and its stack and structure are next, when asked what stack a project should use or what an app should decide, when an app has to scale, handle much more traffic, or grow to many screens and features, or when asked to write ADRs or document an existing app's architecture.
---

Find the decisions this app needs as it grows, and show where each one stands. Don't write any of the app.

## 1. Read what's there

For an existing app: the dependency and lock files, config and infrastructure files (hosting, CI, database, auth),
`CLAUDE.md`, `AGENTS.md`, the README, and the records the session note lists (`docs/decisions/`, `docs/adr/` or
`doc/adr/`).

Then its size:

- For a new app, the screens and features it starts with and those planned after, and the teams that will build it,
  that its intent (in `docs/intent/`) or the user lists.
- For an existing app, count them from the code: its routes or screens, and its feature folders or modules. Read
  who builds it from `CODEOWNERS` and the folders different teams own, where the repository shows it.

## 2. Read the guides

Before asking anything, read both guides, for every app: `${CLAUDE_SKILL_DIR}/scale.md`, what every app needs to
scale with its traffic and what can wait for a signal, and `${CLAUDE_SKILL_DIR}/app-size.md`, what an app needs as it
grows in screens, features and people.

The guides pick no language, framework or product. They name one only as an example, or as the fact that sends a
decision elsewhere, as Swift's modules do; a pick may be an open standard, such as UUIDv7 or OpenTelemetry. Work out
the rest yourself, from what is expensive to undo and what other choices depend on: the choices on the
never-easy-to-change list in `craft:using-craft` that this app needs, and any its stack makes hard to undo. If the
stack isn't chosen yet, the first of these are the layers the app needs, such as screens, server, data, sign-in,
payments and hosting.

## 3. Ask what's missing

Ask first only when no intent, code or message of the user's shows what the app does and the screens and features
it starts with. Then send one message, three questions at most: what it does, who uses it, and the screens and
features it starts with. Never ask how much traffic, how many users or what load it gets: every app gets the scale
decisions. Never state a load figure the user didn't give.

Anything else a pick turns on, such as what the team already runs in production, doesn't hold up the map: give each
pick from what you know, and ask after the map, saying which pick each answer would change.

## 4. Sort them

Give each decision one status:

- **Recorded:** a record settles it. Give its number. A guide decision it settles only in part is a separate item;
  never name what the record chose as your pick.
- **In the code:** the app has made it, but no record says so. Name the files that show it.
- **Rule:** a rule worth recording from a guide that the app doesn't record yet.
- **Open:** nothing settles it, and the app needs it now: a guide's Choice that applies, or a choice on the
  never-easy-to-change list that the app or the work in hand needs.
- **Later:** nothing settles it, and it can wait until its signal shows: a guide's Later decision that applies. It is
  still recorded now: what the app does today, and the signal that reopens it. Once its signal has shown, it is
  Open.

A guide's decision applies when its When it matters holds for this app. Leave out what doesn't apply, and small
choices that are easy to change later, which a guide's Choice never is. Make those yourself and say so in a line.

For each Open and Later decision, give one pick, never "if this, A; otherwise B", and name the main other options in a
few words. Where a guide covers the decision, start from its pick and check its "Leave it when" against this app's
code and what the team already runs. Otherwise pick the option that serves this app best as it grows. Check each Open
pick against current docs, for the versions the app pins if it pins any; if you can't reach them, say the pick is
unchecked. When an answer you don't have would flip a pick, give the pick and name that answer. If a check fails, pick
again and say why in a line. A pick is your recommendation, not a decision: only a record decides.

## 5. Show the map

The app's size first, in a line: its screens and features, now and planned, and its teams, and where you read them.
Then one list in two parts: decide now, and later on a signal. Within each, the order the decisions depend on each
other, one decision per item, each with its status and a few words: for Open its pick and why, and for Later its
signal and its pick. Mark the one the work in hand needs first. Ask which to take on, and write nothing until they
answer. Then:

- Open: `craft:choosing`, one at a time. One they accept as the map shows it goes to `craft:recording`, with the
  options the map named.
- A go-ahead on the whole map accepts every pick as the map shows it: each In the code, Open, Rule and Later item.
- Before recording an Open pick that isn't a guide's, give it to the `craft:reviewer` agent, with the repository's
  path and the versions the app pins, if any; one it rejects goes through `craft:choosing` instead.
- In the code, Rule and Later: `craft:recording`, for the ones they confirm.
