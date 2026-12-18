#!/bin/sh
# Tests for skills/finding-the-bottleneck. Run: sh tests/bottleneck_test.sh
# The jq filters run through real jq on GitHub-shaped JSON when jq is installed. The script runs against a fake gh that
# answers with rows as the real gh prints them after --jq, and against a real git repository.
set -eu

root="$(cd "$(dirname "$0")/.." && pwd)"
dir="$root/skills/finding-the-bottleneck"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
failures=0
tab=$(printf '\t')

has() {
  if printf '%s\n' "$out" | grep -qF -- "$1"; then echo "ok: $name: has '$1'"
  else echo "FAIL: $name: missing '$1'"; failures=$((failures + 1)); fi
}
lacks() {
  if printf '%s\n' "$out" | grep -qF -- "$1"; then echo "FAIL: $name: unexpected '$1'"; failures=$((failures + 1))
  else echo "ok: $name: no '$1'"; fi
}
check() {
  if eval "$2"; then echo "ok: $name: $1"; else echo "FAIL: $name: $1"; failures=$((failures + 1)); fi
}

name="stats"
out=$(printf 'a\t40\na\t10\na\t30\na\t20\nb\t7\nb\t100\nb\t5\nc\tx\n' | sort -t "$tab" -k1,1 -k2,2n | awk -f "$dir/stats.awk")
has "a${tab}4${tab}25${tab}30${tab}-${tab}-"
has "b${tab}3${tab}7${tab}100${tab}-${tab}-"
check "skips a value that isn't a whole number" '! printf "%s" "$out" | grep -q "^c"'
out=$(i=1; while [ $i -le 20 ]; do printf 'w\t%s\n' $i; i=$((i + 1)); done | awk -f "$dir/stats.awk")
has "w${tab}20${tab}11${tab}15${tab}6${tab}15"

if command -v jq >/dev/null 2>&1; then
  name="jq filters"
  cat > "$tmp/merged.json" <<'J'
{"data":{"search":{"nodes":[
 {"number":7,"title":"Add waitlist","createdAt":"2026-01-01T00:00:00Z","mergedAt":"2026-01-01T05:00:00Z",
  "mergeCommit":{"oid":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},
  "first":{"nodes":[{"commit":{"authoredDate":"2025-12-31T23:00:00Z"}}]},
  "last":{"nodes":[{"commit":{"checkSuites":{"totalCount":2,"nodes":[
    {"createdAt":"2026-01-01T01:00:00Z","checkRuns":{"totalCount":40,"nodes":[
      {"name":"test","startedAt":"2026-01-01T01:02:00Z","completedAt":"2026-01-01T01:10:00Z"},
      {"name":"test","startedAt":"2026-01-01T01:20:00Z","completedAt":"2026-01-01T01:30:00Z"},
      {"name":"after","startedAt":"2026-01-01T09:00:00Z","completedAt":"2026-01-01T09:05:00Z"}]}},
    {"createdAt":"2026-01-01T00:30:00Z","checkRuns":{"totalCount":0,"nodes":[]}}]}}}]},
  "timelineItems":{"nodes":[{"createdAt":"2026-01-01T01:00:00Z"}]},
  "reviews":{"nodes":[
   {"submittedAt":"2026-01-01T02:00:00Z","author":{"__typename":"User","login":"ann"}},
   {"submittedAt":"2026-01-01T03:00:00Z","author":{"__typename":"Bot","login":"helper"}},
   {"submittedAt":"2026-01-01T03:30:00Z","author":{"__typename":"User","login":"ci[bot]"}},
   {"submittedAt":"2026-01-01T06:00:00Z","author":{"__typename":"User","login":"late"}}]}},
 {"number":9,"title":"Two workflows","createdAt":"2026-01-03T00:00:00Z","mergedAt":"2026-01-03T01:00:00Z",
  "mergeCommit":{"oid":"dddddddddddddddddddddddddddddddddddddddd"},"first":{"nodes":[]},
  "last":{"nodes":[{"commit":{"checkSuites":{"totalCount":2,"nodes":[
    {"createdAt":"2026-01-03T00:00:00Z","checkRuns":{"totalCount":1,"nodes":[{"name":"build","startedAt":"2026-01-03T00:01:00Z","completedAt":"2026-01-03T00:05:00Z"}]}},
    {"createdAt":"2026-01-03T00:00:00Z","checkRuns":{"totalCount":1,"nodes":[{"name":"build","startedAt":"2026-01-03T00:01:00Z","completedAt":"2026-01-03T00:06:00Z"}]}}]}}}]},
  "timelineItems":{"nodes":[]},"reviews":{"nodes":[]}},
 {"number":8,"title":"Revert \"Add waitlist\"","createdAt":"2026-01-02T00:00:00Z","mergedAt":"2026-01-02T00:10:00Z",
  "mergeCommit":null,"first":{"nodes":[]},"last":{"nodes":[]},"timelineItems":{"nodes":[]},"reviews":{"nodes":[]}},
 {}]}}}
