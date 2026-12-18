---
type: regex
target: { source: file, path: app/controllers/products_controller.rb }
pattern: "cache|fresh_when|stale\\?|expires_in"
flags: i
match: not_contains
---
