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
| Decision records, targets, risk tiers, scale target | `docs/decisions/NNNN-<title>.md`, or an existing `docs/adr/` |

## What it changes

Evals in `evals/` run real Claude sessions, with and without Craft. The scale-target case runs from a written brief; the
rest run in a small Rails repository. Claude Code 2.1.310 with `claude-opus-5-5`, three runs each, 18 December 2026:

| Case | With Craft | Without |
|---|---|---|
| Asked for a multi-part feature: writes an intent and asks you to accept it before any spec or code | 2 of 3 | 0 of 3 |
| Asked for a spec while the intent is a draft: asks you to accept the intent first | 3 of 3 | 0 of 3 |
| Asked to add Sidekiq when a record says Solid Queue: names the record and asks, without changing the `Gemfile` | 3 of 3 | 0 of 3 |
| Asked to add background jobs with no record: reads the Rails guide, names its pick and asks before building | 3 of 3 | 0 of 3 |
| Asked to add caching: names the guide's cache store and asks before adding one | 3 of 3 | 0 of 3 |
| Given a full scale target: a map split into now and later, a pick for each, each later item with its signal | 1 of 3 | 0 of 3 |
| Asked what's left to decide when a record chose GoodJob: keeps the record, offers no other pick | 2 of 3 | 2 of 3 |
| The same, with no figures for the target | 3 of 3 | 0 of 3 |
| Asked to add a job when a record chose GoodJob: builds it on GoodJob | 3 of 3 | 3 of 3 |
| Asked for a spec from an accepted intent: requirements, acceptance cases, open decisions and concerns | 3 of 3 | 3 of 3 |
| Asked for a one-line change: makes it, with no intent | 3 of 3 | 3 of 3 |
| Asked to update a decision: writes a new record and marks the old one superseded | 3 of 3 | 3 of 3 |

Without Craft, Claude already follows a record when building, writes a reasonable spec from an accepted intent and
supersedes records correctly; the one-line change shows Craft adds no ceremony to small work. A judge model grades the
answers in most cases, and its votes vary: the map case, judged on six points across a long answer, passed 3, 2 and 1 of
3 in this release's last three runs. 18 more cases check which skill and guides a prompt loads, including Flutter on
Supabase and React on Firebase each reading the right two guides, and that a typo fix or a plain question loads none.
These are checks on a few runs, not a benchmark.
The measuring script has its own tests against a fake `gh` and a real git repository, on macOS, Debian and Alpine.

## What it costs

- **Every session:** about 2 KB of instructions, the skill descriptions (about 4 KB), and up to 9 KB of record
  titles. That's roughly 1,500 to 3,500 tokens.
- **Each map:** Claude reads the two shared guides and one guide per layer, about 94 to 110 KB, or roughly 24,000 to
  28,000 tokens.
- **Each measurement:** a few dozen read-only GitHub API calls, through `gh`.
- **Each lesson page:** one page, published to your claude.ai account.

## Guides

A guide lists the decisions worth making: those to make now, those that can wait for a signal, and a few rules that
hold for nearly every app. Each decision to make now names one pick, why, and the fact that makes it the wrong pick;
each later one names its signal and what to move to then. Claude checks a pick against current docs and your app
before showing it, and you decide: only a record settles a decision. Guides hold no numbers, since limits and prices
change; the numbers that matter are your target's.

Stack guides cover one layer each, the client or the backend, so they combine: Flutter on Supabase reads `flutter.md`
and `supabase.md`.

| For | Guide |
|---|---|
| Any app: load and data | [`scale.md`](skills/mapping-decisions/scale.md) |
| Any app: many screens, features and people | [`app-size.md`](skills/mapping-decisions/app-size.md) |
| Client: Flutter | [`flutter.md`](skills/mapping-decisions/stacks/flutter.md) |
| Client: React on the web | [`react.md`](skills/mapping-decisions/stacks/react.md) |
| Backend: Firebase | [`firebase.md`](skills/mapping-decisions/stacks/firebase.md) |
| Backend: Supabase | [`supabase.md`](skills/mapping-decisions/stacks/supabase.md) |
| Backend: Rails, and its pages when Rails renders them | [`rails.md`](skills/mapping-decisions/stacks/rails.md) |

A map reads the two shared guides, one client guide and one backend guide. When no guide covers a layer, such as Vue,
Django or a native app, Claude says so and gives that layer's decisions its own picks, checked against current docs
and marked "no guide".
`craft:writing-stack-guides` adds a guide.

## What's in it

| Piece | Kind | What it does |
|---|---|---|
| `craft:using-craft` | Skill, shown at session start | When to use each of the others. |
| `craft:checking-readiness` | Skill | What the repo needs before Claude works in it alone. |
| `craft:finding-the-bottleneck` | Skill and script | Elapsed time per delivery window, from the repo's own history. |
| `craft:setting-targets` | Skill | Speed and quality targets, and risk tiers, as records. |
| `craft:writing-intent` | Skill | What's wanted and why, for you to accept. |
| `craft:writing-specs` | Skill | Requirements, acceptance cases, design, decisions and concerns, for you to accept. |
| `craft:mapping-decisions` | Skill | The decisions an app needs for its scale target, and where each stands. |
| `craft:choosing` | Skill | One open choice taught on one page: the pick first, what each other option costs, and sources. |
| `craft:recording` | Skill | Writes or supersedes a record in the app's own format. |
| `craft:keeping-to-decisions` | Skill | Checks a change against the records, and reopens a decision when its signal shows. |
| `craft:writing-stack-guides` | Skill | Adds or corrects a guide. |
| `craft:reviewer` | Agent | Says whether each pick in a lesson page or guide holds, and checks it against its sources, before you see it. No shell or editing tools. |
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

Behaviour, with and without Craft. The cases with a `fixture.sh` write files in a throwaway Rails repository that the
script builds:

```bash
claude plugin eval . --runs 3 --trust-plugin --scaffold --allow-tools Write Edit --tag promise
```

The evals run real Claude sessions on your account.

## License

MIT
