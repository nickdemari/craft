#!/bin/sh
# Craft's session note, then the project's decision records and the practices for the tools it uses.
# Prints only what exists, reads only local files, and never fails the session: the note comes first, and the
# script always exits 0.

here=$(dirname "$0")
cat "$here/session-start.md"

practices=${CRAFT_PRACTICES_DIR:-$HOME/.craft/practices}
cd "${CLAUDE_PROJECT_DIR:-$PWD}" 2>/dev/null || exit 0

# Paths at most three levels down, skipping dependency, build and tool folders.
find_here() {
  find . -maxdepth 3 \( -name .git -o -name .claude -o -name node_modules -o -name build -o -name dist \
    -o -name .dart_tool -o -name Pods -o -name .venv -o -name target -o -name .firebase \) -prune \
    -o "$@" -print 2>/dev/null
}

# Decision records: the title line of each file in every docs/decisions folder.
find_here -type d -path '*/docs/decisions' | sort | while read -r dir; do
  count=$(find "$dir" -maxdepth 1 -name '*.md' ! -name README.md | wc -l | tr -d ' ')
  [ "$count" -gt 0 ] || continue
  echo
  echo "Decisions recorded in ${dir#./} ($count). Read the record before changing anything it covers:"
  for f in "$dir"/*.md; do
    [ "$(basename "$f")" = README.md ] && continue
    title=$(sed -n '1s/^#* *//p' "$f")
    echo "- ${title:-$(basename "$f")}"
  done | head -n 60
done

# Practices: only for someone who keeps a practices repo.
[ -d "$practices" ] || exit 0

tools=""
add() { case " $tools " in *" $1 "*) ;; *) tools="$tools $1" ;; esac; }
[ -n "$(find_here -name pubspec.yaml -exec grep -q 'sdk: *flutter' {} \;)" ] && add flutter
[ -n "$(find_here -name pubspec.yaml ! -exec grep -q 'sdk: *flutter' {} \;)" ] && add dart
[ -n "$(find_here -name package.json)" ] && add node
[ -n "$(find_here -name 'astro.config.*')" ] && add astro
[ -n "$(find_here -name 'next.config.*')" ] && add next
[ -n "$(find_here -name firebase.json)" ] && add firebase
[ -n "$(find_here -path '*/supabase/config.toml')" ] && add supabase
[ -n "$(find_here -name go.mod)" ] && add go
[ -n "$(find_here -name Cargo.toml)" ] && add rust
[ -n "$(find_here \( -name pyproject.toml -o -name requirements.txt \))" ] && add python
[ -n "$(find_here -name '*.uproject')" ] && add unreal

[ -n "$tools" ] || exit 0
have=""
missing=""
for t in $tools; do
  if [ -f "$practices/$t.md" ]; then have="$have $t"; else missing="$missing $t"; fi
done
# The files are included, so Claude has them without reading outside the project. They are short by design; the
# whole block stops at 300 lines.
for t in $have; do
  echo
  echo "Practices for $t, from $practices/$t.md. Work to them:"
  cat "$practices/$t.md"
done | head -n 300
[ -z "$missing" ] || echo "No practices file yet for:$missing."
exit 0
