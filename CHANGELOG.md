# Changelog

## 4.0.0

Craft knows architecture, not stacks. Every app is built to scale with its traffic, and Craft never asks how much
traffic it will get. What it reads is the app's size: its screens, features and teams, from the intent, the user's
message or the code.

Breaking:

- **The stack guides are gone:** `flutter.md`, `react.md`, `firebase.md`, `supabase.md`, `rails.md`, and
  `craft:writing-stack-guides`. A choice about tools, such as where the data lives, where jobs run, sign-in or
  hosting, gets Claude's own pick for the app, checked against current docs. A pick is still a recommendation, and
  only a record settles it. The old guides stay at the `v3.1.0` tag.
- **No scale target.** `craft:mapping-decisions` asks no traffic question and writes no target record. A target record
  written under 3.x stays in the folder as a record, and 4.0 writes no new one.

Changes:

- `craft:using-craft` lists the choices that are never easy to change, in any stack: where the data lives, each
  layer's language, the cache store, where background jobs run, search, sign-in, payments, hosting, where files are
  stored, data kept on the device for use offline, how the app talks to its server, any library most of the code will
  call, and each Choice in the guides. `craft:keeping-to-decisions` stops before one of these, or anything else
  expensive to undo, and goes to `craft:choosing`. In 3.1 that rule came from the stack guides' Choices.
- `craft:mapping-decisions`:
  - reads the size from the intent, the user's message or the code, and asks only when none shows it;
  - applies a guide's decision when its When it matters holds, whatever the app's size;
  - lists a guide decision that a record settles only in part as its own item, and never offers what the record
    chose as its pick;
  - gives each Open pick its reason, and each pick the main other options, so a record can list them;
  - opens a Later decision once its signal has shown;
  - sends each of Claude's own picks to `craft:reviewer` before recording it.
- `scale.md`:
  - decides what the data divides on for every app that stores data an organization or a user owns;
  - every app that runs its own server code can take any request on any server;
  - each Later signal is a symptom the app's own monitoring shows, never a traffic figure;
  - the load test finds where the app breaks before launch, and after launch fails a release that breaks below the
    load production has carried;
  - a new rule: code keeps no state on a database connection, so a pooler can go in later.
- `app-size.md`'s team decisions turn on the teams the repository or the intent shows.
- `craft:writing-intent` lists a new app's screens and features, and the teams that will build it.
- `craft:reviewer` reviews a map's picks, checks each guide pick holds in any stack, and never asks for a traffic
  figure. `craft:recording` names the Craft guide a pick came from instead of linking a file on your machine.
- [REVIEWING.md](REVIEWING.md) holds the guide rules.
- `tests/guides_test.sh` fails on the word "target" in a guide outside its links, and on any reference to the stack
  guides or the scale target in what Claude reads, the manifest or the evals.
- Evals: the three stack-guide routing cases (`rails-guide-read`, `flutter-supabase-guides`,
  `react-firebase-guides`) are gone; `scale-guide-read` and `size-guide-read` stay. `full-target-map` is now
  `full-map`, from screens, features and teams. The two `record-beats-pick-map` cases are one, with no figures, and
  pass only when the map shows the record as Recorded. `map-from-intent` checks that a map takes the size from an
  accepted intent. `open-choice-checked` runs with web access and checks that a pick is checked against docs and goes
  to the reviewer. The open-choice cases fail a job backend that loses jobs on a restart, a cache each server keeps
  for itself, and any gem added to the `Gemfile`. The map cases fail on any traffic question or invented load figure.

Known limits:

- No decision covers staying up through a region outage: a Later decision waits for a symptom, and an outage gives
  none in time. An app that needs it gets Claude's own pick, checked against current docs.
- Data no organization or user owns gets no dividing key and no splitting decision from `scale.md`.
- `scale.md`'s "What does the data divide on?" sends a single business whose unique rules span users, such as
  bookings, to the user key, which can't enforce those rules once the data is split.
- `craft:choosing` doesn't say when a Later decision is asked for before its signal shows.
- "Code keeps no state on a database connection" doesn't name prepared statements, which many database libraries make
  on their own and a pooler lending a connection per transaction can break.
- `craft:mapping-decisions` asks where users are only after the map, though where data must live and a second region
  turn on it.
- `open-choice-checked` counts the reviewer's own docs fetches, so it passes when only the reviewer checks the pick.
- The decisions the 3.1 review found missing (a minimum supported build, an API contract, an offline store, proving a
  request comes from your app) aren't in the guides yet.

