# craft

An engineering discipline for [Claude Code](https://code.claude.com), packaged as a plugin. More at
[demarily.dev/craft](https://demarily.dev/craft/).

## What's in it

| Piece | Kind | What it does |
|---|---|---|
| `craft` | Skill | The working rules: read before editing, trace every server-side path, fix the whole class of bug, protect work that can't be recovered, verify where the change is seen, report plainly. Claude loads it when it edits code or fixes a bug. |
| `/craft:smart-commit` | Skill (you run it) | Splits your changes into atomic commits in an order that builds. Follows the repo's commit convention, stages files by name, never uses `--no-verify`, and moves to a new branch if the current one is protected. |
| `craft:scout` | Agent | A fast code locator on Haiku: files, signatures, callers and call paths. It has no write or shell tools. |
| `craft:auditor` | Agent | Checks the diff against the task as you stated it: scope, correctness, missed instances of the same bug, leftovers, and what is untested. It has no file-editing tools; it has shell access to read the diff and run your checks, and is instructed not to change anything. |
| Guard | Hook | Before Claude runs a shell command, asks you to approve any git command that would actually lose work. Details below. |

## The guard

A `PreToolUse` hook on the Bash tool. It parses the command, finds each git invocation and the directory it acts on,
and checks whether running it would lose something. If it would, Claude Code asks you to approve the command and shows
what is at stake ("1 changed tracked file in /path/to/repo would be lost"). If nothing would be lost, the command runs
without a prompt.

| Command | Asks when |
|---|---|
| `git reset --hard`, `git reset --merge` | tracked files have uncommitted changes |
| `git checkout <paths>`, `git checkout -- <paths>`, `git checkout <commit> -- <paths>` | those paths have uncommitted changes |
| `git restore <paths>` (unless `--staged` only) | those paths have uncommitted changes |
| `git checkout -f`, `git switch -f`, `git switch --discard-changes` | tracked files have uncommitted changes |
| `git rm -f` (without `--cached`) | those paths have uncommitted changes |
| `git clean -f` / `--force` | untracked files exist (`-x`: untracked or ignored; `-X`: ignored) |
| `git stash drop`, `git stash clear`, `git update-ref -d refs/stash`, `git reflog expire ... refs/stash` | the repo has stash entries |

It follows `&&`, `;`, `||`, pipes, newlines, subshells, `cd`, `git -C <dir>`, git's global options, `VAR=value`
prefixes, wrappers such as `env` and `command`, and `sh -c` / `bash -c` / `eval` strings. Text inside arguments is not
a command, so `git commit -m "never run git reset --hard"` passes. When the repository can't be resolved
(`--git-dir`, `--work-tree`, `GIT_DIR`), it asks.

**It is a guard against honest mistakes, not a security boundary.** It does not follow git aliases, scripts, or
commands assembled at run time from variables. See [SECURITY.md](SECURITY.md).

## Install

```bash
claude plugin marketplace add nickdemari/craft
```

```bash
claude plugin install craft@craft
```

To record it for everyone who works in a repository, install with `--scope project` from the repo root. That writes
the plugin into the repo's `.claude/settings.json`; each teammate still runs the two commands above once.

## Requirements

- Claude Code with plugin support.
- `git` and `python3` (3.9 or later) on your `PATH`. The guard uses only Python's standard library.
- Optional: the GitHub CLI (`gh`), which `/craft:smart-commit` uses to check branch protection. Without it, it says
  it couldn't check and carries on.

## Failure modes

- If `python3` is missing, or the hook payload can't be read, the hook errors and Claude Code lets the command run; the
  error is shown in the session. The guard does not fail closed.
- If a `git status` check takes longer than 4 seconds, the guard asks rather than guessing.

## Development

```bash
python3 -m unittest discover -s tests -v
```

The tests build throwaway repositories (clean, dirty, untracked, ignored, stashed) and run the hook as Claude Code
does, with a JSON payload on stdin. CI runs them on Linux and macOS with Python 3.9 and 3.13.

## License

MIT
