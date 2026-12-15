---
name: practices
description: Keep the user's practices repo, one Markdown file per tool (flutter.md, astro.md, supabase.md and so on) with how to check work on that tool and the traps to avoid, read by every project that uses the tool. Use when the user asks to set up practices, start them from their notes, or save a lesson for a tool, and when they say yes to a lesson Craft offered.
---

The practices repo holds what's true of a tool in every project, not one app's details. Its local copy lives at
`~/.craft/practices`. The session note includes the
file for each tool the project uses, by these names: `flutter.md`, `dart.md`, `node.md`, `astro.md`, `next.md`,
`firebase.md`, `supabase.md`, `go.md`, `rust.md`, `python.md`, `unreal.md`. Files under other names aren't loaded.

## A practices file

`flutter.md`, named after the tool in lowercase:

```markdown
# Flutter

## How to check

- Use the Flutter version the project pins (`.fvmrc`, or `flutter-version` in CI), not the one on PATH.
- `dart analyze --fatal-warnings lib/`, then `flutter test`.

## Traps

- Flutter web doesn't content-hash `main.dart.js`: never cache it as immutable. (demarily.live, 2026-11)
```

One line per item. Each trap says where and when it was learned. Anything taken from docs links them with the date
checked. No client names, secrets or private URLs.

## Set it up

If `~/.craft/practices` doesn't exist:

1. Look for one: `gh repo list --topic craft-practices --limit 5 --json nameWithOwner`. If there is one,
   `gh repo clone <owner>/<name> ~/.craft/practices` and stop.
2. Otherwise suggest the name `practices` and the account (`gh api user --jq .login`), and say it will be private. On
   yes: `gh repo create <name> --private --add-readme`, then
   `gh repo edit <owner>/<name> --add-topic craft-practices`, then `gh repo clone <owner>/<name> ~/.craft/practices`.
3. Without `gh`, or if they'd rather not use GitHub: `git init ~/.craft/practices`, and say it lives on this machine
   only.

## Start from their notes

When they ask, read the `CLAUDE.md` and `AGENTS.md` files in the folder that holds their projects (ask which one).
Pick the lines that are true of a tool in general, not of one app. Group them by tool, and show each tool's draft. Write
only the lines they approve.

## Save a lesson

1. If the repo has a remote, `git -C ~/.craft/practices pull --ff-only`, so you edit the newest copy.
2. Show the one line and the file it goes in, and say it will be committed and pushed. On yes, add it under `## Traps` (or `## How to check`), creating the file
   from the shape above if needed.
3. `git -C ~/.craft/practices commit` it as `<tool>: <the lesson in a few words>`. If the repo has a remote,
   `git -C ~/.craft/practices pull --rebase`, then `git -C ~/.craft/practices push`.

Never write to the repo without a yes.
