---
name: writing-intent
description: Turn a request for what a new app should do, or a feature or change bigger than one pull request, into an intent file - the problem, the outcome wanted, who it affects, its constraints and open questions - for the user to accept before any spec or code. Use for what a new app should do, or a feature, change or redesign that will take more than one pull request or touches the critical risk tier. Not for how to build an app: its stack, structure or scale (craft:mapping-decisions). Not for bug fixes, small edits, or questions.
---

Write down what is wanted and why, so the spec and the code start from something the user agreed to. Don't design or
build anything yet.

## Where

`docs/intent/<short-name>/intent.md` in the app's repository, or in the package the change belongs to in a monorepo.
A change across packages goes at the repository root. The spec will sit beside it.

## The file

```markdown
# <What the user wants, in a few words>

- Author: <who asked>
- Status: Draft
- Accepted by:

## Problem

What isn't working, for whom, and how they get by today.

## Proposed outcome

What is true when this is done, as the user would check it.

## Affected users and systems

Who sees a change, and which parts of the app change. For a new app, the screens and features it starts with, those
planned after, and the teams that will build it.

## Constraints

What must stay true: deadlines, budgets, decisions already recorded, rules from the risk tiers.

## Open questions

What isn't known yet, and who can answer it.
```

The section names come from Anthropic's [AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook).

## How

1. Read the request, the decision records the session note lists, and the code it touches.
2. Ask only what you can't find, in one message, three questions at most.
3. Write the file with `Status: Draft`. Under Constraints, link the decision records that apply, and the risk tier if
   a tier record exists.
4. Show it and ask the user to accept it, change it, or close it. Change the status only to what they say: `Accepted`
   or `Closed`. Fill in `Accepted by` with who accepted it, the date, and how: `in chat`, or the pull request that
   merged it. Write `self-accepted` when the person accepting is the author.

When it's accepted, use `craft:writing-specs`. For a new app, use `craft:mapping-decisions` first, for how it's built.
