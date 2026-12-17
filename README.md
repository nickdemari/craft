# craft

A [Claude Code](https://code.claude.com) plugin that helps you make the architecture decisions your app needs to grow to
large scale, in traffic and in screens and features, record them as decision records (ADRs), and keep to them. More at [demarily.dev/craft](https://demarily.dev/craft/).

## How it works

At session start Craft tells Claude which skill fits which moment, and lists the project's decision records. The skills
hand off to each other:

1. **`craft:mapping-decisions`** reads the app and the guides, asks for whatever is missing of the scale target, and
   lists the decisions it needs: those to make now, because they would cost a rewrite once the app is big, and those
   that can wait for a signal.
2. **`craft:choosing`** teaches one open choice on one page: the moment the options part ways, each option at its best,
   a pick and what it gives up, with links to the current docs it checked.
3. **`craft:recording`** writes the record in the app's `docs/decisions/` (or an existing `docs/adr/` or `doc/adr/`),
   in the format of the records already there. A changed mind gets a new record, and the old one is marked superseded.
4. **`craft:keeping-to-decisions`** checks later changes against the records, and stops to ask when one conflicts.
   When a record's signal shows up, such as slowness under load, it reopens that decision.

Nothing that depends on an open choice is built until its record exists.

## Guides

A guide lists the decisions worth making and what separates the options: those to make now, those that can wait for a
signal, and rules worth recording. It holds no answers: those are looked up in current docs each time.

| For | Guide |
|---|---|
| Any app: load and data | [`scale.md`](skills/mapping-decisions/scale.md) |
| Any app: many screens, features and people | [`app-size.md`](skills/mapping-decisions/app-size.md) |
| Rails | [`rails.md`](skills/mapping-decisions/stacks/rails.md) |
| Flutter with Firebase | [`flutter-firebase.md`](skills/mapping-decisions/stacks/flutter-firebase.md) |
| React with Supabase | [`react-supabase.md`](skills/mapping-decisions/stacks/react-supabase.md) |

Other stacks are worked out the same way without a guide. `craft:writing-stack-guides` adds one.

## What's in it

| Piece | Kind | What it does |
|---|---|---|
| `craft:using-craft` | Skill, shown at session start | When to use each of the others. |
| `craft:mapping-decisions` | Skill | The decisions an app needs for its scale target, and where each stands. |
| `craft:choosing` | Skill | One open choice taught on one page, with a pick and its sources. |
| `craft:recording` | Skill | Writes or supersedes a record in the app's own format. |
| `craft:keeping-to-decisions` | Skill | Checks a change against the records, and reopens a decision when its signal shows. |
| `craft:writing-stack-guides` | Skill | Adds or corrects a guide. |
| `craft:reviewer` | Agent | Checks a lesson, record or guide against its sources before you see it. No editing tools. |
| Session note | Hook | At session start, after `/clear` and after compaction: `using-craft`, then the record titles. |

The session note lists the titles in records folders up to five levels down, skipping `vendor`, `node_modules`, build
folders and worktrees. It drops control and invisible characters and stops at 9,000 bytes, under Claude Code's
10,000-character limit for hook output. [SECURITY.md](SECURITY.md) has the details.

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

macOS or Linux, with `sh`, `find`, `awk` and `sed`. Windows isn't tested.

## Development

```bash
sh tests/session_start_test.sh
```

```bash
claude plugin eval . --ablation none --runs 1 --trust-plugin
```

The evals run real Claude sessions on your account. `--ablation none` makes the skill checks count toward the score.

## License

MIT
