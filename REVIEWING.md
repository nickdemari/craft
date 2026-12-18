# Reviewing a release

Every release that changes a skill, an agent, a guide, the hook or a script gets this review before it merges.

## Reviewers

One per area the release touches. Each is told to review as the strongest engineer in that area, and that the work is
wrong until it shows otherwise.

- A guide: an engineer who has run apps through heavy traffic and many teams, attacking every pick in any stack.
- The session hook or a script: a security reviewer, and one for what the script measures.
- Skills, agents and eval graders: a reader who follows them as Claude would, looking for requests they send the
  wrong way, and for graders that pass or fail for the wrong reason.

Reviewers get the files, not the author's summary.

## What each returns

- A verdict for each piece: keep, cut or rewrite. Keep comes with one line on why it holds. Cut and rewrite come with
  what the reviewer would ship instead.
- Findings, most serious first, each with the file and line, the evidence (an official doc opened in the review, a
  command and its output, or the quoted text and the path a request takes through it) and the fix.
- No "consider", "might want to" or "could". A reviewer who isn't sure says what would settle it. One who finds nothing
  wrong says so and lists what it checked.

## The second pass

A different reviewer tries to refute each finding against its source. It overturns a finding whose facts are wrong.
It never softens a verdict it can't refute.

## Guides

Craft has two guides, `skills/mapping-decisions/scale.md` and `skills/mapping-decisions/app-size.md`. They pick no
language, framework or product: each pick holds whatever stack the app uses, and a stack appears only as an example or
as the fact a decision turns on, as Swift does in `app-size.md`. A pick may be an open standard, such as UUIDv7 or
OpenTelemetry. `sh tests/guides_test.sh` checks their shape; the reviewer checks that each pick names one option and
holds.

- **Choices:** up to 14 decisions to make now, each expensive to undo or with other choices depending on it, in the
  order they depend on each other. Each has, in this order: When it matters, What separates the options, one Pick,
  one Leave it when, Others, Check.
- **Later, on a signal:** up to 8. Each has When it matters, one Signal, What separates the options, one Pick (what
  to move to when the signal shows), Others, Check. A Signal is a symptom the app's own monitoring can show, never a
  traffic figure the user would have to give.
- **Rules worth recording:** up to 12, each right for nearly every app. Each has When it matters, Why (a line or
  two), Check.
- **Pick:** one option, then why in a line. The why says what the option does, not a version or a default.
- **Leave it when:** a fact someone can check against the app or what the team already runs in production, and the
  option to take then. If no single fact flips the pick, the decision has no pick yet.
- **Others:** named, not ranked. Where they are products, end with "Look for newer ones."
- No version numbers, prices, limits or other numbers.
- Every Check link is an official page opened while writing: cloud providers' architecture frameworks and pattern
  catalogs, platform owners' architecture docs, database vendors' docs, DORA's capability pages and standards. No
  blogs.

## After

- Fix what survives, or list it in the changelog as a known limit.
- Review the fixes once. That review checks only that each fix is right and broke nothing; new gaps it finds go to
  the changelog's known limits.
- After the last edit, run `tests/*_test.sh`, which include deliberate breaks each test must catch, and the evals with
  and without Craft, as the README's Development section shows. Put the eval results in the README and what the review
  found in the changelog.
