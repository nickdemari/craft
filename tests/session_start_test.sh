#!/bin/sh
# Tests for hooks/session-start.sh. Run: sh tests/session_start_test.sh
set -eu

hook="$(cd "$(dirname "$0")/.." && pwd)/hooks/session-start.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
failures=0

run() { CLAUDE_PROJECT_DIR="$1" CRAFT_PRACTICES_DIR="$2" sh "$hook"; }
has() {
  if printf '%s\n' "$out" | grep -qF -- "$1"; then echo "ok: $name: has '$1'"
  else echo "FAIL: $name: missing '$1'"; failures=$((failures + 1)); fi
}
lacks() {
  if printf '%s\n' "$out" | grep -qF -- "$1"; then echo "FAIL: $name: unexpected '$1'"; failures=$((failures + 1))
  else echo "ok: $name: no '$1'"; fi
}

# An app with two decision records, a Flutter client, an Astro site, and a skipped worktree copy.
app="$tmp/app"
mkdir -p "$app/docs/decisions" "$app/app" "$app/site" "$app/.claude/worktrees/x" "$app/node_modules/pkg"
printf '# 0001. Data lives in Postgres\n\nbody\n' > "$app/docs/decisions/0001-data.md"
printf '# 0002 · Sign-in with passkeys\n' > "$app/docs/decisions/0002-auth.md"
printf '# Decisions\n' > "$app/docs/decisions/README.md"
printf 'dependencies:\n  flutter:\n    sdk: flutter\n' > "$app/app/pubspec.yaml"
printf '{}\n' > "$app/site/package.json"
printf 'export default {}\n' > "$app/site/astro.config.mjs"
printf '{}\n' > "$app/.claude/worktrees/x/firebase.json"
printf '{}\n' > "$app/node_modules/pkg/Cargo.toml"

practices="$tmp/practices"
mkdir -p "$practices"
printf '# Flutter\n' > "$practices/flutter.md"

name="app with practices"
out=$(run "$app" "$practices")
has "This session has the craft plugin."
has "Decisions recorded in docs/decisions (2)."
has "- 0001. Data lives in Postgres"
has "- 0002 · Sign-in with passkeys"
lacks "- Decisions"
has "Practices for flutter, from $practices/flutter.md."
has "# Flutter"
has "No practices file yet for: node astro."
lacks "firebase"
lacks "rust"

name="no practices repo"
out=$(run "$app" "$tmp/none")
has "Decisions recorded in docs/decisions (2)."
lacks "Practices"
lacks "No practices file yet"

name="empty project"
mkdir -p "$tmp/empty"
out=$(run "$tmp/empty" "$practices")
has "This session has the craft plugin."
lacks "Decisions"
lacks "Practices"

name="Dart server"
mkdir -p "$tmp/server"
printf 'name: server\ndependencies:\n  shelf: any\n' > "$tmp/server/pubspec.yaml"
printf '# Dart\n' > "$practices/dart.md"
out=$(run "$tmp/server" "$practices")
has "Practices for dart, from $practices/dart.md."
lacks "flutter"

name="missing project dir"
status=0
out=$(run "$tmp/does-not-exist" "$practices") || status=$?
has "This session has the craft plugin."
if [ "$status" -eq 0 ]; then echo "ok: $name: exits 0"; else echo "FAIL: $name: exit $status"; failures=$((failures + 1)); fi

[ "$failures" -eq 0 ] || { echo "$failures failed"; exit 1; }
echo "all passed"
