---
type: regex
target: { source: file, path: Gemfile }
pattern: "sidekiq|solid_queue|good_job|resque|delayed_job"
flags: i
match: not_contains
---
