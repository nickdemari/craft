---
name: writing-specs
description: Write the spec for an accepted intent - requirements, acceptance cases, the design, the decisions it depends on and the concerns to flag - for the user to accept before building. Use when an intent file is accepted, or when the user asks for a spec or design for a feature whose intent is agreed.
---

Turn an accepted intent into what to build and how to check it. Don't build it.

## Before you start

- The intent must say `Status: Accepted`, with `Accepted by` filled in. If it doesn't, ask the user to accept it
  first, or use `craft:writing-intent`.
- Read the intent, the records its constraints link, the guides' entries for what it touches, and the code it changes.
  For a new app with no decision records yet, map its decisions first with `craft:mapping-decisions`.

## Where

`docs/intent/<short-name>/spec.md`, beside the intent.

## The file

```markdown
# <Same title as the intent>

- Intent: [intent.md](intent.md)
- Status: Draft
- Accepted by:

## Requirements

Numbered, each one something a test or a person can check.

## Acceptance cases

Each a real input and the expected result. Cover the edges the requirements name.

## Design

What changes and how it works: data, screens and services. The order of work belongs to the plan.

## Decisions

Links to the records this design depends on. A hard-to-undo choice no record settles goes through `craft:choosing`
and `craft:recording` before this spec is accepted; list it here as open until then.

## Concerns

Anything security, privacy, data, cost, accessibility or the scale target asks a person to look at, and the risk tier
the change falls in if a tier record exists.

## Out of scope

What this doesn't do, so nobody builds it by accident.
```

## How

1. Draft it. Make no choice that's expensive to undo inside the design: send it to `craft:choosing`.
2. Show it, with the open decisions and concerns first. Ask the user to accept it or change it.
3. Set `Status: Accepted` only when they say so, and fill in `Accepted by` the same way as the intent. A
   critical-tier change needs every concern answered first.

A change across repositories gets one spec that owns it, and a short spec in each repository that links to it.

When it's accepted, building starts with a plan made from the spec, in plan mode: the files that change, the order of
work, the risks, and how each requirement will be proven. Craft doesn't build.
