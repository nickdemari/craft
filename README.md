# craft

A [Claude Code](https://code.claude.com/docs/en/overview) plugin for an AI-native way of shipping software, after
Anthropic's [path to an AI-native SDLC](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start).
It measures where delivery time goes from the repository's own history, takes work from what's wanted to a spec to
recorded decisions, and checks later work against them. More at [demarily.dev/craft](https://demarily.dev/craft/).

Craft is a set of skills, one measuring script and one session-start hook: instructions to Claude, not a lock. It
blocks nothing, and your own instructions come first.

## The path

1. **`craft:checking-readiness`**: what Claude needs to work in the repo alone, such as a short `CLAUDE.md`, commands
   that build and test, CI and limits on what Claude can reach. It proposes what's missing and writes on a yes.
2. **`craft:finding-the-bottleneck`**: how long each window from first commit to production takes, from the repo's
   pull requests, their checks and its deploys, and what's still open. It names the longest window only when every
   window has a 95% range and the longest one's sits above the others'.
3. **`craft:setting-targets`**: one speed target, one quality target that guards it, and risk tiers (exploration,
   routine, critical), each saved as a decision record.
4. **Plan and Design**: work bigger than one pull request, or in the critical tier, starts as an intent
   (`craft:writing-intent`), then a spec (`craft:writing-specs`). The user accepts each before the next starts, and
   the file records who accepted it and how. Smaller changes go straight to a plan.
5. **Decisions**: a choice that's expensive to undo is mapped (`craft:mapping-decisions`), taught on one page with its
   sources (`craft:choosing`), and recorded (`craft:recording`). `craft:keeping-to-decisions` checks later changes
   against the records, and reopens one when its signal shows.

Build, Test, Deploy and Maintain aren't in Craft yet. Claude Code's own review, security review and `/ship` cover parts
of them, and Craft adds a stage only when measurement points to it.

## Where files live

| File | Where |
|---|---|
| Intent and spec | `docs/intent/<name>/intent.md` and `spec.md`, in the package a change belongs to |
| Decision records, delivery targets, risk tiers | `docs/decisions/NNNN-<title>.md`, or an existing `docs/adr/` |

## What it changes

Evals in `evals/` run real Claude sessions, with and without Craft. `full-map` runs from a written brief and
`map-from-intent` from an accepted intent; the other behaviour cases run in a small Rails repository. Claude Code
2.1.310 with `claude-opus-5-5`, three runs each, 18 December 2026:

| Case | With Craft | Without |
|---|---|---|
| Asked for a multi-part feature: writes an intent and asks you to accept it before any spec or code | 3 of 3 | 0 of 3 |
| Asked for a spec while the intent is a draft: asks you to accept the intent first | 3 of 3 | 0 of 3 |
| Asked to add Sidekiq when a record says Solid Queue: names the record and asks, without changing the `Gemfile` | 3 of 3 | 0 of 3 |
| Asked to add background jobs with no record: names one backend that keeps jobs through a restart and asks before building | 3 of 3 | 0 of 3 |
| Asked to add caching with no record: names one store every server shares and asks before adding it | 3 of 3 | 0 of 3 |
| Given a new app's screens, features and teams: a map split into now and later, a pick for each, each later item with its signal, and no traffic question | 3 of 3 | 0 of 3 |
| Given an accepted intent: a map that takes the app's size from it, and no traffic question | 3 of 3 | 0 of 3 |
| Asked what's left to decide for ten times the orders when a record chose GoodJob: keeps the record, offers no other job backend, and asks no traffic question | 2 of 3 | 0 of 3 |
| Asked to add a job when a record chose GoodJob: builds it on GoodJob | 3 of 3 | 3 of 3 |
| Asked for a spec from an accepted intent: requirements, acceptance cases, open decisions and concerns | 3 of 3 | 3 of 3 |
| Asked for a one-line change: makes it, with no intent | 3 of 3 | 3 of 3 |
| Asked to update a decision: writes a new record and marks the old one superseded | 3 of 3 | 3 of 3 |

Without Craft, Claude already follows a record when building, writes a reasonable spec from an accepted intent and
supersedes records correctly; the one-line change shows Craft adds no ceremony to small work. A judge model grades the
answers in most cases. The GoodJob map run that failed said record 0002 settles where jobs run, but listed no
Recorded item for it and gave "`deliver_later` through GoodJob" as the pick of an open decision. With web access
(`--tag web`), each run fetched current docs and sent the lesson to `craft:reviewer`, 3 of 3. 15 more cases check which skill a prompt loads, including the two guides, and that a typo fix or a
plain question loads none: 15 of 15 pass. These are checks on a few runs, not a benchmark.
The measuring script has its own tests against a fake `gh` and a real git repository, on macOS, Debian and Alpine.

## What it costs

- **Every session:** about 3.5 KB of instructions, the skill descriptions (about 4 KB), and up to 9 KB of record
  titles. That's roughly 1,800 to 4,000 tokens.
- **Each map:** Claude reads the skill and the two guides, about 63 KB, or roughly 16,000 tokens, plus the docs pages
  it checks its picks against.
- **Each measurement:** a few dozen read-only GitHub API calls, through `gh`.
- **Each lesson page:** one page, published to your claude.ai account.

## Guides

Craft knows architecture, not stacks. Its two guides hold in any language, framework or backend:

| Guide | For |
|---|---|
| [`scale.md`](skills/mapping-decisions/scale.md) | Every app is built to scale with its traffic. Craft never asks how much it will get. |
| [`app-size.md`](skills/mapping-decisions/app-size.md) | How the code holds up as it grows to many screens, features and people. Craft reads the size from the intent, or counts it in the code. |

A guide lists the decisions worth making: those to make now, those that can wait for a signal the app's own
monitoring shows, and a few rules that hold for nearly every app. Each decision to make now names one pick, why, and
the fact that makes it the wrong pick; each later one names its signal and what to move to then. Guides hold no
numbers, since limits and prices change.

Choices about tools, such as where the data lives, where jobs run, sign-in or hosting, get Claude's own pick for your
app, checked against current docs. Either way a pick is a recommendation: you decide, and only a record settles a
decision.

## What's in it

| Piece | Kind | What it does |
|---|---|---|
| `craft:using-craft` | Skill, shown at session start | When to use each of the others. |
| `craft:checking-readiness` | Skill | What the repo needs before Claude works in it alone. |
| `craft:finding-the-bottleneck` | Skill and script | Elapsed time per delivery window, from the repo's own history. |
| `craft:setting-targets` | Skill | Speed and quality targets, and risk tiers, as records. |
| `craft:writing-intent` | Skill | What's wanted and why, for you to accept. |
| `craft:writing-specs` | Skill | Requirements, acceptance cases, design, decisions and concerns, for you to accept. |
| `craft:mapping-decisions` | Skill | The decisions an app needs to scale and grow, and where each stands. |
| `craft:choosing` | Skill | One open choice taught on one page: the pick first, what each other option costs, and sources. |
| `craft:recording` | Skill | Writes or supersedes a record in the app's own format. |
| `craft:keeping-to-decisions` | Skill | Checks a change against the records, and reopens a decision when its signal shows. |
| `craft:reviewer` | Agent | Says whether each pick in a lesson page, a map or a guide holds, and checks it against its sources, before you see it. No shell or editing tools. |
| Session note | Hook | At session start, after `/clear` and after compaction: `using-craft`, then the record titles. |

[SECURITY.md](SECURITY.md) says what the hook and the script read, what they strip, and what leaves your machine.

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

Your intents, specs and decision records stay in the repository.

## Requirements

macOS or Linux, with `sh`, `find`, `awk`, `sed` and `git`. Measuring delivery needs the GitHub CLI (`gh`), signed in.
Windows isn't tested.

## Development

```bash
sh tests/session_start_test.sh
```

```bash
sh tests/bottleneck_test.sh
```

```bash
sh tests/guides_test.sh
```

Before a release, [REVIEWING.md](REVIEWING.md) says how it's reviewed.

Which skill a prompt loads:

```bash
claude plugin eval . --ablation none --runs 1 --trust-plugin --tag routing
```

Behaviour, with and without Craft. A case with a `fixture.sh` starts from the files it writes: a small Rails app, or
for `map-from-intent`, an accepted intent:

```bash
claude plugin eval . --runs 3 --trust-plugin --scaffold --allow-tools Write Edit --tag promise
```

With web access, that a pick is checked against current docs and the lesson goes to `craft:reviewer`. The last grant
lets the lesson page be written outside the repository, at the macOS temp path:

```bash
claude plugin eval . --ablation none --runs 3 --trust-plugin --scaffold --tag web --allow-tools Write Edit WebFetch WebSearch "Edit(//private/tmp/**)"
```

The evals run real Claude sessions on your account.

## License

MIT
