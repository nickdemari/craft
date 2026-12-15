# Security

## What the guard doesn't catch

The guard stops common mistakes. It isn't a sandbox and won't stop a determined command. It doesn't see:

- git aliases (`git config alias.x 'reset --hard'`, then `git x`), or commands built at run time (`g=git; $g ...`,
  `eval $(...)`);
- scripts, Makefiles, package scripts and git hooks;
- deletion without git (`rm -rf`, `find -delete`);
- commands run by tools other than Bash;
- what a fetch earlier in the same line brings in: `git fetch && git reset --hard origin/main` and `git pull` are
  checked against the remote branch as last fetched;
- commits only the reflog still holds (`git branch -D`, `git reset --hard <older commit>`), which `git reflog`
  recovers;
- inside submodules: a forced submodule command always blocks, and a dirty submodule counts as a change in its parent.

It blocks some commands that would lose nothing:

- during a conflict, `--abort`, `--ours` or `--theirs` when the only changes are conflict markers;
- `git merge` or `git cherry-pick` of a commit that tracks a file ignored here, even if the merge doesn't touch it;
- `git stash -u && git checkout <branch>` in one line, since it checks the files before the stash (run the stash on its
  own first);
- `git stash drop` of an entry a branch still holds, and `git checkout <name>` where the name is both a branch and a
  folder;
- `git worktree remove` when the worktree only has ignored files such as `node_modules`;
- a git command sent to another machine (`ssh host git ...`), which it checks against this one;
- a quoted heredoc on a line that also names a shell (`bash -n x && cat > f <<'EOF'`), whose body it reads as commands.

If `python3` is missing, the hook input can't be read, or the hook is killed, Claude Code runs the command anyway. Use
Claude Code's permission rules and sandboxing for enforcement.

## What the plugin does on your machine

- The guard runs read-only git commands in the repository a command targets: `git status`, `git stash list`,
  `git rev-parse`, `git ls-files`, `git ls-tree`, `git clean -n`, `git worktree list`, `git symbolic-ref`,
  `git for-each-ref` and `git config --type=bool clean.requireForce`. It makes no network calls and writes nothing. It
  doesn't pass on `-c` settings from the command it checks.
- The session note reads files in the project and in `~/.craft/practices` (or `$CRAFT_PRACTICES_DIR`). It follows a
  practices file that is a symlink, and skips a record that is one. It makes no network calls and writes nothing.
- `/craft:stack`, `/craft:decide` and `/craft:before-building` publish their pages to your claude.ai account, private
  unless you share them, or write a local HTML file where they can't. `/craft:stack` and `/craft:decide` read public
  documentation.
- `/craft:stack` uses `gh` to find your `craft-stack` repos and, after you choose private or public, create one. It
  runs `git init` and commits in a folder beside the project, and adds a "Stack" section to the app's `CLAUDE.md` or
  `AGENTS.md`.
- `/craft:decide` and `/craft:adopt` write records in the app's records folder and commit nothing.
- `/craft:practices` uses `gh` and `git` to find or create your practices repo, and to commit and push lessons you
  approve.
- `/craft:smart-commit` checks branch protection through `gh`, may create and switch to a new branch, commits, and pushes
  or opens a pull request only if you say yes.
- `craft:auditor` runs the project's own tests and checks, which run the project's code.

## Reporting a problem

Open an issue with the command and what you expected. For anything you'd rather not post publicly, use the contact
page at [demarily.dev/contact](https://demarily.dev/contact/).