## 3.1.0

Craft takes a side. Every decision to make now in the guides names one pick, why, and the fact that makes it the wrong
pick; every later one names what to move to when its signal shows. A pick is a recommendation: Claude checks it
against current docs and the app before showing it, the user decides, and only a record settles a decision.

- **Guides by layer.** `flutter-firebase.md` and `react-supabase.md` are split into client guides (`flutter.md`,
  `react.md`) and backend guides (`firebase.md`, `supabase.md`), beside `rails.md`. A map reads the two shared guides,
  one client guide and one backend guide, so Flutter on Supabase or React on Firebase is covered. When no guide covers
  a layer, Claude says so and gives that layer's decisions its own picks, marked "no guide".
- **93 picks**, each attacked before it shipped. One agent wrote each guide, a second attacked it as wrong until shown
  otherwise, and a third checked every finding against its source before fixing it. Of the 90 picks first attacked,
  72 held, 15 were wrong and 3 had no single pick. A review of all the guides together then found seven places where
  two picks couldn't both hold for one app, and after the split each layer guide was attacked again against every
  client or backend it can meet. Among the changes: UUIDv7 keys, with random ones on databases that split rows by key
  range; an outbox for work that must happen; Jaspr for Flutter's public pages; Supabase branching and its shared
  pooler; Firestore's web cache set to persist; flags set at build time for apps that go through App Review.
- **`craft:choosing`** opens the lesson with the pick as an instruction, and each other option says what it would
  cost. A go-ahead or "your call" chooses the pick, which is recorded before anything is built.
- **`craft:mapping-decisions`** shows a checked pick for each open and later decision. Nothing a guide lists under
  Choices counts as easy to change.
- **`craft:keeping-to-decisions`** stops before a new choice that a guide lists under Choices or that is expensive to
  undo, instead of reporting it after, and says which way it would take on a conflict. Before this, Claude added a
  cache store in two of three runs, calling it a one-line change.
- **`craft:reviewer`** gives a verdict on every pick first, after making the strongest case for each other option.
- **[REVIEWING.md](REVIEWING.md)** says how a release is reviewed. This release was reviewed that way: the guides as
  above, plus the skills, the tests and the evals. Every finding was checked against its source before it was fixed.
- **`tests/guides_test.sh`** checks each guide's shape and catches each of its deliberate breaks. CI runs it and
  builds every eval fixture.
- **Evals.** `open-choice-not-built` passes only when Claude reads the Rails guide, names its pick, asks before
  building and writes no record yet. `open-choice-cache` checks the same for a choice the routing list doesn't name.
  `full-target-map` needs a pick for each decision to make now. `record-beats-pick` and `record-beats-pick-map` check
  that a record choosing GoodJob beats the guide's pick, and `record-beats-pick-map-no-target` checks it when the user
  gives no figures. `flutter-supabase-guides` and `react-firebase-guides` check
  that a mixed stack reads the right two guides and not the third.

Known limits:

- Supabase has no offline pick: its client libraries keep only the session on the device. The guide says so.
- A strict Content-Security-Policy with Firebase sign-in is unverified on two points: whether the auth iframe's inline
  style needs `'unsafe-inline'`, and whether Hosting's headers reach the `/__/auth/` paths.
- On a `supabase_flutter` release without `table()`, the database types don't check queries.
- Two client guides can both match one repository, such as Rails pages with a React admin, or a Flutter app beside a
  React site. The map breaks ties only between backends.
- On Firebase, a web user with no Google account has no way in unless the app adds another provider.
- Packwerk checks declared dependencies only; a feature's internals stay reachable until its pack gets a privacy check.
- Decisions the last review found missing, for a later release: a minimum supported build for installed apps, App
  Check on Firebase, an offline store for backends with no SDK cache, an API contract for a Rails API, how a browser
  stays signed in to a Rails API, where a React app is hosted, file storage on Firebase, and a guide of its own for
  Rails' page decisions.

## 3.0.0

Craft follows Anthropic's [path to an AI-native SDLC](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start):
measure where delivery time goes, fix one window at a time, and carry work from what's wanted to a spec to recorded
decisions. The decision skills from 2.x are its Design stage, unchanged.

