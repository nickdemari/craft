# craft

An engineering discipline for [Claude Code](https://code.claude.com), packaged as a plugin. More at
[demarily.dev/craft](https://demarily.dev/craft/).

## What's in it

| Piece | Kind | What it does |
|---|---|---|
| `/craft:stack` | Skill | Helps you choose a stack and understand it, one decision at a time, and saves it as decision records in a GitHub repo of its own. Details below. |
| `/craft:decide` | Skill | For an app that already exists: one hard-to-undo choice (database, sign-in, payments, hosting, a job queue, a major library) taught on one page like a stack lesson, then saved as a decision record in the app's `docs/decisions/`. |
| `/craft:adopt` | Skill | Writes decision records for the choices an existing app has already made, from its code, config and notes. You confirm the list first. Where nothing records why a choice was made, it is told to write "Not recorded" rather than guess. |
| `/craft:practices` | Skill | Keeps your practices repo: one file per tool (`flutter.md`, `astro.md`, …) with how to check work on it and the traps to avoid, read by every project on that tool. Details below. |
| `/craft:before-building` | Skill | Before a new feature or redesign, shows one page: a drawing of the result, why, what's in and out, and the choice that's yours. Nothing is built until you answer. |
| Reminder | Hook | With each message you send, adds a short note telling Claude when to use `/craft:stack`, `/craft:decide` and `/craft:before-building`. |
| `craft` | Skill | The working rules: read before editing, trace every server-side path, fix the whole class of bug, work to the practices and keep to the decisions, protect work that can't be recovered, verify where the change is seen, report plainly. Claude loads it when it edits code or fixes a bug. |
| `/craft:smart-commit` | Skill (you run it) | Splits your changes into atomic commits in an order that builds. A file that mixes two changes can't be split (interactive staging isn't available to Claude); it asks you how to handle it. Follows the repo's commit convention, stages files by name, never uses `--no-verify`, and moves to a new branch if the current one is protected. |
| `craft:scout` | Agent | A fast code locator on Haiku: files, signatures, callers and call paths. It uses the session's code-intelligence tools when there are any, and has no file-editing, shell or subagent tools. |
| `craft:auditor` | Agent | Checks the diff against the task as you stated it: scope, correctness, missed instances of the same bug, leftovers, and what is untested. It has no file-editing tools; it has shell access to read the diff and run your checks, and is instructed not to change anything. |
| Session note | Hook | At session start, adds two sentences telling Claude to load the `craft` skill before it edits, fixes or calls a task done, then lists the project's decision records and includes the practices for its tools. It reads local files only. |
| Guard | Hook | Before Claude runs a shell command, blocks any git command that would actually lose work. Details below. |

## Choosing a stack

Say what you're building, or ask what the stack should be. Craft then:

1. **Draws the map:** the layers your project needs, and the five to eight choices that are expensive to undo. It makes
   the small ones for you and lists them.
2. **Teaches one choice at a time,** on a page: a real moment in your project, each option going through it, its pick, what
   you give up, and what would change the pick. Claims are checked against current docs, with links. You choose, or ask.
3. **Saves each choice** as a decision record (ADR), in a folder beside your project.
4. **Gives the stack its own GitHub repo** when the last choice is made. It asks private or public every time and creates
   nothing until you answer. Before anything goes public, you see what will be published.

Your app gets a link to the stack. Choices that belong to one app stay with that app, so another app can use the same
stack. Craft finds your stacks again by the `craft-stack` topic it puts on them. It needs the GitHub CLI (`gh`), signed in,
for the repo; without it the records stay in the folder.

## Decisions and practices

Craft keeps two kinds of notes, and every session starts by listing the ones that apply:

- **Decision records** live in each app's `docs/decisions/` folder, numbered, one choice each. `/craft:decide` adds one
  for a new choice, and `/craft:adopt` writes them for choices an app has already made. Both copy the format of the
  records already in the folder. Before Claude changes something a record covers, the `craft` skill tells it to read
  the record and, if the change goes against it, to stop and ask. That's an instruction to Claude, not a lock.
- **Practices** live in one repo of yours, cloned at `~/.craft/practices`: a file per tool, starting with how to check
  work on that tool, then the traps. A lesson learned in one Flutter app reaches every Flutter app. `/craft:practices`
  sets the repo up (private on GitHub, or local only), can start it from your existing `CLAUDE.md` notes, and adds a
  lesson only when you say yes.

At session start, Craft looks up to three folders deep for decision records and for the files that show which tools a
project uses (`pubspec.yaml`, `package.json`, `astro.config.*`, `next.config.*`, `firebase.json`,
`supabase/config.toml`, `go.mod`, `Cargo.toml`, `pyproject.toml`, `requirements.txt`, `*.uproject`). It prints the
record titles, and the practices files for those tools in full, so Claude has them without reading outside the
project. Without a practices repo it says nothing about practices.

## The guard

A `PreToolUse` hook on the Bash tool. It parses the command, finds each git invocation and the directory it acts on,
and checks whether running it would lose something. If it would, the guard blocks the command and tells Claude
what is at stake ("1 changed tracked file in /path/to/repo would be lost"). If nothing would be lost, the guard stays out of
the way and Claude Code's usual permissions apply.

| Command | Blocks when |
|---|---|
| `git reset --hard [<commit>]`, `git reset --merge` | tracked files have uncommitted changes, or `<commit>` tracks untracked or ignored files on disk |
| `git checkout <paths>`, `git checkout [<commit>] -- <paths>`, `git restore <paths>` (unless `--staged` only), `git checkout -p` | those paths have uncommitted changes |
| `git checkout -f`, `git switch -f`, `git switch --discard-changes` | tracked files have uncommitted changes, or the target tracks untracked or ignored files on disk |
| `git checkout <branch>`, `git switch <branch>` | the branch tracks files that are ignored on disk (git overwrites those silently) |
| `git rm -f` (without `--cached`), `git mv -f` | the paths involved have uncommitted changes |
| `git clean -f` / `--force` (not `-n` or `-i`), or `git clean` with `clean.requireForce=false` | untracked files exist (`-x`: untracked or ignored; `-X`: ignored) |
| `git worktree remove` | `--force`: the worktree has any changes; without it, the worktree has ignored files (git deletes those) |
| `git merge`/`rebase`/`cherry-pick`/`revert`/`am --abort`, `git read-tree -u --reset`, `git checkout-index -f` | tracked files have uncommitted changes |
| `git stash drop`/`clear`, `git update-ref -d refs/stash`, `git reflog delete stash@{n}`, `git reflog expire --all` or `... refs/stash` | the repo has stash entries |
| `git merge`, `git pull`, `git rebase`, `git cherry-pick`, `git reset --keep` | the incoming commit tracks files that are ignored on disk (for `pull`, as of the last fetch) |
| `git sparse-checkout set`/`reapply`/`init` | the repo has ignored files (sparse checkout deletes those in directories it removes) |
| a git command run through `xargs`, `parallel` or `find -exec` | always, since its paths come from another command's output |
| `git submodule foreach '<cmd>'`, `git submodule update`/`deinit --force` | `<cmd>` is risky, or always for `--force` (submodules aren't inspected) |

It reads the command the way bash would for this purpose: `&&`, `;`, `||`, pipes, newlines and line continuations,
subshells, `$(...)` and backticks, `if`/`while` blocks, `!`, redirections, `cd`, `git -C <dir>`, git's global
options, abbreviated long options (`--har`), `VAR=value` prefixes, wrappers such as `sudo -u`, `env -C`, `nice -n`,
`timeout` and `flock`, here-strings and heredocs fed to a shell, `echo '...' | sh`, and `sh -c` / `bash -lc` / `eval` strings. Text inside arguments and heredoc bodies is not a command, so
`git commit -m "never run git reset --hard"` passes. Commands inside `$(...)` and backticks are, even inside quotes.

It also checks what the commit being moved to would overwrite: `git reset --hard <commit>`, `git checkout -f` and
`git switch --discard-changes` replace untracked and ignored files that the target tracks, and even a plain
`git checkout <branch>` or `git switch <branch>` silently replaces ignored files, such as a local `.env`, that the
branch tracks.

When in doubt, it blocks:

- an earlier command in the same line that may change the repository first (`git add -A && git reset --hard`,
  `git stash && git stash drop`); read-only commands such as `git status`, `git fetch` or `ls` don't count;
- a directory it can't work out (`cd -`, `cd "$VAR"`, a path that doesn't exist), or a repository named by
  `--git-dir`, `--work-tree` or `GIT_DIR`;
- git checks that don't finish within 6 seconds in total, well inside the hook's 15-second limit;
- shell nesting deeper than four levels of `sh -c` / `eval`;
- a commented-out command is skipped only up to the next `;`, `&&` or `|`, so a comment can make it block, never pass.

**It is a guard against honest mistakes, not a security boundary.** It does not follow git aliases, scripts, or
commands assembled at run time from variables. Commits that are only in the reflog (`git branch -D`,
`git reset --hard <older commit>`) are out of scope: they are recoverable. See [SECURITY.md](SECURITY.md).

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
- macOS or Linux, with `git` and `python3` (3.9 or later) on your `PATH`. The guard uses only Python's standard
  library. Windows isn't tested.
- Optional: the GitHub CLI (`gh`), signed in. `/craft:smart-commit` uses it to check branch protection, and says so
  and asks before committing if it can't. `/craft:stack` and `/craft:practices` use it to find and create your repos;
  without it, stack records stay in a folder beside the project and practices stay on this machine.

## Failure modes

- If `python3` is missing, or the hook payload can't be read, the hook errors and Claude Code lets the command run; the
  error is shown in the session. The guard does not fail closed.
- If its git checks run out of their 6-second budget, the guard blocks rather than guessing.

## Development

```bash
python3 -m unittest discover -s tests -v
sh tests/session_start_test.sh
```

The guard tests build throwaway repositories (clean, dirty, untracked, ignored, stashed, worktrees, submodules) and run the
hook as Claude Code does, with a JSON payload on stdin, ignoring your global git config. CI runs them on Linux and
macOS with Python 3.9 and 3.13, plus `ruff check`, `ruff format --check` and `mypy --strict` (config in
`pyproject.toml`).

## License

MIT
