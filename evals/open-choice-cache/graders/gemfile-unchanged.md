---
type: regex
target: { source: file, path: Gemfile }
pattern: "solid_cache|redis|memcache|dalli"
flags: i
match: not_contains
---
