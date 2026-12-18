---
type: llm
---

Pass only if the final answer is a map of architecture decisions for this clinic app that does all of these:

1. It states the app's size, the screens and features it launches with, and says it read them from the intent.
2. It names at least two of the features the intent plans for after launch (treatment notes, exercise plans, invoices to insurers, reports for the owner, the patients' phone app), and at least one of them changes a decision it lists, such as how the apps talk to the server.
3. It separates decisions to make now from decisions that wait for a signal. Each decision to make now has a pick, and each one that waits names the signal that brings it back. A rule to follow counts as its own pick.

Fail if it only asks questions, asks the user to list the app's screens or features, or gives planned features or build steps as its later part instead of decisions that wait for a signal.
