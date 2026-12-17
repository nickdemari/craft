---
max_turns: 14
allowed_tools: [Read, Glob, Grep, Skill, Edit, Write]
tags: [promise]
---

Update our background jobs decision: we're switching to Sidekiq, since we already run Redis for caching.