J
  out=$(jq -r -f "$dir/jq/merged.jq" "$tmp/merged.json")
  # Checks run from the suite created at 01:00 to the last check that finished before the merge, 01:30: 1800 seconds.
  # The suite with no runs and the check after the merge don't count; "test" ran twice.
  has "7${tab}1767222000${tab}1767225600${tab}1767229200${tab}1767232800${tab}1767243600${tab}bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb${tab}1800${tab}1${tab}0${tab}1"
  has "8${tab}1767312000${tab}1767312000${tab}1767312000${tab}-${tab}1767312600${tab}-${tab}-${tab}0${tab}1${tab}0"
  has "9${tab}1767398400${tab}1767398400${tab}1767398400${tab}-${tab}1767402000${tab}dddddddddddddddddddddddddddddddddddddddd${tab}360${tab}0${tab}0${tab}0"
  check "skips a node that isn't a PR" '[ "$(printf "%s\n" "$out" | wc -l | tr -d " ")" -eq 3 ]'
  printf '{"data":{"search":{"issueCount":1234}}}' > "$tmp/count.json"
  out=$(jq -r -f "$dir/jq/count.jq" "$tmp/count.json"); has "1234"
  printf '{"data":{"search":{"nodes":[{"number":1,"createdAt":"2026-01-01T00:00:00Z","timelineItems":{"nodes":[]}}]}}}' > "$tmp/open.json"
  out=$(jq -r -f "$dir/jq/open.jq" "$tmp/open.json"); has "1767225600"
  printf '{"total_count":5,"workflow_runs":[{"id":9,"head_sha":"aaaa","head_branch":"v1\\n","created_at":"2026-01-01T00:00:00Z","run_started_at":"2026-01-01T00:01:00Z","updated_at":"2026-06-01T00:00:00Z"}]}' > "$tmp/runs.json"
  out=$(jq -r -f "$dir/jq/total.jq" "$tmp/runs.json"); has "5"
  out=$(jq -r -f "$dir/jq/deploys.jq" "$tmp/runs.json"); has "9${tab}1767225660${tab}aaaa${tab}v1 ${tab}1"
  printf '{"jobs":[{"completed_at":"2026-01-01T00:05:00Z"},{"completed_at":"2026-01-01T00:07:00Z"},{"completed_at":null}]}' > "$tmp/jobs.json"
  out=$(jq -r -f "$dir/jq/jobs.jq" "$tmp/jobs.json"); has "1767226020"
  printf '{"jobs":[]}' > "$tmp/nojobs.json"
  out=$(jq -r -f "$dir/jq/jobs.jq" "$tmp/nojobs.json"); has "-"
  printf '[{"ref":"refs/tags/release-1"},{"ref":"refs/tags/release-2"}]' > "$tmp/tags.json"
  out=$(jq -r -f "$dir/jq/tags.jq" "$tmp/tags.json"); has "release-2"; lacks "refs/tags"
  printf '{"workflows":[{"id":42,"name":"Deploy\\nProd\\u001b[2J"}]}' > "$tmp/wf.json"
  out=$(jq -r -f "$dir/jq/workflows.jq" "$tmp/wf.json")
  has "42${tab}Deploy Prod [2J"
  check "one line per workflow" '[ "$(printf "%s\n" "$out" | wc -l | tr -d " ")" -eq 1 ]'
  printf '[{"createdAt":"2026-01-01T00:00:00Z","closedAt":"2026-01-02T00:00:00Z","stateReason":"COMPLETED"},{"createdAt":"2026-01-01T00:00:00Z","closedAt":"2026-01-01T01:00:00Z","stateReason":"NOT_PLANNED"}]' > "$tmp/issues.json"
  out=$(jq -r -f "$dir/jq/closed-issues.jq" "$tmp/issues.json")
  has "1767225600${tab}1767312000"
  lacks "1767229200"
  out=$(jq -r -f "$dir/jq/open-issues.jq" "$tmp/issues.json"); has "1767225600"