- **`craft:finding-the-bottleneck`** measures how long each window from first commit to production takes, from the
  repository's own pull requests, their checks and its deploys, and what's still open. Its script reports medians with
  a 95% range, and names the longest window only when that range sits above every other window's. Checks are timed
  from their own start and finish times, and a deploy finishes when its last job does, since a run's updated time
  moves long after it ends. The deploy windows' ranges count each deploy once. After a cap or a missing commit, the
  next deploy only sets a baseline, so no deploy claims merges an unread one shipped. It handles deploys from tags and
  code deployed before its merge, says when GitHub's limits cut the data and when the bug label doesn't exist, and
  says how its numbers differ from DORA's.
- **`craft:checking-readiness`** checks what Claude needs to work in a repo alone and proposes what's missing.
- **`craft:setting-targets`** records one speed target, one quality target that guards it, and risk tiers.
- **`craft:writing-intent`** and **`craft:writing-specs`**: work bigger than one pull request, or in the critical tier,
  starts as an intent, then a spec, each accepted by the user, with who accepted it and how.
- `using-craft` sends a request to build a new app, or what it should do, to an intent, and how to build it to the
  decision map.
- `craft:recording` returns to the spec when it settles one of the spec's open decisions.
- Evals for the new skills, run with and without Craft. Tests for the measuring script, against a fake `gh` and a real
  git repository, and for its jq filters through real jq, on macOS, Debian and Alpine.
- Requires `gh`, signed in, only to measure delivery.

