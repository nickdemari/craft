---
name: before-building
description: Show a one-page visual brief and get a yes before building something new. Use before starting a new feature, a redesign, or any work that involves a product choice the user hasn't made, including when they say "make it better" or "make it useful". Not for bug fixes, small edits, or work whose result they already described in full.
---

Show the user what you are about to make, on one page they can read in a minute, and wait for their answer. Build nothing
first, not even a draft.

## Before the page

Read enough of the project to be right about what exists. Find the one choice that would cost most to get wrong. If there
is no real choice and nothing they could be surprised by, skip the page and do the work.

## The page

Start from the sample page at the end of this file. Keep its layout, type sizes, spacing and style sheet. Replace every
word and number, and the drawing. Change the accent colour, and the font, to the project's own when it has them. Don't
design a new page. Publish it as an artifact. Where artifacts aren't available, write a local HTML file outside the repository, with a
doctype, `<meta charset="utf-8">`, a viewport tag and no body margin.

The title says what they'd get. Each heading says its point in plain words ("What you'd see", "Your call: who can
cancel a booking?"), with no numbers or labels in front. Four parts, in this order:

1. **What you'd see.** The largest thing on the page: a drawing of the finished result.
   - an app or site: a mockup of the screen
   - something behind the scenes: the steps it goes through, and who or what does each
   - a redesign: before and after

   Draw what your pick will really produce. If another company's screen or widget would do the work, draw that, with its
   name on it, not a nicer one you can't make. If the options would look different, the drawing shows your pick and each
   option's own drawing shows how it differs. Check that your pick can do what you drew before you draw it.
2. **Why.** A chart of real numbers, with where they came from, beside the lists in `<div class="two">`: one
   `<div class="bar"><span>label</span><i style="width:N%"></i><span>value</span></div>` per row, each width a share of the
   largest value. With no real numbers, drop the chart and its heading, put the reason in the line under the title, and
   use `<div class="lists wide">`, as the page below does. Never make up a number or claim more than was measured.
3. **I'd make / I'd leave out.** Short lists. Put anything you're tempted to add that they didn't ask for under "leave
   out", or make it their call. Include what gets removed or replaced.
4. **Your call.** The choice that is theirs, with each option drawn side by side, one line on what it costs, and your pick
   marked. One choice, two at most. End with how to answer: "go", a letter, or what to change.
   If the work can't be finished without something only they have (an account, an address, a price), add one line above
   that: "I'd need from you".

Plain words, no jargon, no paragraphs. If a drawing can say it, draw it.

Before you send it, hold the drawing against the lists. Everything in the drawing is something you listed, and it behaves
the way the list says. Anything extra comes out of the drawing. Then look at the page, at full width and at phone width,
if you have a way to.

## After

- Give the link and the question in two or three lines. Don't repeat the page.
- "Go" covers what the page showed and nothing else. If something new comes up while building, ask before adding it.
- If you find you can't make what the page drew, stop and say so before building something else in its place.
- If they said "go" without giving what you'd need from them, ask for it first. Don't build around a placeholder unless
  they tell you to.
- When it's built, hold it against the page, line by line. Open with anything that differs, then what you checked.
- If they change something, update the same page only when the change is big enough to need seeing again.

## The sample page