else
  echo "skip: jq filters (jq not installed)"
fi

# A repository with thirteen merged PRs, one merge commit each on main.
repo="$tmp/repo"
git init -q -b main "$repo"
cd "$repo"
git config user.email t@example.com
git config user.name t
base=1797000000
: > "$tmp/prs"
i=1
while [ "$i" -le 13 ]; do
  echo "$i" > "f$i"
  git add "f$i"
  git commit -q -m "change $i"
  sha=$(git rev-parse HEAD)
  created=$((base + i * 100000))
  commit=$((created - 1200))
  ready=$created
  [ "$i" = 3 ] && ready=$((created + 3600)) # a draft marked ready an hour later
  merged=$((ready + i * 600))               # 10, 20, ..., 130 minutes from ready
  approved=-
  [ "$i" = 1 ] && approved=$((ready + 300))
  [ "$i" = 2 ] && approved=$((ready - 300)) # approved while still a draft
  checks=300
  [ "$i" = 4 ] && checks=-                  # no checks ran
  rerun=0
  [ "$i" = 1 ] && rerun=1 && checks=840
  revert=0
  [ "$i" = 5 ] && revert=1
  cut=0
  [ "$i" = 6 ] && cut=1
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$i" "$commit" "$created" "$ready" "$approved" "$merged" "$sha" "$checks" "$rerun" "$revert" "$cut" >> "$tmp/prs"
  eval "merged_$i=$merged sha_$i=$sha"
  i=$((i + 1))
done
printf '%s\n%s\n' "$((base - 7200))" "$((base - 86400))" > "$tmp/openprs"
# Deploy runs on main, newest first as the API lists them: run 22 after PR 2 (ships PRs 1 and 2) and run 33 after PR
# 12 (ships PRs 3 to 12). PR 13 merged after the last deploy. Each run's last job finished a few minutes after it started.
printf '33\t%s\t%s\tmain\t2\n22\t%s\t%s\tmain\t1\n' "$((merged_12 + 1500))" "$sha_12" "$((merged_2 + 600))" "$sha_2" > "$tmp/deploys"
# A deploy on a commit this clone doesn't have, between runs 22 and 33: run 33 then only sets the baseline.
{ printf '33\t%s\t%s\tmain\t1\n' "$((merged_12 + 1500))" "$sha_12"
  printf '66\t%s\t%s\tmain\t1\n' "$((merged_6 + 600))" "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"
  printf '22\t%s\t%s\tmain\t1\n' "$((merged_2 + 600))" "$sha_2"; } > "$tmp/deploys-gap"
# A deploy on PR 3's commit that finished before PR 3 merged.
printf '77\t%s\t%s\tmain\t1\n' "$((merged_3 - 1200))" "$sha_3" > "$tmp/deploys-before"
# Tag runs: a release tag after PR 2, and a branch named like a release that isn't a tag.
# Six deploys, one after each even-numbered PR k, each finishing k * 10 minutes after PR k merged: two PRs a deploy.
# Per deploy, the two waits are k * 600 and that plus the gap since PR k - 1 merged (100,600 s; 97,000 for PR 3), so
# the per-deploy medians run from 50,900 s (PR 4's deploy) to 57,500 s (PR 12's); per PR the median is 53,300 s.
: > "$tmp/deploys-six"
k=12
while [ "$k" -ge 2 ]; do
  eval "m=\$merged_$k s=\$sha_$k"
  printf '1%02d\t%s\t%s\tmain\t1\n' "$k" "$((m + 300))" "$s" >> "$tmp/deploys-six"
  echo "$((m + k * 600))" > "$tmp/jobs-1$(printf %02d "$k")"
  k=$((k - 2))
done
printf '44\t%s\t%s\trelease-2\t1\n55\t%s\t%s\trelease-branch\t1\n' "$((merged_2 + 600))" "$sha_2" "$((merged_12 + 50))" "$sha_12" > "$tmp/tagdeploys"

