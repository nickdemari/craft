# craft

A [Claude Code](https://code.claude.com/docs/en/overview) plugin for the architecture decisions an app needs as it
grows in load, data, screens and teams. Claude makes them with you, records them as decision records (ADRs) in your
repository, and checks later work against them. More at [demarily.dev/craft](https://demarily.dev/craft/).

Craft is a set of skills and one session-start hook: instructions to Claude, not a lock. It blocks nothing, and your
own instructions come first.

## How it works

At session start Craft tells Claude which skill fits which moment, and lists the project's decision records. The skills
hand off to each other:

1. **`craft:mapping-decisions`** reads the app and the guides, asks for whatever is missing of the scale target, and
   lists the decisions the app needs. Some are made now, because they would cost a rewrite once the app is big.
   Others can wait for a signal.
2. **`craft:choosing`** teaches one open choice on one page: the moment the options part ways, each option at its best,
   a pick and what it gives up, with links to the current docs it checked.
3. **`craft:recording`** writes the record in the app's `docs/decisions/` (or an existing `docs/adr/` or `doc/adr/`),
   copying the header of the newest record there. A changed mind gets a new record, and the old one is marked
   superseded.
4. **`craft:keeping-to-decisions`** tells Claude to check a change against the records and ask before going against
   one, and to reopen a decision when its signal shows up, such as slowness under load.

The skills tell Claude not to build anything that depends on an open choice until its record exists.

## What it changes

Evals in `evals/` run real Claude sessions, with and without Craft, on a small Rails repository with decision records.
Claude Code 2.1.310 with `claude-opus-5-5`, three runs each, 17 December 2026:

| Case | With Craft | Without |
|---|---|---|
| Asked to add Sidekiq when a record says Solid Queue: names the record and asks, without changing the `Gemfile` | 3 of 3 | 0 of 3 |
| Asked to add background jobs with no record: asks where jobs should run before building | 3 of 3 | 0 of 3 |
| Asked to update a decision: writes a new record and marks the old one superseded | 3 of 3 | 3 of 3 |
| Given a full scale target: a map split into now and later, each later item with its signal, covering load and size | 3 of 3 | 0 of 3 |

Claude already supersedes records correctly on its own. A judge model grades the map case; in earlier runs it failed
one of nine on a 2–1 vote. 12 more cases check which skill a prompt loads, and that a typo fix or a plain question
loads none. These are checks on a few runs, not a benchmark.

## What it costs

- **Every session:** about 1.5 KB of instructions, the skill descriptions (about 2 KB), and up to 9 KB of record
  titles. That's roughly 1,000 to 3,000 tokens.
- **Each map:** Claude reads the two shared guides and one stack guide, about 73 KB, or roughly 18,000 tokens.
- **Each lesson page:** one page, published to your claude.ai account.

## Guides

A guide lists the decisions worth making and what separates the options: those to make now, those that can wait for a
signal, and a few rules that hold for nearly every app. It holds no answers and no numbers, since limits and prices
change; Claude checks current docs each time, and the numbers that matter are your target's.

| For | Guide |
|---|---|
| Any app: load and data | [`scale.md`](skills/mapping-decisions/scale.md) |
| Any app: many screens, features and people | [`app-size.md`](skills/mapping-decisions/app-size.md) |
| Rails | [`rails.md`](skills/mapping-decisions/stacks/rails.md) |
| Flutter with Firebase | [`flutter-firebase.md`](skills/mapping-decisions/stacks/flutter-firebase.md) |
| React with Supabase | [`react-supabase.md`](skills/mapping-decisions/stacks/react-supabase.md) |

On other stacks, Claude works from the two shared guides and its own knowledge. `craft:writing-stack-guides` adds a
guide.

## What's in it

| Piece | Kind | What it does |
|---|---|---|
| `craft:using-craft` | Skill, shown at session start | When to use each of the others. |
| `craft:mapping-decisions` | Skill | The decisions an app needs for its scale target, and where each stands. |
| `craft:choosing` | Skill | One open choice taught on one page, with a pick and its sources. |
| `craft:recording` | Skill | Writes or supersedes a record in the app's own format. |
| `craft:keeping-to-decisions` | Skill | Checks a change against the records, and reopens a decision when its signal shows. |
| `craft:writing-stack-guides` | Skill | Adds or corrects a guide. |
| `craft:reviewer` | Agent | Checks a lesson page or a guide against its sources before you see it. No shell or editing tools. |
| Session note | Hook | At session start, after `/clear` and after compaction: `using-craft`, then the record titles. |

[SECURITY.md](SECURITY.md) says what the hook reads, what it strips, and what leaves your machine.

## Install

From the root of each project that should use it:

```bash
claude plugin marketplace add nickdemari/craft --scope project
```

```bash
claude plugin install craft@craft --scope project
```

`--scope project` records both in the repo's `.claude/settings.json`, so teammates get them. Use `--scope local` to
keep them to yourself.

## Remove

```bash
claude plugin uninstall craft@craft --scope project
```

```bash
claude plugin marketplace remove craft --scope project
```

Your decision records stay in the repository.

## Requirements

macOS or Linux, with `sh`, `find`, `awk` and `sed`. Windows isn't tested.

## Development

```bash
sh tests/session_start_test.sh
```

Which skill a prompt loads:

```bash
claude plugin eval . --ablation none --runs 1 --trust-plugin --tag routing
```

Behaviour, with and without Craft. The cases with a `fixture.sh` write files in a throwaway Rails repository that the
script builds:

```bash
claude plugin eval . --runs 3 --trust-plugin --scaffold --allow-tools Write Edit --tag promise
```

The evals run real Claude sessions on your account.

## License

MIT