```html
<title>Before building sample</title>
<meta name="claude:search" content="A one-page brief shown before a feature is built: a drawing of the result, what is in and out, and one choice to make. Black, white and yellow, short enough to read in a minute.">
<meta name="claude:viewport-fit-sides" content="cover">
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#1a1a19);--ink:light-dark(#111,#f2f2ee);--soft:light-dark(#555551,#b4b4ad);--plane:light-dark(#e9e9e5,#2a2a28);--line:light-dark(#c4c4be,#4a4a46);--hit:#ffe600;--on:#111}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{background:var(--bg);color:var(--ink);font:16px/1.5 "Hanken Grotesk",system-ui,sans-serif;overflow-x:clip}
.band{padding-block:clamp(24px,3.5vw,48px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
.in{max-width:1080px;margin:auto}
h1,h2,h3,p,ul{margin:0;padding:0}
h1{font-size:clamp(32px,4.6vw,50px);font-weight:500;line-height:1.05;letter-spacing:-.02em;max-width:20ch;text-wrap:balance}
h2{font-size:24px;font-weight:500;line-height:1.15;letter-spacing:-.01em;margin-bottom:18px;text-wrap:balance}
.lede{font-size:17px;margin-top:14px;max-width:60ch;color:var(--soft)}
.plane{background:var(--plane)}
.screen{max-width:420px;margin:auto;background:var(--bg);border:1px solid var(--line);padding:20px;display:grid;gap:14px}
.screen b{font-weight:700}
.slots{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.slots span{border:1px solid var(--line);padding:10px 0;text-align:center;font-variant-numeric:tabular-nums}
.slots .hit{background:var(--hit);color:var(--on);border-color:var(--hit);font-weight:700}
.field{border:1px solid var(--line);padding:10px 12px;color:var(--soft)}
.push{background:var(--ink);color:var(--bg);font-weight:500;padding:12px;text-align:center}
.keys{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px;margin-top:20px;font-size:15px}
.keys b{display:block;font-weight:700}
.two{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:clamp(28px,5vw,72px)}
.bar{display:grid;grid-template-columns:150px minmax(0,1fr) 40px;gap:12px;align-items:center;padding-block:6px;font-size:15px}
.bar i{display:block;height:26px;background:var(--hit)}
.bar span:last-child{text-align:right;font-variant-numeric:tabular-nums}
.lists{display:grid;gap:22px}
.lists.wide{grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(28px,5vw,72px)}
.lists h3{font-size:16px;font-weight:700;margin-bottom:6px}
.lists ul{list-style:none}
.lists li{padding:8px 0 8px 26px;border-top:1px solid var(--line);position:relative}
.lists li::before{position:absolute;left:2px;font-weight:700}
.yes li::before{content:"+"}
.no li::before{content:"\2212"}
.no li{color:var(--soft)}
.pick{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
.opt{background:var(--bg);border:1px solid var(--line);padding:20px}
.opt.best{border:2px solid var(--ink)}
.opt h3{font-size:18px;font-weight:700}
.flow{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:16px 0;font-size:14px}
.flow b{font-weight:500;background:var(--plane);padding:8px 10px}
.flow b.you{background:var(--hit);color:var(--on)}
.flow u{flex:0 1 22px;height:2px;background:var(--ink);text-decoration:none}
.tag{font-size:14px;font-weight:700;background:var(--hit);color:var(--on);padding:2px 8px;margin-left:8px;white-space:nowrap}
.end{font-size:20px;font-weight:500;margin-top:24px}
@media(max-width:640px){.two,.pick,.keys,.lists.wide{grid-template-columns:minmax(0,1fr)}.keys{gap:12px}.bar{grid-template-columns:112px minmax(0,1fr) 34px}}
</style>
<section class="band"><div class="in">
<h1>Customers book a cut online</h1>
<p class="lede">A booking page on the site, so customers pick a time themselves instead of calling.</p>
</div></section>
<section class="band plane"><div class="in">
<h2>What you’d see</h2>
<div class="screen">
<b>Tuesday 14 May</b>
<div class="slots"><span>9:00</span><span class="hit">9:45</span><span>10:30</span><span>11:15</span></div>
<div class="field">Your name</div>
<div class="field">Mobile number</div>
<div class="push">Book 9:45</div>
</div>
<div class="keys"><p><b>Yellow</b>The time they picked</p><p><b>Outlined</b>Open times</p><p><b>The button</b>Books it and texts them</p></div>
</div></section>
<section class="band"><div class="in">
<div class="lists wide">
<div class="yes"><h3>I’d make</h3><ul><li>Pick a day and a time</li><li>A text to confirm, and one the day before</li><li>Each booking in your admin</li></ul></div>
<div class="no"><h3>I’d leave out</h3><ul><li>Customer accounts</li><li>Paying when booking</li><li>Email reminders</li></ul></div>
</div>
</div></section>
<section class="band plane"><div class="in">
<h2>Your call: who can cancel a booking?</h2>
<div class="pick">
<div class="opt best"><h3>A. The customer or you<span class="tag">My pick</span></h3><div class="flow"><b class="you">They tap the link</b><u></u><b>The time opens</b></div><p>Fewer calls. A late cancel can leave a gap.</p></div>
<div class="opt"><h3>B. Only you</h3><div class="flow"><b class="you">They call</b><u></u><b class="you">You cancel</b><u></u><b>The time opens</b></div><p>You hear about every cancel. More calls.</p></div>
</div>
<p class="end">Reply “go” for A, “B” for the other, or tell me what to change.</p>
</div></section>
```
