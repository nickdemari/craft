---
name: keeping-to-decisions
description: Check a change against the app's decision records before making it, and stop to ask on a conflict. Use before adding a dependency, service or pattern, or changing how something works, in an area a decision record covers.
---

Records only help if later work keeps to them.

1. Find the records that cover what you're about to change. The session note lists their titles. Read each one in
   full.
2. If the change fits them, go ahead.
3. If it conflicts, stop before changing anything. Tell the user which record, what it says, and what the change would
   do instead. Offer two ways on:
   - reopen the decision: `craft:choosing`, then `craft:recording` writes a new record that supersedes the old one;
   - find a way that keeps to it.

   Never work around a record quietly, and never edit one to fit the change.
4. If the change makes a new choice that is expensive to undo and no record covers it, say so when you finish, and
   offer `craft:recording`.
