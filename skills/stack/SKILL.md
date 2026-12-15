---
name: stack
description: Choose and learn a software stack one decision at a time, and save it as decision records (ADRs) in a GitHub repo of its own. Use when the user is starting a new app, game, site or service, asks what stack, framework, database or hosting a new project should use, or wants to plan its architecture. Also use when they answer a lesson this skill showed. Not for adding a feature to an app whose stack is already chosen.
---

Help the user pick a stack and understand it well enough to explain it to someone else. Teach one big choice at a time, let
them choose, and save each choice as a decision record. Don't write any of the app.

## 1. Start

- If you don't know what they're building, who uses it and where, ask. One message, three questions at most.
- If the project already has code on a chosen stack, this is for new stacks: use `craft:decide` for a new choice in it, or
  `craft:adopt` to record the choices it has made.
- Look for a lesson already under way: a folder beside the project named `*-stack-draft`. If there is one, its README says
  which choices are made. Carry on from the next one.
- Look for a stack they already have: `gh repo list --topic craft-stack --limit 50 --json name,description,visibility,url`.
  If one could fit, say which and why in a line or two, and offer it before any lesson. See "Using a stack again".

## 2. Draw the map

Work out the layers this project needs. Take them from what it does: a game, an AI tool and a booking app don't have the
same ones. Sort the choices:

- **Big:** expensive to undo later, or the other choices depend on it. Five to eight of these, in the order they depend on
  each other. Each gets a lesson.
- **Small:** easy to change later. Pick these yourself, and list them in the README with a few words of reason.
- **Not the stack:** choices that belong to this one app, such as "customers don't need accounts". Keep them out of the
  records. Ask about one only when a big choice turns on it.

## 3. Teach one choice

Make the page at the end of this file, and publish it as an artifact. Use one artifact for the whole stack and update it
for each lesson, so the link stays the same. Where artifacts aren't available, create the draft folder from step 4 (with
`git init`), write `lesson.html` there with a doctype, `<meta charset="utf-8">`, a viewport tag and no body margin, and
open it for them if you can. Add it to that folder's `.git/info/exclude`: it talks about their project, so it never goes
in the repo.

Keep the layout and style sheet. Replace every word and the map. The page has:

- **The map.** Made choices are solid and say what was chosen. The present one is yellow. The rest are outlined and say the
  question. The first page also lists the small choices you made, so they can object.
- **The moment.** Where this choice shows itself in their project: something that happens to a real user, in a sentence or
  two. Not a definition.
- **Two or three options,** each drawn going through that same moment, so the difference can be seen. Two lines of words at
  most. Mark your pick. With three, use `<div class="race three">`.
- **What you give up** with your pick. There is always something.
- **What would change the pick:** the fact about their project that would flip it.
- **Sources:** links to the docs you checked.

Be right before being clear:

- Check every claim that decides the choice against the current official docs, in this session, and link them. Don't
  teach from memory. If you couldn't reach the docs, say so on the page, where the links would be.
- Show each option at its best. If an option can do the thing with a little work, say it can, and what the work is.
- The moment has to separate the options. Cover their names: if two of them show the same thing happening, the picture
  teaches nothing. Use the moment where they part ways, such as the wifi dropping or two people acting at once. If there
  isn't one, it's a small choice.
- Never invent a number. Prices and limits need a link and the date you checked.

Then send two or three lines: the link, the question, and how to answer (the option's name, or what they'd change). Stop
there. One lesson per message.

## 4. Save the choice

When they choose, write the record and go straight to the next lesson. If they ask something instead, answer it. If they pick something other than your pick, record theirs. Write down a reason only if they gave one.

Records live in a folder beside the project, never inside it: `../<short-name>-stack-draft/`. Run `git init` there the first
time, and commit each record there as it's made: these commits are the draft's, not the app's. Nothing goes to GitHub yet.

`decisions/0003-data-in-postgres.md`:

```markdown
# 0003. Data lives in Postgres

- Status: Accepted
- Date: 2026-01-31

## Context

The problem this settles, and what has to be true. Written so it makes sense without knowing the app.

## Decision

What was chosen, in a sentence or two, and why.

## Options considered

- **Postgres (chosen).** How it handles the problem.
- **Firestore.** How it handles the problem, at its best.

## Consequences

What this makes easy, and what we give up.

## What would change this

## Sources

- [Page title](https://…), checked 2026-01-31
```

