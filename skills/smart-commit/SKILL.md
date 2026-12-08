---
name: smart-commit
description: Commit the current changes as small, atomic commits, one idea each, in an order that builds.
disable-model-invocation: true
---

Commit the current staged and unstaged changes as small, meaningful, atomic commits.

## 1. Don't commit to a protected branch

1. `git branch --show-current`. If it prints nothing (detached HEAD), stop and ask which branch to use.
2. If no remote points at GitHub (`git remote -v`), skip this check. If one does but `gh` isn't installed or isn't
   signed in, say you couldn't check protection and ask before committing to the current branch. Otherwise check
   with both calls below. Neither needs admin
   rights. Judge each by its exit code and output, not by whether something printed:
   - `gh api "repos/{owner}/{repo}/branches/$(git branch --show-current)" --jq .protected` covers classic branch
     protection: `true` means protected.
   - `gh api "repos/{owner}/{repo}/rules/branches/$(git branch --show-current)" --jq length` counts the ruleset rules
     that apply to the branch: any number above 0 means protected.
   - The branch is protected if either says so. A call that fails because the branch isn't on GitHub yet means
     unprotected. If a call fails for any other reason, say you couldn't check protection and ask before committing
     to the current branch.
3. If the branch is protected, create a branch named from the changes, `{type}/{short-kebab-description}`, switch to it
   with `git switch -c`, and say: "`{branch}` is protected, so I'm committing to `{new-branch}`."

## 2. Read the changes

`git status` and `git diff` (and `git diff --staged` if anything is staged). Read every changed file's diff.

## 3. Group

Each commit holds one idea a reader understands from its message alone: a bug fix together with its test, a feature's
model, service and endpoint, a docs update, a dependency bump.

A single file may hold changes that belong to different groups. Interactive staging isn't available here, so don't
guess: name the file and the changes mixed in it, and ask whether to commit it whole with one group or leave it for
the user to split.

## 4. Order

Earlier commits must not depend on later ones: a model before the service that uses it, a helper before its callers.

## 5. Messages

- Follow the convention the repo already uses: read `git log --oneline -20` and any commitlint or contributing config.
- With no convention, use Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`, with an
  optional scope, `fix(auth): ...`.
- First line under about 70 characters, imperative mood. Then a blank line and one to three bullets on what changed and
  why, naming files.

## 6. Stage and commit

- Stage files by name. Never `git add -A`, `git add .` or `git commit -a`.
- Never stage likely secrets: `.env*`, credential or key files, local settings. Name them to the user instead.
- Never pass `--no-verify`. If a hook fails, fix the cause, or stop and report the hook's output.

## 7. Finish

Show `git log --oneline` for the new commits. If you created a branch, offer to push it and open a pull request; don't
push without a yes.

If there is nothing to commit, say so and stop.
