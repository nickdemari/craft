---
name: adopt
description: Write decision records for the choices an existing app has already made, such as its framework, database, hosting, sign-in and payments, from what its code, config and notes show. Use when the user asks to document an app's architecture decisions, write ADRs for an existing project, or record its stack.
---

Write down the big choices an app has already made, so later work can see them and keep to them. Record only what
the project shows. Don't change any code.

## 1. Find the choices

Read the evidence: dependency and lock files, config and infrastructure files (hosting, CI, database, auth),
`CLAUDE.md`, `AGENTS.md` and the README, and `git log` for the commits that introduced each piece.

Keep only the big choices: expensive to undo, or other choices depend on them. Usually five to ten. Skip small ones
(a formatter, a test runner) unless the user asks.

## 2. Confirm the list

Show the list, one line each: the choice, and the files that show it. Ask which to record and whether anything is
wrong or missing. Write nothing until they answer.

## 3. Write the records

In the app's records folder (`docs/decisions/` unless it already uses `docs/adr/` or `doc/adr/`), one file per confirmed
choice, numbered after any records already there.

- Copy the header shape of the newest record in the folder. If there are none, load `craft:stack` with the Skill
  tool and use only its record format; the reason, or "Not recorded", goes in Decision.
- Status: Accepted. Date: today. If the commit that introduced it shows when it was chosen, say so in Context.
- Context and Decision: only what the evidence shows, with file paths.
- Why: only what a note, commit message or the user states. Otherwise write "Not recorded."
- Leave out options that were never written down. Don't invent the alternatives that were considered.

Tell the user the files you wrote. Leave committing to them, or to `/craft:smart-commit`.
