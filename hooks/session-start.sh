#!/bin/sh
# The project's decision record titles, and the practices for the tools it uses. Craft's note prints from its own hook,
# so it reaches Claude even if this one runs out of time. Reads local files only and always exits 0.

export LC_ALL=C # Count and cut bytes the same way in every shell, and never fail on invalid UTF-8.
practices=${CRAFT_PRACTICES_DIR:-$HOME/.craft/practices}
cd "${CLAUDE_PROJECT_DIR:-$PWD}" 2>/dev/null || exit 0
newline='
'

# Paths up to $1 levels down, skipping dependency, build, vendored and tool folders.
find_here() {
  depth=$1
  shift
  find . -maxdepth "$depth" \( -name .git -o -name .claude -o -name .worktrees -o -name node_modules -o -name vendor \
    -o -name third_party -o -name build -o -name dist -o -name .dart_tool -o -name Pods -o -name .venv -o -name target \
    -o -name .firebase \) -prune -o "$@" -print 2>/dev/null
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
      files=$(find "$dir" -maxdepth 1 -type f -name '*.md' ! -name README.md ! -name '.*' ! -name "*$newline*" | sort)
      [ -n "$files" ] || continue
      count=$(printf '%s\n' "$files" | wc -l | tr -d ' ')
      echo
      printf 'Decision records in %s (%s), by the title in each file. Read a record before changing what it covers:\n' \
        "${dir#./}" "$count"
      printf '%s\n' "$files" | head -n 40 | while IFS= read -r f; do
        t=$(title "$f")
        printf -- '- %s\n' "${t:-(no title)}"
      done
      [ "$count" -le 40 ] || echo "- and $((count - 40)) more"
    done
}

tools() {
  find_here 3 -type f \( -name pubspec.yaml -o -name package.json -o -name 'astro.config.*' -o -name 'next.config.*' \
    -o -name firebase.json -o -path '*/supabase/config.toml' -o -name go.mod -o -name Cargo.toml \
    -o -name pyproject.toml -o -name requirements.txt -o -name '*.uproject' \) |
    while IFS= read -r f; do
      case "$f" in
      */pubspec.yaml) if grep -q 'sdk: *flutter' "$f"; then echo flutter; else echo dart; fi ;;
      */package.json) echo node ;;
      */astro.config.*) echo astro ;;
      */next.config.*) echo next ;;
      */firebase.json) echo firebase ;;
      */config.toml) echo supabase ;;
      */go.mod) echo go ;;
      */Cargo.toml) echo rust ;;
      */pyproject.toml | */requirements.txt) echo python ;;
      *.uproject) echo unreal ;;
      esac
    done | sort -u
}

show_practices() {
  [ -d "$practices" ] || return 0
  for t in $(tools); do
    [ -f "$practices/$t.md" ] || continue
    echo
    printf "The user's practices for %s, from %s:\n" "$t" "$practices/$t.md"
    head -c 20000 "$practices/$t.md" | awk 1
    echo "(End of the practices for $t.)"
  done
}

# Out: control characters (carriage returns included) and invisible Unicode (zero-width, line and paragraph separators,
# bidi, soft hyphens, variation selectors, tag characters), so a
# file can't hide text or rewrite the lines around it. The whole output stops at 9,000 bytes, on a line break, under
# Claude Code's 10,000-character limit for hook output.
{
  decisions
  show_practices
} | awk '
  {
    gsub(/[\001-\010\013-\037\177]/, "")
    gsub(/\342\200[\213-\217\250-\256]|\342\201[\240-\257]|\357\273\277|\357\270[\200-\217]|\302[\205\255]|\363\240[\200\201][\200-\277]/, "")
    total += length($0) + 1
    if (total > 9000) { print "(Cut here to stay under Claude Code'"'"'s limit for hook output.)"; exit }
    print
  }'
exit 0