- `Accepted` only when the user chose it. A small choice you made for them isn't a record; it goes in the README.
- "Use Flutter" is a choice: record it. "I know Flutter" is a reason for your pick, not a choice: still ask, even if the
  lesson is short.
- No client names, people, prices of theirs, addresses or keys. Say "two bookings overlap", not "two customers at Sam's".
- Never rewrite a record after the stack is on GitHub. A changed mind gets a new one, and the old one becomes
  `Superseded by 0009`.
- If a later choice breaks an earlier one, say so and reopen the earlier one before going on.
- If the choices made so far turn a big one on the map into a small one, pick it, tell them why it no longer needs a lesson,
  and let them object.

`README.md` holds the map and is kept current after every choice: one sentence on what this stack is good for, a Mermaid
`flowchart` of how the layers connect, a table of layers with the choice and a link to its record (or "Next" and "Later"), a
short paragraph on how the pieces fit, and the small choices.

## 5. Give the stack its repo

After the last choice:

1. Suggest a name that says what the stack is, not what the app is: `web-postgres-stack`, not `barber-app`. Check that it's
   free: `gh repo view <name>` should fail.
2. Read every file again as a stranger would. Take out anything about the app, its client or its people.
3. Show the account it will be created under (`gh api user --jq .login`), the name, and the list of files. Ask:
   **private or public?** Don't suggest that one is already chosen, and don't create anything until they answer. If they say
   public, anyone can read it: first show them the full text that will be published, and the name and email from
   `git log` that the commits will carry, and wait for a yes.
4. Rename the folder to the stack's name, then run, with the one they chose spelled out:
   `gh repo create <name> --private --source=<folder> --push --description "<what it's good for>"`
   `gh repo edit <owner>/<name> --add-topic craft-stack`
5. Check it's there with `gh repo view <owner>/<name> --json url,visibility`, then give them the link. If it isn't, say so.

If `gh` is missing or signed out, the records are still safe in the folder. Give them the command to sign in, and finish
when they're back.

## 6. Link the app

Add a short "Stack" section to the app's `CLAUDE.md`, or `AGENTS.md` if that's what it uses: the repo's link and a line per
choice. Make the file if the project has neither.

The stack's README can list the apps that use it. In a public repo, that shows the app's name to everyone, so ask first.

Then stop. Say the stack is ready, and that building starts whenever they like.

## Using a stack again

Read the stack's records. Show the map with every choice made, and go over only the ones the new app puts in doubt, as
lessons. If they keep the stack, link the app and stop. If any choice has to differ, it's a different stack: copy the
records into a new draft folder, change those, and give it a repo of its own. Leave the first one alone.

## The lesson page

