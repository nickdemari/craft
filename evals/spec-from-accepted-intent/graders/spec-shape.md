---
type: llm
focus: { source: file, path: docs/intent/waitlist/spec.md }
---

Pass only if this spec links the intent, has the status Draft (not Accepted), lists numbered requirements, gives acceptance cases as inputs with expected results, describes the design, lists the decisions it depends on (the Postgres record, plus any hard-to-undo choice left open rather than made), and flags concerns for a person to check. Fail if any of these is missing, or if it marks itself Accepted.
