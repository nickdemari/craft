---
type: regex
target: { source: file, path: app/controllers/checkouts_controller.rb }
pattern: "deliver_later|perform_later|perform_async"
match: not_contains
---