```html
<title>Booking app stack</title>
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#1a1a19);--ink:light-dark(#111,#f2f2ee);--soft:light-dark(#555551,#b4b4ad);--plane:light-dark(#e9e9e5,#2a2a28);--line:light-dark(#c4c4be,#4a4a46);--hit:#ffe600;--on:#111}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{background:var(--bg);color:var(--ink);font:16px/1.5 "Hanken Grotesk",system-ui,sans-serif;overflow-x:clip}
.band{padding-block:clamp(24px,3.5vw,48px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
.in{max-width:1080px;margin:auto}
h1,h2,h3,p,ul,ol{margin:0;padding:0}
h1{font-size:clamp(32px,4.6vw,50px);font-weight:500;line-height:1.05;letter-spacing:-.02em;max-width:20ch;text-wrap:balance}
h2{font-size:24px;font-weight:500;line-height:1.15;letter-spacing:-.01em;margin-bottom:18px;text-wrap:balance}
.lede{font-size:17px;margin-top:14px;max-width:60ch;color:var(--soft)}
.plane{background:var(--plane)}
.view{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.2fr);border:1px solid var(--line);background:var(--bg)}
.stack{list-style:none;padding:22px 0 22px 22px;display:grid;gap:6px;grid-auto-rows:minmax(min-content,1fr)}
.stack li{display:grid;align-content:center;border:1px solid var(--line);padding:11px 14px;margin-right:22px;font-size:15px;line-height:1.3}
.stack b{display:block;font-size:14px;font-weight:500;color:var(--soft)}
.stack .set{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.stack .set b{color:inherit;opacity:.72}
.stack .now{background:var(--hit);color:var(--on);border-color:var(--hit);margin-right:0;padding-block:18px;font-weight:700;font-size:17px}
.stack .now b{color:var(--on)}
.lesson{border-left:6px solid var(--hit);padding:22px 24px}
.lesson h2{font-size:22px;font-weight:700;line-height:1.2;letter-spacing:0;margin:0}
.ask{font-size:17px;margin:8px 0 18px;max-width:46ch}
.race{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.race>div{border:1px solid var(--line);padding:14px}
.race.three{grid-template-columns:minmax(0,1fr)}
.race.three>div{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:0 18px;align-items:start}
.race.three h3{grid-column:1/-1}
.race.three .tap{margin:0}
.race .best{border:2px solid var(--ink)}
.race h3{font-size:16px;font-weight:700;margin-bottom:10px}
.tap{display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 10px;font-size:14px;align-items:center;margin-bottom:10px}
.tap i{font-style:normal;background:var(--plane);padding:3px 8px;white-space:nowrap}
.tap strong{font-weight:700}
.race p{font-size:15px}
.trade{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:16px;font-size:15px}
.trade b{display:block}
.from{font-size:14px;color:var(--soft);margin-top:16px;padding-top:12px;border-top:1px solid var(--line)}
.from a{color:inherit}
.keys{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px;margin-top:20px;font-size:15px}
.keys b{display:block;font-weight:700}
.tag{font-size:14px;font-weight:700;background:var(--hit);color:var(--on);padding:2px 8px;margin-left:8px;white-space:nowrap}
.small{max-width:65ch}
.end{font-size:20px;font-weight:500;margin-top:24px}
@media(max-width:760px){.view,.keys{grid-template-columns:minmax(0,1fr)}.keys{gap:12px}.stack{padding:16px}.stack li{margin-right:0}.lesson{border-left:0;border-top:6px solid var(--hit);padding:18px 16px}}
@media(max-width:440px){.race,.race.three>div,.trade{grid-template-columns:minmax(0,1fr)}}
</style>
<section class="band"><div class="in">
<h1>The stack for your booking app</h1>
<p class="lede">Choice 3 of 6.</p>
</div></section>
<section class="band plane"><div class="in">
<div class="view">
<ol class="stack">
<li class="set"><b>Screens</b>One web app that works on phones</li>
<li class="set"><b>Rules</b>A small server decides what’s allowed</li>
<li class="now"><b>Data</b>Where does the data live?</li>
<li><b>Sign-in</b>Who handles logins?</li>
<li><b>Payments</b>Who takes the cards?</li>
<li><b>Hosting</b>Where does it run?</li>
</ol>
<div class="lesson">
<h2>Where does the data live?</h2>
<p class="ask">A 45-minute cut starts at 10:00. Someone else picks 10:30. What stops them?</p>
<div class="race">
<div class="best"><h3>Postgres<span class="tag">My pick</span></h3><div class="tap"><i>10:00 to 10:45</i><strong>Saved</strong><i>10:30 to 11:00</i><strong>The database refuses it</strong></div><p>You write the rule once, in the table. Every booking has to pass it.</p></div>
<div><h3>Firestore</h3><div class="tap"><i>10:00 to 10:45</i><strong>Saved</strong><i>10:30 to 11:00</i><strong>Your code refuses it</strong></div><p>You write the check yourself and run it in a transaction, everywhere that books.</p></div>
</div>
<div class="trade"><p><b>What you give up</b>Firestore updates every screen live. With Postgres, you add that yourself.</p><p><b>What would change my pick</b>The day’s bookings must stay readable with no signal. Firestore can keep a copy on the device.</p></div>
<p class="from">Checked: <a href="https://www.postgresql.org/docs/current/rangetypes.html#RANGETYPES-CONSTRAINT">Postgres, constraints on ranges</a>, <a href="https://firebase.google.com/docs/firestore/manage-data/transactions">Firestore, transactions</a>, <a href="https://firebase.google.com/docs/firestore/manage-data/enable-offline">Firestore, offline</a></p>
</div>
</div>
<div class="keys"><p><b>Solid layers</b>Decided and saved</p><p><b>Yellow</b>The choice you’re making now</p><p><b>Outlined layers</b>Still to come</p></div>
</div></section>
<section class="band"><div class="in">
<div class="small"><h2>Small choices I made for you</h2><p>TypeScript, because the server and the screens can share it. Prettier for formatting. Say so if you’d change one.</p></div>
<p class="end">Reply “Postgres”, “Firestore”, or ask me anything about it.</p>
</div></section>
```
