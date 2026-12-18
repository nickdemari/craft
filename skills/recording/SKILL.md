---
name: recording
description: Write a decision record (ADR) in the app's own format, for a choice the user just made or one the app has already made. Use when the user picks an option from craft:choosing, confirms decisions from craft:mapping-decisions, or reopens a recorded decision.
---

Write a choice down so later work can see it and keep to it. Don't change any code.

Write only what the user chose or confirmed. For choices the app has already made, if you weren't given a list the
user confirmed, use `craft:mapping-decisions` first.

## Where

The app's records folder: `docs/decisions/` unless it already uses `docs/adr/` or `doc/adr/`. For a new app, create
`docs/decisions/` in its folder. Take the next number.

## The format

Copy the header shape of the newest record in the folder (title line, status and date lines). If there are none, use
this, named like `docs/decisions/0003-data-in-postgres.md`:

```markdown
# 0003. Data lives in Postgres

- Status: Accepted
- Date: 2026-01-31

## Context

The problem this settles, and what has to be true. Written so it makes sense without knowing the app.

## Decision

What was chosen, in a sentence or two, and why.

## Options considered

- **Postgres (chosen).** How it handles the problem.
- **Firestore.** How it handles the problem, at its best.

## Consequences

What this makes easy, and what we give up.

## What would change this

## Sources

- [Page title](https://…), checked 2026-01-31
```

## What goes in it

- **A choice the user just made:** the options as the lesson page showed them. Write a reason only if they gave one, or
  it is on the page they answered. If their reason contradicts a guide's rule for this choice, say so in one line, with
  the guide's link, then write what they chose.
- **A pick accepted from the map:** the options are the guide's Pick and Others, and the reason is the map's line for
  it: the guide's Pick line with its link when the map kept the guide's pick, otherwise the reason the map gave. Sources
  list only pages opened in this session.
- **A choice the app already made:** Context and Decision say only what the code and notes show, with file paths. If
  the commit that introduced it shows when, say so. A reason only if a note, a commit message or the user gives one;
  otherwise "Not recorded." Leave out options nobody wrote down.
- **A rule from a guide:** only after the user confirms it. The reason is the guide's, with its link.
- **The scale target:** its own record, with the user's figures as they gave them: users, data, reads against writes,
  where the users are, the busiest moment, screens and features, people building it, and over what time. "What would
  change this" is the target being revised.
- **Delivery targets and risk tiers,** from `craft:setting-targets`: one record each. The baseline numbers are the
  measuring script's, with its date and definitions; the targets are the user's.
- **A decision that waits for a signal:** record what the app does now. "What would change this" names the signal,
  worded as the guide words it or against the target, and the decision it reopens.
- `Accepted` only when the user chose or confirmed it. A small choice you made for them isn't a record.
- No client names, people, prices of theirs, addresses or keys.

## Changing a decision

Never rewrite a record. A changed mind gets a new record that says which one it replaces, and the old record's status
becomes `Superseded by NNNN`. That status line is the only edit to the old record.

## After

Tell the user the files you wrote. Leave committing to them. If the choice was holding up work the user asked for, go
back to that work now.

If it wasn't, and the record settled an open decision in a spec, go back to `craft:writing-specs`. Otherwise, if the map still has
open decisions, take the next one with `craft:choosing`.
