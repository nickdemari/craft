#!/bin/sh
# The titles of the project's decision records. Craft's note prints from its own hook, so it reaches Claude even if
# this one runs out of time. Reads local files only and always exits 0.

export LC_ALL=C # Count and cut bytes the same way in every shell, and never fail on invalid UTF-8.
cd "${CLAUDE_PROJECT_DIR:-$PWD}" 2>/dev/null || exit 0
root=$(pwd -P) || exit 0
newline='
'

# Paths up to $1 levels down, on this filesystem only, skipping dependency, build, vendored and tool folders, and any
# name with a line break in it: the paths are read one per line, so such a name would split into paths of its choosing.
find_here() {
  depth=$1
  shift
  find . -xdev -maxdepth "$depth" \( -name .git -o -name .hg -o -name .svn -o -name .claude -o -name .worktrees \
    -o -name node_modules -o -name vendor -o -name third_party -o -name build -o -name dist -o -name .dart_tool \
    -o -name Pods -o -name .venv -o -name venv -o -name __pycache__ -o -name target -o -name .firebase -o -name .next \
    -o -name .gradle -o -name .terraform -o -name "*$newline*" \) -prune -o "$@" -print 2>/dev/null
}

# A record's title: its first "# " heading outside front matter and code fences, at most 100 bytes.
title() {
  head -c 4096 "$1" | awk '
    { sub(/\r$/, "") }
    NR == 1 && $0 == "---" { front = 1; next }
    front { if ($0 == "---") front = 0; next }
    /^```/ { fence = !fence; next }
    !fence && /^# / { t = substr($0, 3, 100); sub(/[\300-\377][\200-\277]*$/, "", t); print t; exit }'
}

decisions() {
  find_here 5 -type d \( -path '*/docs/decisions' -o -path '*/docs/adr' -o -path '*/doc/adr' \) | sort | head -n 10 |
    while IFS= read -r dir; do
      case $dir in ./*) ;; *) continue ;; esac
      real=$(cd "$dir" 2>/dev/null && pwd -P) || continue
      case $real in "$root"/*) ;; *) continue ;; esac
      files=$(find "$dir" -maxdepth 1 -type f -name '*.md' ! -name README.md ! -name '.*' ! -name "*$newline*" | sort)
      [ -n "$files" ] || continue
      count=$(printf '%s\n' "$files" | wc -l | tr -d ' ')
      echo
      shown=$(printf '%s' "${dir#./}" | head -c 100)
      printf 'Decision records in %s (%s), by the title in each file. %s\n' "$shown" "$count" \
        'Before changing what one covers, use craft:keeping-to-decisions:'
      printf '%s\n' "$files" | head -n 40 | while IFS= read -r f; do
        t=$(title "$f")
        printf -- '- %s\n' "${t:-(no title)}"
      done
      [ "$count" -le 40 ] || echo "- and $((count - 40)) more"
    done
}

# Out: anything that isn't whole, well-formed UTF-8 (control characters and carriage returns included), then control,
# formatting, invisible and private-use characters: zero-width, bidi, line and paragraph separators, soft hyphens,
# fillers, variation selectors and tag characters. Dropping broken bytes first means removing one character can't join
# two fragments into a new one. The whole output stops at 9,000 bytes, on a line break, under Claude Code's
# 10,000-character limit for hook output.
decisions | awk '
  function clean(s,   out, n) {
    out = ""
    while (s != "") {
      if (match(s, /^[\011\040-\176]/)) n = 1
      else if (match(s, /^[\302-\337][\200-\277]/)) n = 2
      else if (match(s, /^[\340-\357][\200-\277][\200-\277]/)) n = 3
      else if (match(s, /^[\360-\364][\200-\277][\200-\277][\200-\277]/)) n = 4
      else { s = substr(s, 2); continue }
      out = out substr(s, 1, n)
      s = substr(s, n + 1)
    }
    gsub(/\302[\200-\237\255]|\315\217|\330\234|\341\205[\237\240]|\341\236[\264\265]|\341\240[\213-\217]|\342\200[\213-\217\250-\256]|\342\201[\240-\257]|\343\205\244|\355[\240-\277][\200-\277]|\356[\200-\277][\200-\277]|\357[\200-\243][\200-\277]|\357\270[\200-\217]|\357\273\277|\357\276\240|\357\277[\260-\273]|\360\235\205[\263-\272]|\363\240[\200-\277][\200-\277]|\363[\260-\277][\200-\277][\200-\277]|\364[\200-\217][\200-\277][\200-\277]/, "", out)
    return out
  }
  {
    line = clean($0)
    total += length(line) + 1
    if (total > 9000) { print "(Cut here to stay under Claude Code'"'"'s limit for hook output.)"; exit }
    print line
  }'
exit 0
