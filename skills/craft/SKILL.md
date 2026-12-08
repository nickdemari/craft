---
name: craft
description: Working discipline for changing code, config or infrastructure. Use before editing files, before any server-side or data change (database rules, functions, webhooks, migrations, deploys), when fixing a bug, and before saying a task is done.
---

# Craft

Get it right once rather than iterate through mistakes. Speed comes from not redoing work.

## Before you change anything

- **Read before you edit.** Never change code you have not read: the function, its callers, and what it calls.
- **Use the project's own index first.** If the session has a code-intelligence tool (an LSP server, a code-graph MCP
  server), ask it before searching; search before reading whole files.
- **Delegate wide searches.** For "where is X / what calls Y" across many files, use the `craft:scout` agent and keep
  its summary rather than the file dumps. It locates code; read the code yourself before changing it.

## Server-side and data changes

Before deploying or editing anything server-side, trace every path:

1. The values actually stored today, not what the schema says they should be.
2. What the client actually sends, after serialization.
3. What the server returns, on success and on every error branch.

A rule that matches the docs but not the data fails in production.

## Fixing bugs

- **Fix the class, not the instance.** When one call site is wrong, search the codebase for the same pattern and fix
  every instance in the same change.
- **Look for the second copy.** A bug that comes back often lives in a duplicated, drifted copy of the same logic.
  Consolidate it to one place.
- **If the symptom persists, the fix was wrong.** Investigate further; do not re-explain the previous fix.

## Work that can't be recovered

- Uncommitted edits, untracked files and stash entries exist nowhere else. Before any command that would discard them
  (`git reset --hard`, `git checkout`/`git restore` of paths, `git clean -f`, `git switch --discard-changes`,
  `git stash drop`), commit or `git stash push -u` first, or ask. The plugin's guard blocks one of these when it
  would lose something; tell the user what is at stake and do not try to route around it. The guard can't see into scripts or aliases, so committing or
  stashing first is the real protection.
- Look at the target before deleting or overwriting it.

## Verifying

- Check the change where its audience sees it: a UI change in a real browser, a crawler's view with an HTTP client,
  an API change against the running service.
- Run the tests and the analyzers that cover what changed. Report failures with their output.
- Before saying a task is done, or before committing a change across several files, have the `craft:auditor` agent
  check the diff against the task as the user stated it.

## Reporting

- Lead with the outcome: what changed, what is next, and anything that needs the user's decision.
- Say plainly what was skipped or could not be verified. Never round a partial result up to done.
