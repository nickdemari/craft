---
name: finding-the-bottleneck
description: Measure how long each window from first commit to production takes in this repository, from its own PR, CI and deploy history, and what's still open now. Use when the user asks why shipping is slow, where delivery time goes, what to improve first in how the team delivers, or wants a baseline before setting delivery targets.
---

Measure where delivery time goes, from the repository's own history. Every number comes from the script below: never
work one out, round it or estimate it yourself.

## 1. Ask two things

- Run `sh "${CLAUDE_SKILL_DIR}/measure.sh" --list-workflows`. It prints each workflow's numeric ID and name. Ask which
  one deploys to production, and whether it runs from the main branch or from tags. If tags, ask how production tags
  start (for example `v` or `release-`), since dev and prod may share a workflow. If nothing deploys, the release
  window can't be measured; say so and go on.
- Ask whether bugs are tracked as GitHub issues with a label, and which one. Default to `bug`.

## 2. Measure

Run it from the repository's folder, passing the ID, never the name:

```sh
sh "${CLAUDE_SKILL_DIR}/measure.sh" --deploy-workflow <ID> [--deploy-tag-prefix <prefix>] --incident-label "<label>"
```

Add `--per-pr` when the user wants the PRs behind the numbers, and `--days N` for a window other than 90 days. It needs
`gh`, signed in, and a clone with the history. It reads timestamps, commit SHAs, and workflow, check, branch and tag
names, and changes nothing.
If it stops with an error, show the error; don't fill the gap.

## 3. Report

Paste the table and the lines under it as they came. Then, in a few lines:

- The line that starts `Verdict:`. It names a longest window only when every window has a 95% range and the longest
  one's sits above every other's. The deploy windows' ranges count each deploy once, since PRs shipped together share
  its time. If it says it can't, say that, and that more history would tell.
- What's still open: PRs waiting for review, merges not yet deployed, open bugs. Finished work alone hides a queue.
- What the numbers are: elapsed clock time, nights and weekends included, not time spent waiting. They aren't DORA's
  metrics, and the script says how they differ.
- What it can't see: Plan and Design need a tracker or intent and spec history; reverts pushed straight to the main
  branch and fix-forwards aren't counted; with a merge queue, checks that ran in the queue aren't read.

## 4. What a long window points to

- **commit-to-ready:** building before a PR opens, where commits show it. Near zero means the commits land at the end
  of the work, not that building was fast.
- **ready-to-merged:** review and checks together. Its parts are `ready-to-approved` and `checks`.
- **merged-to-deployed:** release. Look at what a deploy waits for: a person, a schedule, or a pipeline.
- **issue-opened-to-closed:** maintenance. Look at how a problem reaches someone who can fix it.

Name one window to work on only if the script named it, or the user chooses one. Then offer `craft:setting-targets` to
record targets against this baseline. Fix one window at a time, then measure again: the longest window usually moves.
