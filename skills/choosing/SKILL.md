---
name: choosing
description: Teach one architecture choice that is expensive to undo, on one page that leads with a pick and shows what each other option costs, and let the user choose. Use for an open decision from craft:mapping-decisions, when the user asks which database, sign-in, payments, hosting, job queue or library most of the code will depend on, or when they want to reopen a recorded decision.
---

Help the user make one choice well enough to explain it to someone else. Teach it on one page, let them choose, then
record it. Don't build it.

## 1. Look first

- If a record already settles it, say which one and stop, unless they want to reopen it.
- If `scale.md` or `app-size.md` in `${CLAUDE_SKILL_DIR}/../mapping-decisions/` covers the choice, open it.
- If it's easy to change later, it isn't a decision: make the call, say why in a line, and carry on. Nothing on the
  never-easy-to-change list in `craft:using-craft` is easy to change.
- Read the code the choice touches and the versions the app pins. If a guide covers the choice, start from its pick
  and its "what separates the options", and check its "Leave it when" against this app's code and what the team
  already runs. Otherwise make your own pick: the option that serves this app best as it grows, from what the code
  needs and what each option is expensive to undo. Check the pick against current docs, for those versions if it
  pins any. If either check fails, pick again and say why.

## 2. Make the page

Make the page at the end of this file as `lesson.html` in a folder outside the repository. It is published in step 3.

Keep the layout and style sheet. Replace every word and the map. The page has:

- **The map.** The app's decisions from `craft:mapping-decisions`, or with no map yet, this decision and the existing
  records. Recorded ones are solid and say what was chosen. The present one is yellow. The rest are outlined and say the question. The first page also lists the small choices you
  made, so they can object.
- **The pick,** first, as a plain instruction with its reason in a line: "Use Postgres. The database itself refuses a
  double booking." Never "it depends".
- **The moment.** Where this choice shows itself in their project: something that happens to a real user, in a sentence or
  two. Not a definition.
- **Two or three options,** each drawn going through that same moment, so the difference can be seen. The pick comes
  first. Each other option says what it would cost them. Two lines of words at most. With three, use
  `<div class="race three">`.
- **What you give up** with your pick. There is always something.
- **What would change the pick:** the fact about their project that would flip it.
- **Sources:** links to the docs you checked.

Be right before being clear:

- Check every claim that decides the choice against the current official docs, for the versions the app pins, if it
  pins any, in this session, and link them. Don't teach from memory. If you couldn't reach the docs, say so on the
  page, where the links would be.
- Show each option at its best. If an option can do the thing with a little work, say it can, and what the work is.
- The moment has to separate the options. Cover their names: if two of them show the same thing happening, the picture
  teaches nothing. Use the moment where they part ways, such as the wifi dropping, two people acting at once, the
  busiest hour, or a second team starting on the same screens. If there isn't one, it's a small choice.
- Never invent a number. Prices and limits need a link and the date you checked. Never state a load figure the user
  didn't give.

## 3. Check it and publish it

Give the file's path to the `craft:reviewer` agent, with the question, the versions the app pins, if any,
and the repository's path. Fix what it finds. A claim it can't confirm comes out, or the page says it's unchecked. If it
says the pick is wrong and its case holds in the docs, change the pick, and give the page back to the reviewer once.
If the second review still rejects the pick, treat it as no pick holding. If it says no pick holds, ask the user for the fact it names before publishing.

Then publish it as an artifact. Use one artifact for all of an app's lessons and update it for each one, so the link
stays the same. Where artifacts aren't available, add a doctype, `<meta charset="utf-8">`, a viewport tag and no body
margin to the file, and open it for them if you can.

## 4. Send it

Two or three lines: your pick and its reason, the link, and how to answer (the option's name, or what they'd change).
One lesson per message. Stop there.

When they choose, use `craft:recording`. A go-ahead or "your call" chooses your pick: record it before building
anything. If they pick something other than your pick, record theirs. If they ask
something instead, answer it. If a choice breaks an earlier one, say so and reopen the earlier one first.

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
.lesson h2{font-size:28px;font-weight:700;line-height:1.15;letter-spacing:-.01em;margin:0}
.q{font-size:15px;font-weight:500;color:var(--soft);margin-bottom:4px}
.why{font-size:17px;margin-top:6px}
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
<p class="q">Where does the data live?</p>
<h2>Use Postgres.</h2>
<p class="why">The database itself refuses a double booking.</p>
<p class="ask">A 45-minute cut starts at 10:00. Someone else picks 10:30. What stops them?</p>
<div class="race">
<div class="best"><h3>Postgres<span class="tag">My pick</span></h3><div class="tap"><i>10:00 to 10:45</i><strong>Saved</strong><i>10:30 to 11:00</i><strong>The database refuses it</strong></div><p>You write the rule once, in the table. Every booking has to pass it.</p></div>
<div><h3>Firestore</h3><div class="tap"><i>10:00 to 10:45</i><strong>Saved</strong><i>10:30 to 11:00</i><strong>Your function refuses it</strong></div><p>It costs you one server function that makes every booking and checks in a transaction, and security rules that block writes that skip it.</p></div>
</div>
<div class="trade"><p><b>What you give up</b>Firestore updates every screen live. With Postgres, you add that yourself.</p><p><b>What would change my pick</b>The day’s bookings must stay readable with no signal. Firestore can keep a copy on the device.</p></div>
<p class="from">Checked: <a href="https://www.postgresql.org/docs/current/rangetypes.html#RANGETYPES-CONSTRAINT">Postgres, constraints on ranges</a>, <a href="https://firebase.google.com/docs/firestore/manage-data/transactions">Firestore, transactions</a>, <a href="https://firebase.google.com/docs/functions/callable">Cloud Functions, callable functions</a>, <a href="https://firebase.google.com/docs/firestore/manage-data/enable-offline">Firestore, offline</a></p>
</div>
</div>
<div class="keys"><p><b>Solid layers</b>Decided and saved</p><p><b>Yellow</b>The choice you’re making now</p><p><b>Outlined layers</b>Still to come</p></div>
</div></section>
<section class="band"><div class="in">
<div class="small"><h2>Small choices I made for you</h2><p>TypeScript, because the server and the screens can share it. Prettier for formatting. Say so if you’d change one.</p></div>
<p class="end">Reply “Postgres”, “Firestore”, or ask me anything about it.</p>
</div></section>
```