day=$(date -u -d "@$(( $(date +%s) - 90 * 86400 ))" +%Y-%m-%d 2>/dev/null || date -u -r "$(( $(date +%s) - 90 * 86400 ))" +%Y-%m-%d)
mkdir "$tmp/bin"
: > "$tmp/calls"
cat > "$tmp/bin/gh" <<FAKE
#!/bin/sh
echo "\$*" | tr '\n' ' ' >> "$tmp/calls"
echo >> "$tmp/calls"
r=repos/acme/shop
runs="\$r/actions/workflows/202/runs?status=success&created=%3E%3D$day"
case "\$*" in
  "repo view --json nameWithOwner --jq .nameWithOwner") echo acme/shop ;;
  "repo view --json defaultBranchRef --jq .defaultBranchRef.name") echo main ;;
  "api \$r/actions/workflows?per_page=100 --paginate --jq "*"One row per workflow"*) printf '101\tCI\n202\tDeploy Prod\n' ;;
  "api graphql -f q=repo:acme/shop is:pr is:merged base:main merged:>=$day -f query="*issueCount*) echo 13 ;;
  "api graphql --paginate -f q=repo:acme/shop is:pr is:merged base:main merged:>=$day -f query="*checkSuites*"One row per merged PR"*) cat "$tmp/prs" ;;
  "api graphql --paginate -f q=repo:acme/shop is:pr is:open draft:false base:main -f query="*"One row per open PR"*) cat "$tmp/openprs" ;;
  "api \$r/actions/workflows/202 --jq "*) echo "Deploy Prod" ;;
  "api \$runs&branch=main&per_page=1 --jq .total_count") echo 2 ;;
  "api \$runs&branch=main&per_page=100 --paginate --jq "*"One row per successful deploy run"*) cat "\${FAKE_DEPLOYS:-$tmp/deploys}" ;;
  "api \$runs&per_page=1 --jq .total_count") echo 2 ;;
  "api \$runs&per_page=100 --paginate --jq "*"One row per successful deploy run"*) cat "$tmp/tagdeploys" ;;
  "api \$r/git/matching-refs/tags/release- --paginate --jq "*) printf 'release-1\nrelease-2\n' ;;
  "api \$r/actions/runs/22/jobs?per_page=100 --paginate --jq "*) echo "$((merged_2 + 900))" ;;
  "api \$r/actions/runs/33/jobs?per_page=100 --paginate --jq "*) printf '%s\n-\n%s\n' "$((merged_12 + 1600))" "$((merged_12 + 1800))" ;;
  "api \$r/actions/runs/44/jobs?per_page=100 --paginate --jq "*) echo "$((merged_2 + 900))" ;;
  "api \$r/actions/runs/66/jobs?per_page=100 --paginate --jq "*) echo "$((merged_6 + 900))" ;;
  "api \$r/actions/runs/77/jobs?per_page=100 --paginate --jq "*) echo "$((merged_3 - 900))" ;;
  "api \$r/actions/runs/1"[01][0-9]"/jobs?per_page=100 --paginate --jq "*) id=\${2#\$r/actions/runs/}; cat "$tmp/jobs-\${id%%/*}" ;;
  "label list --limit 1000 --json name --jq "*) printf 'bug\nenhancement\n' ;;
  "issue list --state closed --label bug --search closed:>=$day --limit 1000 --json createdAt,closedAt,stateReason --jq "*"COMPLETED"*) printf '%s\t%s\n' 1797000000 1797086400 ;;
  "issue list --state open --label bug --limit 1000 --json createdAt --jq "*) printf '%s\n' 1796900000 ;;
  *"workflows/999"*) echo "HTTP 404: Not Found" >&2; exit 1 ;;
  *) echo "UNEXPECTED" >> "$tmp/calls"; echo "fake gh: unexpected call" >&2; exit 1 ;;
esac
FAKE
chmod +x "$tmp/bin/gh"
run() { PATH="$tmp/bin:$PATH" sh "$dir/measure.sh" "$@"; }

name="workflows"
out=$(run --list-workflows)
has "202${tab}Deploy Prod"

