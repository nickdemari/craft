---
name: smart-commit
description: Commit the current staged and unstaged changes as small, meaningful, atomic commits.
disable-model-invocation: true
---

Commit the current staged and unstaged changes as small, meaningful, atomic commits.

## 0. Branch protection check

1. Get the current branch: `git branch --show-current`
2. Check protection: `gh api repos/{owner}/{repo}/branches/{branch}/protection --jq '.required_pull_request_reviews' 2>/dev/null`
3. **If protected** (returns data, not 404):
   - Name a branch from the changes: `{type}/{short-kebab-description}` (e.g. `feat/history-persistence`, `fix/dashboard-poll-interval`). If changes span many types, use `chore/`.
   - `git checkout -b {branch-name}`
   - Say: "Main is protected — committing to `{branch-name}` instead."
   - After the commits, ask whether to push and open a PR.
4. **If not protected** (404 or error): proceed on the current branch.

## 1. Understand the changes

Run `git status` and `git diff`.

## 2. Group

Each commit is ONE coherent idea a future reader understands at a glance:
- a bug fix (model change + the service fix that goes with it)
- a feature (endpoint + service + schema for it)
- tests for one area
- docs
- scripts

## 3. Order

Earlier commits must not depend on later ones (models before the services that use them).

## 4. Messages

- First line: `type: short imperative summary` (~50–70 chars). Type is `feat:`, `fix:`, or `chore:` (tests, docs, refactors, scripts, config, deps).
- Blank line.
- Body: 1–3 bullets on what changed and WHY, written as notes to a future maintainer. Name files. No fluff.

## 5. Stage explicitly

Stage files by name. Never `git add -A` or `git add .`. Never stage files that look like secrets (`.env`, credentials, local settings); warn instead.

## 6. Show the result

Run `git log --oneline -10`.

## 7. No-op

If there is nothing to commit, say so and stop.
