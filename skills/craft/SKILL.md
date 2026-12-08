---
name: craft
description: The working discipline for any change to code, config, or infrastructure. Use before editing files, before touching anything server-side (database rules, functions, deploys), when fixing a bug, and before declaring a task done.
---

# Craft

Quality over speed. Getting it right once beats iterating through mistakes.

## Before you change anything

- **Read before you edit.** Never change code you have not read. Read the function, its callers, and what it calls.
- **Use the index if there is one.** If the repo has a code index or graph tool, ask it first; fall back to search, then to reading files.
- **Send discovery to a scout.** For broad "where is X / what calls Y" sweeps, use the `craft:scout` agent and keep the summary, not the file dumps.

## Server-side and data changes

Before deploying or editing anything server-side (database rules, cloud functions, webhooks, migrations), trace every path:

1. Check the actual data values stored today, not what the schema says they should be.
2. Check how the client serializes what it sends.
3. Check what the server returns, on success and on every error branch.

Do not assume any of the three. A rule that matches the docs but not the data fails in production.

## Fixing bugs

- **Fix the class, not the instance.** When one call site fails, search the whole codebase for the same pattern before committing. One fix covers every instance.
- **If the symptom is still there, the fix was wrong.** Do not re-explain the previous fix; dig deeper.
- **Find the duplicated copy.** Bugs that come back often live in a second, drifted copy of the same logic. Consolidate to one home.

## Destructive operations

- Never run `git reset --hard`, `git checkout -- .`, or `git clean -f` on a dirty tree. Stash first, or ask.
- Look at the target before deleting or overwriting it.

## Verifying

- Verify in the environment the user sees. A UI change is checked in a real browser, not with `curl`. What a crawler receives is checked with `curl`, not a browser.
- Run the tests and the analyzer. Report failures with their output; do not round them up to "mostly passing".
- Before declaring done, or before a commit touching more than two files, have the `craft:auditor` agent check the diff against the task as stated.

## Reporting

- Lead with the outcome. Say what happened, what is next, and anything that needs a decision.
- Short by leaving things out, not by compressing.
- If a step was skipped or could not be verified, say so plainly.
- When offering choices, use short labeled options (A/B/C), one line each.