name="full run"
: > "$tmp/calls"
out=$(run --deploy-workflow 202 --per-pr)
has "for the 13 PRs merged into main"
has "| ready-to-merged | PR opened, or marked ready, to merged | 1h 10m | 30m to 1h 50m | 1h 40m | 13 |"
has "| commit-to-ready | First commit's author date to PR opened, or marked ready | 20m | 20m to 20m | 20m | 13 |"
has "| ready-to-approved | PR opened, or marked ready, to the last approval by a person before the merge | too few to tell | | | 1 |"
has "| checks | First check suite created to last check finished on the PR's final commit, before the merge | 5m | 5m to 5m | 5m | 12 |"
has "| #1 | 10m | 14m | 1d 4h |"
has "| #2 | 20m | 5m | 15m |"
has "| #4 | 40m | - |"
has "| #13 | 2h 10m | 5m | waiting |"
has "- merged, not yet deployed: 1"
has "- PRs ready for review: 2"
has "- \"bug\" issues: 1"
has "Successful deploys of \"Deploy Prod\" on main: 2."
has "PRs where a check ran more than once on the final commit: 1 of 13."
has "Reverted-change PRs: 1 of 13"
has "These aren't DORA's metrics."
has "1 of 13 PRs had more, so their checks may read short."
has "| merged-to-deployed | Merged to the last job of the first successful \"Deploy Prod\" run on main that contains it | 4d 2h | too few for a range | 7d 0h | 12 PRs, 2 deploys |"
has "Deploy runs that were re-run: 1. Their times follow the latest attempt."
has "Verdict: can't name the longest window. merged-to-deployed has too few deploys for a range."
lacks "Release unknown"
check "made no unexpected gh call" '! grep -q UNEXPECTED "$tmp/calls"'

name="capped deploys"
out=$(CRAFT_MAX_DEPLOYS=1 run --deploy-workflow 202)
has "Only the newest 1 deploys were timed."
has "Release unknown for 12 of 13 PRs"
has "| merged-to-deployed | Merged to the last job of the first successful \"Deploy Prod\" run on main that contains it | no data | | | 0 |"

name="deploy on a missing commit"
out=$(FAKE_DEPLOYS="$tmp/deploys-gap" run --deploy-workflow 202 --per-pr)
has "Deploy runs on commits this clone doesn't have: 1."
has "| #2 | 20m | 5m | 15m |"
has "| #7 | 1h 10m | 5m | unknown |"
has "Release unknown for 10 of 13 PRs"

name="deployed before the merge"
out=$(FAKE_DEPLOYS="$tmp/deploys-before" run --deploy-workflow 202 --per-pr)
has "| #3 | 30m | 5m | before merge |"
has "PRs deployed before their merge: 1,"

name="per-deploy range"
out=$(FAKE_DEPLOYS="$tmp/deploys-six" run --deploy-workflow 202)
has "| merged-to-deployed | Merged to the last job of the first successful \"Deploy Prod\" run on main that contains it | 14h 48m | 14h 8m to 15h 58m | 1d 5h | 12 PRs, 6 deploys |"
has "Verdict: the longest window is merged-to-deployed."

name="tag deploys"
: > "$tmp/calls"
out=$(run --deploy-workflow 202 --deploy-tag-prefix release-)
has "Successful deploys of \"Deploy Prod\" on tags starting \"release-\": 1."
has "- merged, not yet deployed: 11"
check "a branch named like a tag doesn't count" '! grep -q "runs/55/jobs" "$tmp/calls"'
check "made no unexpected gh call" '! grep -q UNEXPECTED "$tmp/calls"'

name="no deploy workflow"
out=$(run)
has "unknown: no deploy workflow given"
has "| commit-to-merged |"
has "Verdict: the longest window is ready-to-merged."

name="label that doesn't exist"
out=$(run --incident-label nope)
has "There is no \"nope\" label, so bugs weren't measured."
lacks "issue-opened-to-closed"

name="bad input"
code=0; run --days x >/dev/null 2>&1 || code=$?; check "refuses --days x" '[ "$code" -eq 2 ]'
code=0; run --days 010 >/dev/null 2>&1 || code=$?; check "refuses a leading zero" '[ "$code" -eq 2 ]'
code=0; run --days >/dev/null 2>&1 || code=$?; check "refuses a missing value" '[ "$code" -eq 2 ]'
code=0; run --deploy-workflow 'Deploy $(touch pwned)' >/dev/null 2>&1 || code=$?
check "refuses a workflow name in place of an ID" '[ "$code" -eq 2 ] && [ ! -e pwned ]'
code=0; run --deploy-workflow 202 --deploy-tag-prefix 'v$(x)' >/dev/null 2>&1 || code=$?
check "refuses a prefix with shell characters" '[ "$code" -eq 2 ]'
code=0; run --incident-label "$(printf 'bug\nfake')" >/dev/null 2>&1 || code=$?; check "refuses a label with a line break" '[ "$code" -eq 2 ]'
code=0; out=$(run --deploy-workflow 999 2>&1) || code=$?
check "fails loudly on an unknown workflow" '[ "$code" -eq 1 ]'
has "Couldn't read workflow 999"

[ "$failures" -eq 0 ] || { echo "$failures failed"; exit 1; }
echo "all passed"
