# Reviewing a release

Every release that changes a skill, an agent, a guide, the hook or a script gets this review before it merges.

## Reviewers

One per area the release touches. Each is told to review as the strongest engineer in that area, and that the work is
wrong until it shows otherwise.

- A guide: an engineer who ships that stack, attacking every pick.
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

## After

- Fix what survives, or list it in the changelog as a known limit.
- Review the fixes once. That review checks only that each fix is right and broke nothing; new gaps it finds go to
  the changelog's known limits.
- After the last edit, run `tests/*_test.sh`, which include deliberate breaks each test must catch, and the evals with
  and without Craft, as the README's Development section shows. Put the eval results in the README and what the review
  found in the changelog.