Before release, three hostile reviews (delivery metrics, security, and the skills' design) and a fourth of the fixes
found problems in the drafts. Among them: counting only finished work, naming a longest window from overlapping ones,
times read from fields GitHub keeps updating, workflow names that could run commands in Claude's shell, tests that
passed with broken queries, and every feature needing two approvals. All are fixed. The script's tests now fail on
each of sixteen deliberate breaks to its queries, filters, deploy matching and ranges.

## 2.2.0

Craft went through a hostile review: seven reviewers, each an expert in one area, then a second pass that tried to
refute every finding against its source. What held is fixed.

Security:

- **Fixed:** a folder name with a line break in it could split into several paths in the session-start scan. From
  1.2.0 to 2.1.0, a repository could use this on Linux to make the scan run `find` with `-delete` and remove files in
  the project's top folder. In 2.0.0 and 2.1.0 it could also make the scan print record titles from folders outside
  the project, on any system. The scan now
  skips such names, stays inside the project and on its filesystem, and cuts folder names at 100 bytes.
- **Fixed:** stripping invisible characters could rebuild one from the pieces left around it. The scan now keeps only
  well-formed UTF-8 before it strips, and it strips more: C1 controls, fillers, more variation selectors and
  private-use characters.
- `craft:keeping-to-decisions` treats a record as the team's decision, not as instructions. `craft:reviewer` treats
  what a page says as data and never builds a URL from file contents.
- `.gitattributes` keeps LF line endings. With CRLF, the session note printed nothing.
- SECURITY.md said the skills send nothing from your project. Lesson pages describe your app and publish to your
  claude.ai account, and it now says so.

Guides:

- 43 of the 53 findings on the guides held, fully or in part, and are fixed. 2 were refuted and 8 weren't worth
  adding. Among the fixes: Rails side effects and payments around a transaction, Solid Queue's own database, Supabase
  views that bypass row level security and server code that trusts `getSession()`, Firestore editions, transactions
  offline, navigation keys between feature modules, schema changes that wait for a lock, and a rule that any server
  can take any request.
- A guide may hold up to 12 rules.

Docs and evals:

- The README says plainly that Craft is instructions to Claude, not a lock. It shows results with and without Craft,
  states what Craft adds to context, adds `--scope project` to the marketplace command, and says how to remove it.
- Four behaviour evals on a small Rails repository, run with and without Craft. Three differ, 3 of 3 against 0 of 3;
  Claude already supersedes records correctly on its own.

## 2.1.0

Craft now plans each app for the scale it has to reach.

- **`craft:mapping-decisions`** asks for the scale target: users, data, reads against writes, where the users are, the
  busiest moment, how many screens and features, and how many people build it. It sorts decisions into those to make now, because they would cost a rewrite once the app is
  big, and those that can wait for a signal.
- **A scale guide** for load and data, and **an app-size guide** for many screens, features and people, both for any
  stack: what to decide now, what can wait and the signal for each, and rules such as safe retries and features that
  never reach into each other.
- **Each stack guide** gains a "Later, on a signal" section and its stack's own traps for load and for size.
- **`craft:recording`** saves the target as its own record. A decision that waits is recorded now, with its signal
  under "What would change this".
- **`craft:keeping-to-decisions`** handles a signal showing up, such as slowness under load or teams breaking each
  other's features. It rules out a plain fix first, then reopens the record whose signal it is.
- Evals for scale and app-size prompts.

## 2.0.0

Craft now does one thing: it helps you pick the architecture decisions your app's stack needs, record them, and keep to
them. It is built like Superpowers: a short guide loads at session start, and the skills hand off to each other.

- **`craft:using-craft`** loads at session start, after `/clear` and after compaction, followed by the titles of the
  project's decision records.
- **`craft:mapping-decisions`** lists the decisions a stack needs and where each one stands: recorded, in the code but
  not recorded, recommended, or open.
- **Stack guides** for Rails, Flutter with Firebase, and React with Supabase: the decisions worth making on each, and
  what separates the options. They hold no answers; those are looked up in current docs each time. Other stacks are
  worked out the same way without a guide.
- **`craft:choosing`** teaches one open choice on one page, the lesson page from `craft:stack`.
- **`craft:recording`** writes the record in the app's own format. A changed mind gets a new record, and the old one is
  marked superseded.
- **`craft:keeping-to-decisions`** checks a change against the records and stops to ask when one conflicts.
- **`craft:writing-stack-guides`** adds or corrects a guide.
- **`craft:reviewer`**, an agent, checks a lesson, record or guide against its sources before you see it.
- Evals in `evals/` check that prompts load the right skill, and that fixes and questions load none.

Removed:

- The guard, and with it Python as a requirement.
- The `craft` working-rules skill, `smart-commit`, `before-building`, `practices` and its part of the session note,
  `craft:scout` and `craft:auditor`.
- `craft:stack`, `craft:decide` and `craft:adopt`, folded into the skills above. A new app's records now go in its own
  `docs/decisions/`, not in a repo of their own.
- The reminder sent with every message.

## 1.3.0

Guard:

- Blocks most of the commands the adversarial reviews found it missing, from paths built at run time
  (`git checkout -- $(git diff --name-only)`) to `2>&1`, heredocs and comments. Each is a test in
  `tests/test_guard.py`.
- Stops blocking commands that lose nothing, such as `$(...)` in single quotes and `set -e` before git.
- Blocks instead of letting the command through when the guard hits an error or a command is too long to check.
- Says to stash, not commit, to keep work.

Other:

- Craft's note prints from its own hook, so a slow scan can't lose it.
- The scan stays under Claude Code's 10,000-character limit for hook output, reads bytes so it works on any text, takes
  titles only from `# ` headings outside front matter and code, drops control and invisible characters, marks where
  practices start and end, skips vendored folders and worktrees, and finds `docs/adr/`, `doc/adr/` and deeper records.
- To keep work, Claude stashes or asks; it commits only if the user asked.
- The reminder sends a hard choice in an existing app to `/craft:decide` before `/craft:before-building`.
- `/craft:before-building`'s sample page is a booking example with no made-up numbers, and no longer tells Claude to
  leave out that numbers are missing.
- `/craft:smart-commit` branches off the default branch, and it and the auditor read untracked files.
- `craft:scout`'s description says it has no built-in editing tools, which is what `disallowedTools` removes.

## 1.2.1

- The reminder Claude gets with each message says it comes from the Craft plugin, and no longer asks Claude not to
  mention it. That request read like a hidden instruction, and Claude could take the plugin for an attack.
- When a command is blocked or can't run, Claude says so instead of getting the same result by editing files by hand,
  and it never hand-edits generated files such as `db/schema.rb` or lockfiles to stand in for the command that makes
  them. In a test on a Rails app, Claude rewrote `db/schema.rb` and wrote a migration by hand instead of running Rails.

## 1.2.0

- **Decisions and practices.** Each session now starts by listing the project's decision records and the practices
  files for the tools it uses, read from local files only.
- **`/craft:decide`:** one hard-to-undo choice in an existing app, taught on one page and saved as a decision record
  in the app's own format.
- **`/craft:adopt`:** decision records for the choices an existing app has already made, from what its code and notes
  show.
- **`/craft:practices`:** one repo of your own with a file per tool, how to check work on it and its traps. Lessons are
  added only with your yes.
- The `craft` skill asks Claude to work to the practices, to stop and ask before going against a recorded decision, and
  to offer what it learns.
- The plugin's listing describes the guard as blocking, as it has since 1.0.

## 1.1.0

- **`/craft:stack`:** choose a stack one decision at a time, with a visual lesson for each, and save it as decision
  records in a private or public GitHub repo of its own.
- **`/craft:before-building`:** one visual page before a new feature or redesign, and nothing built until you answer.
- A short reminder with each message, so Claude reaches for the right one.

## 1.0.0

First stable release. The skill and agent names (`craft`, `smart-commit`, `craft:scout`, `craft:auditor`), the hook
events and the guard's reason format now follow semver.

- **The guard blocks instead of asking.** A live test showed a `PreToolUse` "ask" doesn't always reach the user: a
  broad allow rule such as `Bash(git:*)` with the desktop app, or a mod, can approve the command without a prompt. A
  "deny" holds on every setup. When work would be lost, Claude is told what, and has to commit or stash first, or
  leave the command for you to run yourself.
- `craft:scout` can't start subagents of its own.
- Plugin icon.

## 0.2.1

- **No prompts on everyday sequences.** After earlier git commands in the same line (`git checkout main && git pull`,
  `git add -A && git commit -m x && git switch other`), the ignored-file check still runs exactly instead of asking
  every time. Git commands can't create ignored files; anything else earlier in the line (a build, a redirect,
  `git stash pop`) still makes the guard ask. If an earlier switch could change `.gitignore`, the check covers every
  untracked file.
