# Changelog

## 0.2.0

The guard is rewritten in Python after an adversarial review found bypasses and false positives in 0.1.0.

- **Guard asks instead of blocking.** It returns a `PreToolUse` "ask" decision with what would be lost, so an
  intended `reset --hard` is one approval away rather than a dead end.
- **Guard parses the command.** It follows compound commands, `cd`, `git -C`, git's global options, env prefixes,
  wrappers and `sh -c` / `eval`. Text inside arguments no longer triggers it.
- **More commands covered:** single-path `checkout` / `restore`, `checkout -f`, `switch -f` / `--discard-changes`,
  `reset --merge`, `clean --force`, `rm -f`, and deleting the stash through `update-ref` or `reflog`.
- **Precise checks:** it looks only at the paths a command touches, checks ignored files for `clean -x` / `-X`, and
  checks stash entries only for stash deletion. It no longer blocks `git stash drop` when there are no stashes.
- **Tests and CI:** a test suite over real repositories, run on Linux and macOS with Python 3.9 and 3.13.
- `smart-commit`: checks both classic branch protection and rulesets without admin rights, follows the repo's commit
  convention (Conventional Commits otherwise), never uses `--no-verify`, handles detached HEAD.
- `auditor`: its shell access is documented and limited by instruction to reading and checking.
- `craft` skill: general reporting rules only; covers single-file discards.
- Manifests gain `homepage`, `repository` and descriptions. Adds SECURITY.md.

## 0.1.0

First release.
