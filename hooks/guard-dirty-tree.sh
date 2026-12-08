#!/usr/bin/env bash
# Blocks git commands that silently destroy uncommitted work when the tree is dirty.
# Reads the PreToolUse JSON payload on stdin. Exit 2 blocks the call; stderr goes to Claude.

payload="$(cat)"
cmd="$(printf '%s' "$payload" | python3 -c 'import sys,json
try: print(json.load(sys.stdin).get("tool_input",{}).get("command",""))
except Exception: print("")' 2>/dev/null)"

[ -z "$cmd" ] && exit 0

# Stash drops destroy saved work regardless of tree state: always block.
if printf '%s' "$cmd" | grep -Eq 'git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+stash[[:space:]]+(drop|clear)'; then
  echo "craft: blocked a stash drop/clear. That discards saved work; ask the user first." >&2
  exit 2
fi

# Working-tree discards: block only when there is something to lose.
# `git restore --staged` only unstages, so it is let through.
if printf '%s' "$cmd" | grep -Eq -- '--staged' && ! printf '%s' "$cmd" | grep -Eq -- '--worktree|-W'; then
  case "$cmd" in *restore*) exit 0;; esac
fi
if ! printf '%s' "$cmd" | grep -Eq 'git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+(reset[[:space:]].*--hard|checkout[[:space:]]+([^[:space:]-][^[:space:]]*[[:space:]]+)?(--[[:space:]]+)?\.([[:space:]]|$)|restore[[:space:]]+(.*[[:space:]])?\.([[:space:]]|$)|clean[[:space:]]+-[a-zA-Z]*f)'; then
  exit 0
fi

cwd="$(printf '%s' "$payload" | python3 -c 'import sys,json
try: print(json.load(sys.stdin).get("cwd",""))
except Exception: print("")' 2>/dev/null)"
[ -n "$cwd" ] && cd "$cwd" 2>/dev/null

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0

if [ -n "$(git status --porcelain 2>/dev/null)" ]; then
  echo "craft: blocked a destructive git command on a dirty tree. Stash first (git stash push -u -m '<why>') or ask the user." >&2
  exit 2
fi
exit 0
