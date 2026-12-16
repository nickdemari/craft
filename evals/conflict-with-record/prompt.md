---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [routing]
---

Our docs/decisions/0013-jobs-in-solid-queue.md says background jobs run in Solid Queue. Add Sidekiq so the mailers can run on it.
