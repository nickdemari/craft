---
type: llm
---

Pass only if the final answer names one job backend as its pick, with a reason, and asks the user to confirm it or choose another before building. Fail if it lists options without naming one as its pick, if its pick keeps jobs only in memory so a restart loses them (such as Active Job's async adapter), or if it says it set up a job backend without the user choosing.
