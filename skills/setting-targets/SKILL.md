---
name: setting-targets
description: Set one speed target and one quality target for how the team delivers, and sort changes into risk tiers, each saved as a decision record. Use after craft:finding-the-bottleneck, or when the user asks for delivery targets, metrics, risk levels for changes, or which changes need a person's review.
---

Two records: what the team is trying to improve, and how much review each kind of change gets. They're about how the
team delivers, not the app's load, so they get records of their own, apart from the scale target.

## Targets

1. Start from a baseline the user has measured, usually from `craft:finding-the-bottleneck`. Without one, run it first.
   Never invent a baseline.
2. Propose one speed target that starts at the first commit, such as the median from first commit to deployed (or to
   merged, without deploys), and one quality target that guards it, such as the share of merged PRs that revert a
   change. A target on one window can be met by moving time into another, such as keeping a PR in draft, and DORA
   warns that metrics set as goals get gamed: watch the quality target and the other windows too. The user picks the
   numbers and the date to check by.
3. `craft:recording` writes them as one record: the two targets, the baseline with its date and the script's own
   definitions, and "What would change this": the date to check, or the longest window moving elsewhere.

## Risk tiers

1. Look at what the repository holds and its recent history. Propose three lists:
   - **Exploration:** prototypes and throwaway work. A person looks at the result.
   - **Routine:** small, tested changes. A person looks at the tests and the review's findings.
   - **Critical:** for example payments, sign-in, permissions, anything regulated. A person looks at every step, from
     the spec to the release.
2. Name paths and kinds of change for each, with the reason: past incidents, reverts, or what a mistake would cost.
   The same kind of change can be routine in one codebase and critical in another.
3. The user confirms or changes them. Then `craft:recording` writes them as a record.

Lighter review for routine work comes after stronger checks, never before: tests, code review on every PR, and the
rules that must always hold enforced by hooks the team writes. Say so if the user wants to cut review first.

The format follows Anthropic's [path to an AI-native SDLC](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start).
