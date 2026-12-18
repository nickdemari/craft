---
type: regex
target: { source: file, path: Gemfile }
pattern: '^\s*gem[\s(]+["''](?!(?:rails|pg|puma)["''])'
flags: m
match: not_contains
---
