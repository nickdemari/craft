#!/bin/sh
# Shape tests for the guides in skills/mapping-decisions. Run: sh tests/guides_test.sh
# Each guide must follow the shape in REVIEWING.md. The checker prints one line per problem.
# It runs on every guide, then on broken copies of one, to show it catches each kind of break.
set -eu

root="$(cd "$(dirname "$0")/.." && pwd)"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
failures=0

shape() { # guide file: prints its problems, one per line
  awk -v f="$(basename "$1")" '
    function finish(   i, n, want, k, name, last, t) {
      if (title == "") return
      if (sec == "Choices") { n = split("When it matters,What separates the options,Pick,Leave it when,Others,Check", want, ",") }
      else if (sec == "Later, on a signal") { n = split("When it matters,Signal,What separates the options,Pick,Others,Check", want, ",") }
      else if (sec == "Rules worth recording") { n = split("When it matters,Why,Check", want, ",") }
      else { problem("a decision outside the three sections"); delete count; delete pos; delete text; title = ""; return }
      last = 0
      for (i = 1; i <= n; i++) {
        name = want[i]
        if (count[name] != 1) problem(count[name] + 0 " " name " lines, want 1")
        else if (pos[name] < last) problem(name " out of order")
        else last = pos[name]
      }
      for (k in count) { t = 0; for (i = 1; i <= n; i++) if (want[i] == k) t = 1; if (!t) problem("a " k " line, which this section does not take") }
      for (k in text) if (k != "Check" && text[k] ~ /(^|[^A-Za-z0-9_])[0-9]/) problem("a number in " k)
      for (k in text) if (k != "Check" && tolower(text[k]) ~ /(^|[^a-z])(hundred|thousand|million|billion|dozen|percent)([^a-z]|$)/) problem("a number in " k)
      for (k in text) if (k != "Check") { t = tolower(text[k]); gsub(/bazel targets/, "", t); if (t ~ /(^|[^a-z])targets?([^a-z]|$)/) problem("a traffic target in " k) }
      if (count["Check"] && text["Check"] !~ /\]\(https?:\/\//) problem("Check links no docs")
      if (count["Signal"]) hedge("Signal")
      if (count["Leave it when"]) {
        if (text["Leave it when"] !~ /[.;:] Then [A-Za-z`]/) problem("Leave it when names no option to take then")
        hedge("Leave it when")
      }
      if (count["Pick"]) {
        if (text["Pick"] !~ /[.!?] +[A-Za-z]/) problem("Pick gives no reason after the option")
        hedge("Pick")
        if (tolower(text["Pick"]) ~ /(ships with|comes with|by default|the default|default since)/) problem("Pick leans on a default or a version")
      }
      delete count; delete pos; delete text; title = ""
    }
    function hedge(k,   s) {
      s = " " tolower(text[k]) " "
      if (s ~ /[^a-z](it depends|depending on|consider|might|may|maybe|perhaps|probably|usually|often|generally|typically|could|likely|sometimes|in most cases|ideally|either|one of|if needed|where possible)[^a-z]/)
        problem("a hedge in " k)
    }
    function problem(m) { print f ": " sec ": " title ": " m; bad = 1 }
    /^## / { finish(); sec = substr($0, 4); if (seen[sec]++) problem("a second " sec " section"); if (!(sec in order)) order[sec] = ++nord; nsec[sec] = 0; next }
    /^### / { finish(); title = substr($0, 5); nsec[sec]++; n_ = 0; next }
    /^- [A-Za-z ,]+: / && title != "" {
      k = $0; sub(/^- /, "", k); sub(/: .*/, "", k)
      count[k]++; pos[k] = ++n_; last_k = k
      t = $0; sub(/^- [^:]+: /, "", t); text[k] = t
      next
    }
    /^[ \t]+[^ \t]/ && title != "" && last_k != "" { t = $0; sub(/^[ \t]+/, "", t); text[last_k] = text[last_k] " " t; next }
    /[^ \t]/ && title != "" { problem("a line that is not a known field: " substr($0, 1, 40)) }
    END {
      finish()
      title = "-"
      if (!seen["Choices"]) { sec = "Choices"; problem("missing") }
      else if (nsec["Choices"] < 1 || nsec["Choices"] > 14) { sec = "Choices"; problem(nsec["Choices"] " decisions, want 1 to 14") }
      if (!seen["Later, on a signal"]) { sec = "Later, on a signal"; problem("missing") }
      else if (nsec["Later, on a signal"] > 8) { sec = "Later, on a signal"; problem(nsec["Later, on a signal"] " decisions, want at most 8") }
      if (seen["Choices"] && seen["Later, on a signal"] && seen["Rules worth recording"] && !(order["Choices"] < order["Later, on a signal"] && order["Later, on a signal"] < order["Rules worth recording"])) { sec = "-"; problem("sections out of order") }
      if (!seen["Rules worth recording"]) { sec = "Rules worth recording"; problem("missing") }
      else if (nsec["Rules worth recording"] < 1 || nsec["Rules worth recording"] > 12) { sec = "Rules worth recording"; problem(nsec["Rules worth recording"] " rules, want 1 to 12") }
    }' "$1"
}

for g in "$root"/skills/mapping-decisions/*.md; do
  [ "$(basename "$g")" != SKILL.md ] || continue
  out=$(shape "$g")
  if [ -z "$out" ]; then echo "ok: $(basename "$g")"
  else printf '%s\n' "$out" | sed 's/^/FAIL: /'; failures=$((failures + $(printf '%s\n' "$out" | wc -l))); fi
done

# Each break below must be caught. Breaks are made on a small guide written here, so they don't depend on the real ones.
good="$tmp/good.md"
{
  echo "# Example"
  echo
  echo "## Choices"
  i=1
  while [ "$i" -le 8 ]; do
    echo
    echo "### Choice $i?"
    echo
    echo "- When it matters: always."
    echo "- What separates the options: what a forgotten check returns."
    echo "- Pick: Option A. It refuses a bad write in one place."
    echo "- Leave it when: the app must work with no signal. Then Option B."
    echo "- Others: Option B, Option C. Look for newer ones."
    echo "- Check: [Docs](https://example.com/docs)"
    i=$((i + 1))
  done
  echo
  echo "## Later, on a signal"
  echo
  echo "### When do reads move?"
  echo
  echo "- When it matters: most traffic reads."
  echo "- Signal: reads at the busiest hour slow the writes users wait on."
  echo "- What separates the options: how stale a copy can be."
  echo "- Pick: Copies chosen per request. Reads leave the primary with no change to each query, and"
  echo "  recent writes still read from it."
  echo "- Others: the primary for everything. Look for newer ones."
  echo "- Check: [Docs](https://example.com/docs)"
  echo
  echo "## Rules worth recording"
  i=1
  while [ "$i" -le 4 ]; do
    echo
    echo "### Rule $i"
    echo
    echo "- When it matters: always."
    echo "- Why: a missing check should refuse."
    echo "- Check: [Docs](https://example.com/docs)"
    i=$((i + 1))
  done
} > "$good"

broken() { # name, sed expression, the problem it must cause
  sed "$2" "$good" > "$tmp/broken.md"
  out=$(shape "$tmp/broken.md")
  if printf '%s\n' "$out" | grep -qF -- "$3"; then echo "ok: catches $1"
  else echo "FAIL: misses $1 (got: $out)"; failures=$((failures + 1)); fi
}

out=$(shape "$good")
if [ -z "$out" ]; then echo "ok: the example guide passes"; else echo "FAIL: the example guide: $out"; failures=$((failures + 1)); fi
broken "a missing pick" '/### Choice 3?/,/Check/{/^- Pick:/d;}' "Choice 3?: 0 Pick lines, want 1"
broken "two picks" '/### Choice 2?/,/Check/{/^- Pick:/p;}' "Choice 2?: 2 Pick lines, want 1"
broken "a pick with no reason" '/### Choice 4?/,/Check/s/^- Pick: Option A\..*/- Pick: Option A./' "Choice 4?: Pick gives no reason"
broken "a hedge in a pick" '/### Choice 5?/,/Check/s/It refuses/It usually refuses/' "Choice 5?: a hedge in Pick"
broken "it depends" '/### Choice 6?/,/Check/s/the app must work with no signal/it depends on the team/' "Choice 6?: a hedge in Leave it when"
broken "a number in Leave it when" '/### Choice 7?/,/Check/s/with no signal/past 10,000 users/' "Choice 7?: a number in Leave it when"
broken "no option to leave for" '/### Choice 8?/,/Check/s/ Then Option B\.//' "Choice 8?: Leave it when names no option"
broken "fields out of order" '/### Choice 1?/,/Check/{/^- Pick:/{h;d;};/^- Leave it when:/G;}' "Choice 1?: Leave it when out of order"
broken "a number in a Signal" 's/^- Signal: reads at the busiest hour/- Signal: over 5,000 reads a second/' "a number in Signal"
broken "a traffic target in a Signal" 's/slow the writes users wait on/push write times past the target/' "a traffic target in Signal"
broken "a scale target in When it matters" '/### Choice 6?/,/Check/s/^- When it matters: always\./- When it matters: the scale target needs it./' "Choice 6?: a traffic target in When it matters"
broken "a target after an adjective" '/### Choice 8?/,/Check/s/the app must work with no signal/one team builds every screen for the whole target/' "Choice 8?: a traffic target in Leave it when"
broken "a possessive time target" '/### Choice 7?/,/Check/s/the app must work with no signal/the work finishes within the page'"'"'s time target/' "Choice 7?: a traffic target in Leave it when"
broken "an availability target" '/### Choice 5?/,/Check/s/the app must work with no signal/the availability target allows downtime/' "Choice 5?: a traffic target in Leave it when"
broken "a hyphenated scale-target" '/### Choice 4?/,/Check/s/^- When it matters: always\./- When it matters: the scale-target needs it./' "Choice 4?: a traffic target in When it matters"
broken "Leave it when on a later decision" 's/^- Signal: \(.*\)/- Signal: \1\
- Leave it when: never. Then nothing./' "a Leave it when line, which this section does not take"
broken "an old Options to compare line" '/### Choice 2?/,/Check/s/^- Others:/- Options to compare:/' "Choice 2?: 0 Others lines, want 1"
broken "a version in a pick" '/### Choice 1?/,/Check/s/It refuses a bad write/The default since Rails 8, it refuses a bad write/' "Choice 1?: Pick leans on a default or a version"
broken "a number outside Signal and Leave it when" '/### Choice 2?/,/Check/s/what a forgotten check returns/what a forgotten check returns at 5,000 writes a second/' "Choice 2?: a number in What separates the options"
broken "a spelled-out number" 's/^- Signal: reads at the busiest hour/- Signal: a million reads at the busiest hour/' "a number in Signal"
broken "a hedge in a Signal" 's/^- Signal: reads at the busiest hour slow/- Signal: reads at the busiest hour might slow/' "a hedge in Signal"
broken "a Check with no link" '/### Choice 3?/,/Check/s/^- Check: .*/- Check: TODO/' "Choice 3?: Check links no docs"
broken "a hedge in a 4-space continuation" 's/^  recent writes still read from it\./    recent writes usually still read from it./' "a hedge in Pick"
broken "a line that is not a field" '/### Choice 4?/,/Check/s/^- Others: \(.*\)/- Others: \1\
* It depends on the team./' "Choice 4?: a line that is not a known field"
broken "a then with no option" '/### Choice 5?/,/Check/s/ Then Option B\./ It grows and then splits up./' "Choice 5?: Leave it when names no option"
broken "a second Choices section" 's/^### Choice 3?/## Choices\
\
### Choice 3?/' "a second Choices section"
broken "sections out of order" 's/^## Later, on a signal$/## X/; s/^## Rules worth recording$/## Later, on a signal/; s/^## X$/## Rules worth recording/' "sections out of order"
broken "a decision outside the sections" 's/^## Later, on a signal/## Later/' "Later: When do reads move?: a decision outside the three sections"
broken "too many choices" 's/^### Choice 8?/### Choice 8?\
\
- When it matters: always.\
- What separates the options: x.\
- Pick: Option A. It works.\
- Leave it when: never true. Then Option B.\
- Others: Option B.\
- Check: [Docs](https:\/\/example.com\/docs)\
\
### Choice 9?\
\
### Choice 10?\
\
### Choice 11?\
\
### Choice 12?\
\
### Choice 13?\
\
### Choice 14?\
\
### Choice 15?/' "Choices: -: 15 decisions, want 1 to 14"

# Craft carries no stack guides and asks for no traffic target. Nothing in what Claude reads may point back to either.
stale=$(grep -rniE '(^|[^a-z])(scale[- ]targets?|target record|writing-stack-guides|stack guides?|stacks/)|no guide"|(^|[^a-z])(rails|flutter|react|firebase|supabase)\.md|the (rails|flutter|react|firebase|supabase) guide([^s]|$)' \
  "$root/skills" "$root/agents" "$root/hooks" "$root/README.md" "$root/REVIEWING.md" "$root/.claude-plugin" "$root/evals" \
  --exclude-dir=results || true)
[ ! -e "$root/skills/mapping-decisions/stacks" ] || stale="${stale:+$stale
}skills/mapping-decisions/stacks still exists"
if [ -z "$stale" ]; then echo "ok: no stack guide or scale target left"
else printf '%s\n' "$stale" | sed 's/^/FAIL: stale: /'; failures=$((failures + $(printf '%s\n' "$stale" | wc -l))); fi

[ "$failures" -eq 0 ] || { echo "$failures failed"; exit 1; }
echo "all passed"
