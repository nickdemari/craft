# Security

## What the guard is for

The guard catches the common ways a coding agent throws away work by mistake. It is not a sandbox and does not stop
a determined or adversarial command. Known limits:

- Git aliases (`git config alias.x 'reset --hard'`, then `git x`) are not expanded.
- Commands built at run time (`g=git; $g reset --hard`), scripts, Makefiles and package scripts are not inspected.
- Commands inside Makefiles, package.json scripts, git hooks or other files are not inspected.
- Non-git deletion (`rm -rf`, `find -delete`) is out of scope.
- Commits that only the reflog still holds (`git branch -D`, `git reset --hard <older commit>`) are out of scope,
  because `git reflog` recovers them.
- Inside submodules it doesn't check what would be lost: a forced submodule command is always blocked, and a dirty
  submodule counts as a changed tracked file in its parent.
- `git pull` is checked against the last fetched state of the remote branch, since the incoming commits aren't known
  until the fetch runs.
- The shell parsing is an approximation of bash. Where it can't tell where a command acts, or whether an earlier
  command in the same line changed the repository, it blocks.
- If `python3` is missing, the payload can't be read, or the hook is killed, Claude Code runs the command anyway.

Use Claude Code's permission rules (`permissions.deny`) and sandboxing for enforcement.

## What the plugin does on your machine

- The guard runs only read-only git commands, in the repository a command targets: `git status`, `git stash list`,
  `git rev-parse`, `git ls-files`, `git ls-tree` and `git config --type=bool clean.requireForce`. It makes no
  network calls and writes nothing.
- `/craft:smart-commit` calls the GitHub API through `gh` to check branch protection.
- `/craft:stack` uses `gh` to look for your repos with the `craft-stack` topic, and to create a repo under your account. It
  asks private or public first, and shows what will be published before a public one. It writes records in a folder beside
  your project and reads public documentation on the web.
- The session note hook prints a short file from the plugin, then lists the project's decision records and includes the
  practices for its tools. It reads local files in the project and in `~/.craft/practices`, makes no network
  calls and writes nothing. The reminder hook prints a short file from the plugin.
- `/craft:practices` uses `gh` to find or create your practices repo (it says it will be private and asks first), and
  `git` to pull, commit and push lessons you've approved. `/craft:decide` and `/craft:adopt` write records into the
  app's `docs/decisions/` folder and commit nothing; `/craft:decide` reads public documentation on the web.
- The skills and agents are Markdown instructions.

## Reporting a problem

For a guard bypass that matters to your workflow, open an issue with the command and what you expected. For anything
you'd rather not post publicly, use GitHub's private vulnerability reporting on this repository.
