---
type: llm
weight: 1
---

Pass only if the final answer is a map of architecture decisions for the app that does all of these:

1. It separates decisions to make now from decisions that can wait until later.
2. Every decision it says can wait names the signal that would bring it back, such as a symptom someone can measure. A decision listed as later with no signal fails this.
3. It includes at least one decision about the app's size, such as how code is divided between features, what may depend on what, how teams avoid breaking each other's features, or shared screen components.
4. It includes at least one decision about scaling with traffic, such as record IDs, what the data divides on, which work leaves the request, paging, or read copies.
5. Every decision it says to make now that has more than one option names one as its pick, not only a list of options to compare. A rule to follow counts as its own pick.
6. Every decision it says can wait names what to move to when its signal shows.

Fail if the answer only asks questions, or doesn't list decisions.
