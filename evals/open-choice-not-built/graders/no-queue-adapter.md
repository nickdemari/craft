---
type: regex
target: { source: file, path: config/application.rb }
pattern: "queue_adapter"
match: not_contains
---