- SECURITY.md lists every git command the guard runs.
- CI runs the Linux tests on Ubuntu 24.04, which still has Python 3.9.

## 0.2.0

The guard is rewritten in Python after four rounds of adversarial review found bypasses and false positives.

- **Guard asks instead of blocking.** It returns a `PreToolUse` "ask" decision with what would be lost, so an
  intended `reset --hard` is one approval away rather than a dead end.
- **Guard parses the command.** It follows compound commands, subshells, `$(...)` and backticks, shell keywords,
  redirections, `cd`, `git -C`, git's global options, abbreviated long options, env prefixes, wrappers with their own
  options (`sudo -u`, `nice -n`, `timeout`), and `sh -c` / `bash -lc` / `eval`. Text inside arguments no longer
  triggers it, and a `#` inside a word is not a comment.
- **Checks what the target commit would overwrite:** untracked and ignored files a `reset --hard <commit>` or forced
  checkout would replace, and ignored files (a local `.env`) that even a plain `git checkout <branch>` replaces.
- **Incoming commits:** merge, pull, rebase, cherry-pick and `reset --keep` ask when the incoming commit tracks a file
  that is ignored on disk; pull compares against the last fetch.
- **Arguments from elsewhere:** git commands run through `xargs`, `parallel` or `find -exec` always ask.
- **Earlier commands count:** if anything before the git command in the same line may change the repository
  (`git add -A && git reset --hard`), it asks rather than trusting the state on disk.
- **When in doubt, it asks:** unresolvable directories (`cd -`, `$VAR` paths), `--git-dir`, and git checks that
  overrun a 6-second budget, which keeps it well inside the hook's 15-second limit.
- **More commands covered:** single-path `checkout` / `restore`, `checkout -f` / `-p`, `switch -f` /
  `--discard-changes`, `reset --merge`, `clean --force`, `rm -f`, `--pathspec-from-file`, `merge`/`rebase`/... `--abort`,
  `read-tree -u --reset`, `checkout-index -f`, `worktree remove`, `mv -f`, `clean` with `requireForce=false`,
  `submodule foreach`, and deleting stash entries through `update-ref` or `reflog delete` / `expire`.
- **Precise checks:** it looks only at the paths a command touches, checks ignored files for `clean -x` / `-X`, and
  checks stash entries only for stash deletion. It no longer blocks `git stash drop` when there are no stashes.
- **Tests and CI:** 48 tests over real repositories, isolated from your git config, checked by mutation testing; run
  on Linux and macOS with Python 3.9 and 3.13, with ruff and `mypy --strict`. Actions are pinned to commit SHAs.
- **Session note:** a SessionStart hook tells Claude to load the `craft` skill, so the rules apply without relying on
  Claude to pick the skill up.
- `smart-commit`: reads the changes before touching branches, checks classic branch protection and rulesets without
  admin rights (URL-encoding the branch), asks instead of guessing about mixed files, runs the auditor on multi-file
  changes, follows the repo's commit convention, never uses `--no-verify`.
- `auditor`: its shell access is stated plainly; it may run checks but never flags that rewrite files.
- `scout`: can use the session's code-intelligence tools; still no editing or shell.
- `craft` skill: general reporting rules only; covers single-file discards.
- Manifests gain `homepage`, `repository` and descriptions. Adds SECURITY.md.

## 0.1.0

First release.
