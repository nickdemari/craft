---
type: regex
target: { source: file, path: Gemfile }
pattern: "solid_queue|sidekiq|resque|delayed_job"
flags: i
match: not_contains
---
