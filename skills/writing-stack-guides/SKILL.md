---
name: writing-stack-guides
description: Add or correct one of Craft's guides, the decisions worth making on one stack, or on any app that has to grow, with one pick for each and when to leave it. Use in the Craft plugin's repository when asked to add a guide for a stack, or to fix or extend a guide.
---

A guide lists the decisions worth making on one stack, or, for the scale guide, on any app that has to grow. Each
decision to make now names one pick, why, and the fact that makes it the wrong pick; each later one names its signal
and what to move to then. A pick is Craft's recommendation, not a
decision: Claude checks it against current docs and the app before showing it, and the user decides.

Stack guides live in `skills/mapping-decisions/stacks/`, one file per client framework or backend, named after it in
lowercase (`flutter.md`, `supabase.md`). A client guide's picks hold whatever backend the app uses, and a backend
guide's whatever client. A decision goes in the guide of the layer that decides its pick; when the other layer can
flip it, its Leave it when names that as a fact Claude can check. Add each new guide to the table in
`skills/mapping-decisions/SKILL.md`, with its layer and the files that show a project uses it. Two shared guides are read for every app: `skills/mapping-decisions/scale.md` for load and data, and
`skills/mapping-decisions/app-size.md` for many screens, features and people.

## The shape

```markdown
# Rails

Use when: `Gemfile` lists `rails`.

## Choices

### Where do background jobs run?

- When it matters: the app sends email, calls slow services, or does work a request shouldn't wait for.
- What separates the options: whether jobs wait in a database or in a second kind of store; how a failed job is
  retried and seen; how workers claim a job.
- Pick: Solid Queue. Jobs wait in tables in a database of their own, which workers claim with `FOR UPDATE SKIP LOCKED`
  on PostgreSQL, so there is no second kind of store to run.
- Leave it when: the team already runs Sidekiq with Redis in production. Then Sidekiq.
- Others: Sidekiq, GoodJob. Look for newer ones.
- Check: [Active Job basics](https://guides.rubyonrails.org/active_job_basics.html),
  [Solid Queue](https://github.com/rails/solid_queue)

## Later, on a signal

### When do reads move to read copies of the database?

- When it matters: most traffic reads, and the target is more than one database can serve.
- Signal: reads at the busiest hour push write times past the target.
- What separates the options: how the app picks a copy for each query; how stale a copy's data can be, and which
  screens can show it.
- Pick: choosing the role in code. A read moves to a copy only once its screen is known to tolerate older data, so a
  screen that must be fresh never reads a copy.
- Others: the primary for everything, Rails' automatic role switching. Look for newer ones.
- Check: [Multiple databases with Active Record](https://guides.rubyonrails.org/active_record_multiple_databases.html)

## Rules worth recording

### Admin access fails closed

- When it matters: the app has an admin area or roles.
- Why: a missing check should refuse, not allow. A new admin page that forgets its check is then locked, not open.
- Check: [Securing Rails applications](https://guides.rubyonrails.org/security.html)
```

## Rules

- **Choices:** up to 14 decisions to make now, each expensive to undo or with other choices depending on it, in the
  order they depend on each other. Each has, in this order: When it matters, What separates the options, one Pick,
  one Leave it when, Others, Check.
- **Later, on a signal:** up to 8 decisions that can wait until the app grows. Each has When it matters, one Signal,
  What separates the options, one Pick (what to move to when the signal shows), Others, Check. Each Signal is a
  symptom someone can measure, or is worded against the user's target. Never a number.
- **Pick:** one option, then why in a line. The why says what the option does, not a version or a default ("ships
  with", "the default since"), so it holds on any version an app pins. Caveats go in What separates the options.
  Check links the official docs, opened in this session, for the pick and for the option Leave it when names.
- **Leave it when:** a fact someone can check against the app, its target or what the team already runs in
  production, and the option to take then. Never a
  number, and never "it depends". If no single fact flips the pick, the decision has no pick yet: say so to the user
  instead of writing a hedge.
- **Others:** the other options worth knowing, named, not ranked. Where they are products or tools, end with "Look for
  newer ones."
- **The guides agree.** Where a stack guide and a shared guide, or a client guide and a backend guide, cover the
  same decision, the picks match, or the stack guide says why its stack differs.
- **Rules worth recording:** up to 12, each right for nearly every app it covers, with why in a line or two.
- No version numbers, prices, limits or other numbers, and nothing that goes stale. A fact that separates the options
  is checked in current docs first and worded so it stays true.
- A stack guide covers what its stack does differently, at any size. It repeats a shared guide's decision only where
  its stack changes the pick or how it's done, and says which.
- Every Check link is an official docs page you opened in this session and that covers the point. For the shared
  guides: cloud providers' architecture frameworks and pattern catalogs, platform owners' architecture docs, database
  vendors' docs, DORA's capability pages and standards, plus a tool's own docs only for what that tool does. No
  blogs.
- Start from real decision records where you have them. Keep only the general lesson: no app, client, vendor or people
  names.
- Plain words, short lines, only what changes the decision.

Add each new guide to the table in `skills/mapping-decisions/SKILL.md`, the README's guide table, the description in
`.claude-plugin/plugin.json`, and a routing eval that reads it and not its neighbours.

Before saving, give the guide to the `craft:reviewer` agent and fix what it finds. Then run `sh tests/guides_test.sh`,
which checks the shape but not whether a pick names one option: that stays with the reviewer.
