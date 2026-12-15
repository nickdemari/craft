---
name: decide
description: Make one hard-to-undo choice in an app that already exists, such as its database, sign-in, payments, hosting, a job queue or a major library, with one lesson page, and save it as a decision record in the app. Use when an existing app needs a choice like that, when the user asks how to add one, or when a change would go against a recorded decision and the user wants to reopen it. Not for new apps (craft:stack) or small choices.
---

Help the user make one choice that is expensive to undo, in an app that already runs, and record it. Don't build it.

## 1. Look first

- Read the app's decision records (the session note lists them, from `docs/decisions/`, `docs/adr/` or `doc/adr/`) and
  the "Stack" section of its `CLAUDE.md` or `AGENTS.md`, if there is one.
- Read the code the choice touches, and the versions the app pins.
- If a record already settles the choice, say which one and stop, unless the user wants to reopen it.
- If it's easy to change later, it isn't a decision: make the call, say why in a line, and carry on.

## 2. Teach it

Load `craft:stack` with the Skill tool and use only its lesson page, the one at its end, not its steps. Make one page
exactly like it: same layout and style sheet, every word replaced. The map shows this app's layers as they are, with
this choice in yellow. The rules for being right are the same: check each claim that decides it against the current
docs for the versions this app uses, link them, and never invent a number. If you couldn't reach the docs, say so on
the page. Where artifacts aren't available, write the page as a local HTML file outside the repository.

Send the link, the question, and how to answer. Stop there.

## 3. Save it

When they choose, write the record in the app's records folder (`docs/decisions/` unless it already uses `docs/adr/` or
`doc/adr/`):

- Take the next number.
- Copy the header shape of the newest record in that folder (title line, status and date lines). If the folder is
  empty or missing, use the record format in `craft:stack`.
- Write down a reason only if the user gave one, or it is on the lesson page they answered.
- If it replaces an earlier choice, write a new record and mark the old one `Superseded by NNNN`. Never rewrite the
  old record's content.

Tell the user the file you wrote. Leave committing to them, or to `/craft:smart-commit`.
