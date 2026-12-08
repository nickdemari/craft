# craft

An engineering discipline for Claude Code, packaged as a plugin.

## What's in it

| Piece | What it does |
|---|---|
| `craft` skill | The working rules: read before editing, trace every server-side path, fix the whole class of bug, verify where the user looks, report plainly. Loads on its own when Claude edits or fixes things. |
| `/craft:smart-commit` | Turns your changes into small atomic commits. Branches off first if the current branch is protected. Never `git add -A`. |
| `scout` agent | Read-only discovery on Haiku. Returns symbols, signatures and call paths, never edits. |
| `auditor` agent | Read-only audit of the diff against the task as stated, before calling it done. |
| Dirty-tree guard | A hook that blocks `git reset --hard`, `git checkout -- .`, `git restore .`, `git clean -f` and stash drops while you have uncommitted changes. |

## Install

```bash
claude plugin marketplace add nickdemari/craft
```

```bash
claude plugin install craft@craft
```

Needs `git` and `python3` on your PATH for the hook. `smart-commit` uses `gh` for the branch-protection check and falls back cleanly without it.

## License

MIT
