---
name: writing-stack-guides
description: Add or correct one of Craft's guides, the decisions worth making on one stack, or on any app that has to grow, and what separates the options. Use in the Craft plugin's repository when asked to add a guide for a stack, or to fix or extend a guide.
---

A guide lists the decisions worth making on one stack, or, for the scale guide, on any app that has to grow. It holds
the questions and what separates the options, never the answers: Claude looks those up in current docs each time it
uses the guide.

Stack guides live in `skills/mapping-decisions/stacks/`, one file per stack, named after it in lowercase (`rails.md`,
`react-supabase.md`). Add each new one to the table in `skills/mapping-decisions/SKILL.md`, with the files that show a
project uses it. Two shared guides are read for every app: `skills/mapping-decisions/scale.md` for load and data, and
`skills/mapping-decisions/app-size.md` for many screens, features and people.

## The shape

```markdown
# Rails

Use when: `Gemfile` lists `rails`.

## Choices

### Where do background jobs run?

- When it matters: the app sends email, calls slow services, or does work a request shouldn't wait for.
- What separates the options: whether jobs wait in the database the app already runs or in a second store; how a
  failed job is retried and seen.
- Options to compare: Solid Queue, Sidekiq, GoodJob. Look for newer ones.
- Check: [Active Job basics](https://guides.rubyonrails.org/active_job_basics.html)

## Later, on a signal

### When do reads move to read copies of the database?

- When it matters: most traffic reads, and the target is more than one database can serve.
- Signal: reads at the busiest hour push write times past the target.
- What separates the options: how the app picks a copy for each query; how stale a copy's data can be, and which
  screens can show it.
- Options to compare: the primary for everything, Rails' automatic role switching, choosing the role in code. Look for
  newer ones.
- Check: [Multiple databases with Active Record](https://guides.rubyonrails.org/active_record_multiple_databases.html)

## Rules worth recording

### Admin access fails closed

- When it matters: the app has an admin area or roles.
- Why: a missing check should refuse, not allow. A new admin page that forgets its check is then locked, not open.
- Check: [Securing Rails applications](https://guides.rubyonrails.org/security.html)
```

## Rules

- **Choices:** 8 to 14 decisions to make now, each expensive to undo or with other choices depending on it, in the
  order they depend on each other. Options are named, never ranked.
- **Later, on a signal:** up to 8 decisions that can wait until the app grows. Each Signal is a symptom someone can
  measure, or is worded against the user's target. Never a number.
- **Rules worth recording:** 4 to 10, each right for nearly every app it covers, with why in a line or two.
- No version numbers, prices, limits or other numbers, and nothing that goes stale. A fact that separates the options
  is checked in current docs first and worded so it stays true.
- A stack guide covers what its stack does differently, at any size. It doesn't repeat the shared guides.
- Every Check link is an official docs page you opened in this session and that covers the point. For the shared
  guides: cloud providers' architecture frameworks and pattern catalogs, platform owners' architecture docs, database
  vendors' docs, DORA's capability pages and standards, plus a tool's own docs only for what that tool does. No
  blogs.
- Start from real decision records where you have them. Keep only the general lesson: no app, client, vendor or people
  names.
- Plain words, short lines, only what changes the decision.

Before saving, give the guide to the `craft:reviewer` agent and fix what it finds.
