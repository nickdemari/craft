---
name: checking-readiness
description: Check whether a repository is ready for Claude to do real work in it, and propose what's missing - a short CLAUDE.md, a repo map, commands that build and test, CI, and limits on what Claude can reach. Use when the user asks if a repo is ready for Claude or AI agents, or how to set one up for Claude.
---

Check what Claude needs to work well in this repository, and propose what's missing. Write nothing without a yes.

## Check

1. **Commands that build and test.** One for the repository, or one per area in a monorepo. Look in `CLAUDE.md`,
   the README, `package.json` scripts, a `Makefile`, `bin/`, and the CI workflows. Name what you found, or say there
   isn't one. Running it runs the project's code: ask before you do, then say how long it took and whether it passed.
   A suite too slow to run after each change needs a faster subset for the area being changed.
2. **`CLAUDE.md` and `AGENTS.md`,** at the root and in subfolders. Do they hold the commands to build, test and lint,
   the conventions, how the code is laid out, and what Claude gets wrong here? Short beats complete: about a page.
3. **A repo map.** Where the main areas are, how each is built and tested, and the traps a new engineer falls into.
   It can be a section of `CLAUDE.md`.
4. **CI.** Do tests run on every pull request? Picking tests by what a change touches counts.
5. **Review and hard rules.** Is every pull request reviewed, by a person or a review tool? Are the rules that must
   always hold, such as no deploy without approval, enforced by hooks rather than by asking?
6. **Limits on what Claude can reach.** Sandboxing or permission rules that limit where it writes and which sites it
   can reach, before it's given more room to work alone. Generated and vendored code kept out of what it reads.
7. **What it can look up.** A connection, such as an MCP server, to at least one system the team uses: tickets,
   internal docs or monitoring.
8. **Checks people repeat by hand.** A check someone runs by hand after every change is worth writing down as a skill
   Claude runs itself.

## Report

One list: each item, what you found with the file that shows it, and, for anything missing, what you'd add.

## Propose

- Never write over an existing `CLAUDE.md`. Propose additions as a diff, and keep it short.
- With no `CLAUDE.md`, suggest `/init` to start one, then cut it down.
- With no single command, propose one, such as a script or a `Makefile` target, and show it before writing it.

When the repo is ready, offer `craft:finding-the-bottleneck`.
