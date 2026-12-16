---
name: writing-stack-guides
description: Add or correct one of Craft's stack guides, the list of decisions worth making on one stack and what separates the options. Use in the Craft plugin's repository when asked to add a guide for a stack, or to fix or extend one.
---

A guide lists the decisions worth making on one stack. It holds the questions and what separates the options, never
the answers: Claude looks those up in current docs each time it uses the guide.

Guides live in `skills/mapping-decisions/stacks/`, one file per stack, named after it in lowercase (`rails.md`,
`react-supabase.md`). Add each new guide to the table in `skills/mapping-decisions/SKILL.md`, with the files that show
a project uses it.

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

## Rules worth recording

### Admin access fails closed

- When it matters: the app has an admin area or roles.
- Why: a missing check should refuse, not allow. A new admin page that forgets its check is then locked, not open.
- Check: [Securing Rails applications](https://guides.rubyonrails.org/security.html)
```

## Rules

- **Choices:** 8 to 12, each expensive to undo or with other choices depending on it, in the order they depend on each
  other. Options are named, never ranked.
- **Rules worth recording:** 4 to 8, each right for nearly every app on the stack, with why in a line or two.
- No version numbers, prices, limits or other numbers, and nothing that goes stale. A fact that separates the options
  is checked in current docs first and worded so it stays true.
- Every Check link is an official docs page you opened in this session and that covers the point.
- Start from real decision records where you have them. Keep only the general lesson: no app, client, vendor or people
  names.
- Plain words, short lines, only what changes the decision.

Before saving, give the guide to the `craft:reviewer` agent and fix what it finds.
