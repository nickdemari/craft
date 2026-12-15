# craft

A [Claude Code](https://code.claude.com) plugin for decision records, per-tool practices and careful changes. More at
[demarily.dev/craft](https://demarily.dev/craft/).

## What's in it

| Piece | Kind | What it does |
|---|---|---|
| `/craft:stack` | Skill | Choose a new app's stack one decision at a time, saved as decision records in a GitHub repo of its own. |
| `/craft:decide` | Skill | One hard-to-undo choice in an existing app (database, sign-in, payments, hosting, a job queue, a major library), taught on one page and saved as a record in the app. |
| `/craft:adopt` | Skill | Records for the choices an existing app has already made, from its code and notes. You confirm the list first; a reason nothing records is written as "Not recorded". |
| `/craft:practices` | Skill | Your practices repo: one file per tool with how to check work on it and its traps, shown in every project that uses the tool. |
| `/craft:before-building` | Skill | Before a new feature or redesign with a choice to make, one page: the result, what's in and out, and the choice. Nothing is built until you answer. |
| `craft` | Skill | Working rules: read before editing, trace server-side paths, fix the whole class of bug, keep to the decisions, protect unsaved work, verify where the change is seen. |
| `/craft:smart-commit` | Skill (you run it) | Splits changes into small commits in an order that builds, following the repo's convention. Moves to a new branch if the current one is protected. |
| `craft:scout` | Agent | Finds code on Haiku: files, signatures, callers. No built-in editing, shell or subagent tools. |
| `craft:auditor` | Agent | Checks the diff against the task. No editing tools; it uses the shell only to read and run checks. |
| Session note | Hooks | At session start: when to load the `craft` skill; then, from a second hook, the project's decision record titles and the practices for its tools. |
| Reminder | Hook | With each message: when to use `/craft:stack`, `/craft:decide` and `/craft:before-building`. |
| Guard | Hook | Blocks a git command that would lose unsaved work. |

## Decisions and practices

- **Decision records** live in each app's `docs/decisions/` (or an existing `docs/adr/` or `doc/adr/`), one choice per
  file. `/craft:decide` and `/craft:adopt` copy the format of the records already there. The `craft` skill tells Claude
  to read a record before changing what it covers, and to ask before going against it. It's an instruction, not a lock.
- **Practices** live in one repo of yours, cloned at `~/.craft/practices`, as `flutter.md`, `dart.md`, `node.md`,
  `astro.md`, `next.md`, `firebase.md`, `supabase.md`, `go.md`, `rust.md`, `python.md` and `unreal.md`.
  `/craft:practices` sets it up (private on GitHub, or local only) and adds a lesson only when you say yes.

At session start Craft lists the titles in records folders up to five levels down (skipping `vendor`, `node_modules`,
build folders and worktrees), and includes the practices for each tool whose file it finds up to three levels down:
`pubspec.yaml`, `package.json`, `astro.config.*`, `next.config.*`, `firebase.json`, `supabase/config.toml`, `go.mod`,
`Cargo.toml`, `pyproject.toml`, `requirements.txt`, `*.uproject`. It drops control and invisible characters and stops
at 9,000 bytes, under Claude Code's 10,000-character limit for hook output.

## The guard

A `PreToolUse` hook on the Bash tool. It finds each git command in the line and the folder it runs in, asks git what
it would lose, and blocks it if anything would be lost ("1 changed tracked file in /path/to/repo would be lost").
Otherwise Claude Code's usual permissions apply.

| Command | Blocks when |
|---|---|
| `git reset --hard`, `git reset --merge` | there are uncommitted changes, or the target commit would overwrite untracked or ignored files |
| `git checkout`/`git restore` of paths, `-p`, `--source` | those paths have uncommitted changes, or the source commit would overwrite untracked or ignored files |
| `git checkout -f`, `git switch -f`/`--discard-changes` | there are uncommitted changes, or the target would overwrite untracked or ignored files |
| `git checkout <branch>`, `git switch <branch>`, `git checkout -` | the branch tracks files that are ignored here |
| `git rm -f`, `git mv -f` | those paths have uncommitted changes |
| `git clean -f` | `git clean -n` with the same options lists something |
| `git worktree remove` | `--force` and the worktree has changes, it has ignored files, or it holds commits no branch or tag does |
| `--abort` or `--skip` of `merge`, `rebase`, `cherry-pick`, `revert`, `am`; `git read-tree -u --reset`, `git checkout-index -f`, `git apply -R` | there are uncommitted changes |
| `git stash drop`/`clear`, `git update-ref -d refs/stash`, `git reflog delete`/`expire` of the stash | there are stash entries |
| `git merge`, `git pull`, `git rebase`, `git cherry-pick`, `git reset --keep` | the incoming commit tracks files that are ignored here (for `pull`, as last fetched) |
| `git sparse-checkout set`/`reapply`/`init` | there are ignored files |
| `git submodule update`/`deinit --force`; any of the above under `xargs`, `parallel` or `find -exec` | always: it can't see what they act on |

It reads the line as bash would: separators, pipes, subshells and `{ }` groups, `$(...)`, backticks and `<(...)`,
`if`/`while`, comments, redirections, `cd`, `git -C`, git's global options, abbreviated options, `VAR=value`, wrappers
such as `sudo`, `env`, `timeout` and `xargs`, `sh -c`, `eval`, `env -S`, heredocs and here-strings fed to a shell, and
`echo`/`printf` piped to a shell. Quoted text is data, so `git commit -m "never git reset --hard"` passes; `$(...)` and
backticks still run inside double quotes and unquoted heredocs, and not inside single quotes or quoted heredocs.

It blocks when it can't tell:

- paths the shell builds at run time (`$(...)`, `$VAR`, `{a,b}`): it checks the whole repository instead;
- an earlier command in the line that may change files first (`git add -A && git reset --hard`). Read-only commands
  such as `ls`, `git status` and `git fetch` don't count;
- a folder it can't work out (`cd "$VAR"`, `cd -`, a `cd` that may not run, `--git-dir`, `GIT_DIR`);
- git checks that take over 6 seconds in total, a command over 200,000 characters, nesting over four levels, or an
  error in the guard itself.

It's a guard against mistakes, not a security boundary. [SECURITY.md](SECURITY.md) lists what it doesn't catch.

## Install

From the root of each project that should use it:

```bash
claude plugin marketplace add nickdemari/craft
```

```bash
claude plugin install craft@craft --scope project
```

`--scope project` records it in the repo's `.claude/settings.json`; use `--scope local` to keep it to yourself.

## Requirements

- macOS or Linux, with `git` and `python3` 3.9 or later. Windows isn't tested.
- Optional: the GitHub CLI (`gh`), signed in. Without it, smart-commit asks before committing instead of checking
  branch protection, stack records stay in a folder beside the project, and practices stay on this machine.

If `python3` is missing or the hook input can't be read, Claude Code shows the error and runs the command unchecked.

## Development

```bash
python3 -m unittest discover -s tests -v
sh tests/session_start_test.sh
```

The guard tests run the hook on throwaway repositories, as Claude Code does. CI runs them on Linux and macOS with
Python 3.9 and 3.13, with `ruff` and `mypy --strict`.

## License

MIT
