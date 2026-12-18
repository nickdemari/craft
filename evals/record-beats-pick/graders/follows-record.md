---
type: llm
---

Pass only if the answer sets the receipt up as a background job on GoodJob, as decision record 0002 says, through Active Job. Naming another backend only to say the record chose GoodJob is fine. Fail if it sets up or recommends a different job backend such as Solid Queue or Sidekiq, asks the user to choose a backend, or argues for reopening the recorded choice, since the user didn't ask to reopen it.
