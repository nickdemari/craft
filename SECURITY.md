# Security

## What the guard is for

The guard catches the common ways a coding agent throws away work by mistake. It is not a sandbox and does not stop
a determined or adversarial command. Known limits:

- Git aliases (`git config alias.x 'reset --hard'`, then `git x`) are not expanded.
- Commands built at run time (`g=git; $g reset --hard`), scripts, Makefiles and package scripts are not inspected.
- Non-git deletion (`rm -rf`, `find -delete`) is out of scope.
- If `python3` is missing or the hook errors, Claude Code runs the command anyway.

Use Claude Code's permission rules (`permissions.deny`) and sandboxing for enforcement.

## What the plugin does on your machine

- The guard runs `git status`, `git stash list` and `git rev-parse` in the repository a command targets. It reads
  nothing else and makes no network calls.
- `/craft:smart-commit` calls the GitHub API through `gh` to check branch protection.
- The skills and agents are Markdown instructions.

## Reporting a problem

For a guard bypass that matters to your workflow, open an issue with the command and what you expected. For anything
you'd rather not post publicly, use GitHub's private vulnerability reporting on this repository.
