#!/bin/sh
# How long each window from first commit to production took, from this repository's own history. Reads pull requests
# and their checks, deploy runs and their jobs, tags, labels and issues through gh (read-only requests), and commits
# through git. It reads timestamps, commit SHAs, workflow and run IDs, workflow, branch and tag names, check names, and
# whether a PR title starts with "Revert". It never prints a PR title, writes only to a temporary folder it removes,
# and changes nothing on GitHub.
#
#   measure.sh --list-workflows
#   measure.sh [--days N] [--deploy-workflow ID [--deploy-tag-prefix PREFIX]] [--incident-label LABEL] [--per-pr]
set -u
export LC_ALL=C

days=90
min=10
max_deploys=${CRAFT_MAX_DEPLOYS:-300}
deploy=""
prefix=""
label=bug
list=0
perpr=0
need() { [ $# -ge 2 ] || { echo "$1 needs a value." >&2; exit 2; }; }
while [ $# -gt 0 ]; do
  case $1 in
  --days) need "$@"; days=$2; shift 2 ;;
  --deploy-workflow) need "$@"; deploy=$2; shift 2 ;;
  --deploy-tag-prefix) need "$@"; prefix=$2; shift 2 ;;
  --incident-label) need "$@"; label=$2; shift 2 ;;
  --list-workflows) list=1; shift ;;
  --per-pr) perpr=1; shift ;;
  *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done
whole() { case $1 in '' | 0* | *[!0-9]*) return 1 ;; esac; }
whole "$max_deploys" || { echo "CRAFT_MAX_DEPLOYS takes a whole number." >&2; exit 2; }
whole "$days" || { echo "--days takes a whole number above zero, with no leading zero." >&2; exit 2; }
[ -z "$deploy" ] || whole "$deploy" ||
  { echo "--deploy-workflow takes the workflow's numeric ID from --list-workflows." >&2; exit 2; }
[ -z "$prefix" ] || [ -n "$deploy" ] || { echo "--deploy-tag-prefix goes with --deploy-workflow." >&2; exit 2; }
case $prefix in *[!A-Za-z0-9._/-]*) echo "--deploy-tag-prefix takes letters, digits and . _ / - only." >&2; exit 2 ;; esac
case $label in '' | *[[:cntrl:]]*) echo "--incident-label needs a name with no control characters." >&2; exit 2 ;; esac
shown_label=$(printf '%s' "$label" | cut -c1-50)

here=$(cd "$(dirname "$0")" && pwd)
jq() { cat "$here/jq/$1.jq"; }
tab=$(printf '\t')
command -v gh >/dev/null 2>&1 || { echo "This needs the GitHub CLI (gh), signed in." >&2; exit 1; }
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT INT TERM HUP
: > "$tmp/err"
fail() { echo "$1" >&2; sed -n 1,3p "$tmp/err" >&2; exit 1; }

repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner 2>"$tmp/err") || fail "Couldn't read the repository with gh."
case $repo in */*) ;; *) fail "gh returned an unexpected repository name." ;; esac

if [ "$list" = 1 ]; then
  gh api "repos/$repo/actions/workflows?per_page=100" --paginate --jq "$(jq workflows)" 2>"$tmp/err" ||
    fail "Couldn't list workflows."
  exit 0
fi

branch=$(gh repo view --json defaultBranchRef --jq .defaultBranchRef.name 2>"$tmp/err") ||
  fail "Couldn't read the default branch."
case $branch in '' | -* | *[!A-Za-z0-9._/-]*) fail "Unexpected default branch name." ;; esac
now=$(date +%s)
since=$((now - days * 86400))
sinceday=$(date -u -d "@$since" +%Y-%m-%d 2>/dev/null || date -u -r "$since" +%Y-%m-%d)
notes="$tmp/notes"
: > "$notes"

# Pull requests. Search returns at most 1,000 results, so the count is read first.
search() { # query, fields, jq file
  gh api graphql --paginate -f q="$1" -f query="
query(\$q: String!, \$endCursor: String) {
  search(query: \$q, type: ISSUE, first: 25, after: \$endCursor) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { $2 } }
  }
}" --jq "$(jq "$3")"
}
merged_fields='number title createdAt mergedAt mergeCommit { oid }
  first: commits(first: 1) { nodes { commit { authoredDate } } }
  last: commits(last: 1) { nodes { commit { checkSuites(first: 10) { totalCount nodes { createdAt
    checkRuns(first: 30, filterBy: { checkType: ALL }) { totalCount nodes { name startedAt completedAt } } } } } } }
  timelineItems(itemTypes: [READY_FOR_REVIEW_EVENT], last: 1) { nodes { ... on ReadyForReviewEvent { createdAt } } }
  reviews(states: APPROVED, last: 20) { nodes { submittedAt author { __typename login } } }'
open_fields='number createdAt
  timelineItems(itemTypes: [READY_FOR_REVIEW_EVENT], last: 1) { nodes { ... on ReadyForReviewEvent { createdAt } } }'
mq="repo:$repo is:pr is:merged base:$branch merged:>=$sinceday"
total=$(gh api graphql -f q="$mq" -f query='query($q: String!) { search(query: $q, type: ISSUE, first: 1) { issueCount } }' \
  --jq "$(jq count)" 2>"$tmp/err") || fail "Couldn't search merged pull requests."
search "$mq" "$merged_fields" merged > "$tmp/prs" 2>"$tmp/err" || fail "Couldn't read merged pull requests."
prs=$(wc -l < "$tmp/prs" | tr -d ' ')
[ "$total" -le "$prs" ] 2>/dev/null ||
  echo "GitHub search returns at most 1,000 results: $prs of $total merged PRs were read. Use a smaller --days." >> "$notes"
search "repo:$repo is:pr is:open draft:false base:$branch" "$open_fields" open > "$tmp/open" 2>"$tmp/err" ||
  fail "Couldn't read open pull requests."

# Successful runs of the deploy workflow: on the default branch, or on tags that start with the prefix. Each run's
# finish is when its last job finished; a run's own updated time moves long after it ends.
: > "$tmp/deploys"
truncated=0
deploy_reruns=0
deploy_name=""
where=$branch
[ -z "$prefix" ] || where="tags starting \"$prefix\""
if [ -n "$deploy" ]; then
  deploy_name=$(gh api "repos/$repo/actions/workflows/$deploy" --jq '.name | gsub("[\u0000-\u001f\u007f]"; " ") | .[0:80]' \
    2>"$tmp/err") || fail "Couldn't read workflow $deploy. Check the ID with --list-workflows."
  d_url="repos/$repo/actions/workflows/$deploy/runs?status=success&created=%3E%3D$sinceday"
  [ -n "$prefix" ] || d_url="$d_url&branch=$branch"
  d_total=$(gh api "$d_url&per_page=1" --jq "$(jq total)" 2>"$tmp/err") || fail "Couldn't read deploy runs."
  gh api "$d_url&per_page=100" --paginate --jq "$(jq deploys)" > "$tmp/deploys.raw" 2>"$tmp/err" ||
    fail "Couldn't read deploy runs."
  [ "$d_total" -le 1000 ] 2>/dev/null || {
    truncated=1
    echo "GitHub lists at most 1,000 filtered runs: deploys are read from the newest 1,000 of $d_total." >> "$notes"; }
  if [ -n "$prefix" ]; then
    gh api "repos/$repo/git/matching-refs/tags/$prefix" --paginate --jq "$(jq tags)" > "$tmp/tags" 2>"$tmp/err" ||
      fail "Couldn't read tags."
    awk -F "$tab" 'NR == FNR { t[$0] = 1; next } ($4 in t)' "$tmp/tags" "$tmp/deploys.raw" > "$tmp/deploys.kept"
  else
    cp "$tmp/deploys.raw" "$tmp/deploys.kept"
  fi
  sort -t "$tab" -k2,2n "$tmp/deploys.kept" | tail -n "$max_deploys" > "$tmp/deploys.sorted"
  [ "$(wc -l < "$tmp/deploys.kept")" -le "$max_deploys" ] || {
    truncated=1
    echo "Only the newest $max_deploys deploys were timed. Use a smaller --days." >> "$notes"; }
  while IFS="$tab" read -r id started sha ref attempt; do
    case $id$started in *[!0-9]* | '') continue ;; esac
    [ "${attempt:-1}" = 1 ] || deploy_reruns=$((deploy_reruns + 1))
    gh api "repos/$repo/actions/runs/$id/jobs?per_page=100" --paginate --jq "$(jq jobs)" > "$tmp/jobs" 2>"$tmp/err" ||
      fail "Couldn't read the jobs of deploy run $id."
    done_at=$(grep -E '^[0-9]+$' "$tmp/jobs" | sort -n | tail -n 1)
    case $done_at in '' | *[!0-9]*) continue ;; esac
    printf '%s\t%s\n' "$done_at" "$sha" >> "$tmp/deploys"
  done < "$tmp/deploys.sorted"
  [ "$deploy_reruns" -eq 0 ] ||
    echo "Deploy runs that were re-run: $deploy_reruns. Their times follow the latest attempt." >> "$notes"
fi

# Issues with the label: closed as completed in the window, and still open. A label that doesn't exist is said so.
gh label list --limit 1000 --json name --jq "$(jq labels)" > "$tmp/labels" 2>"$tmp/err" || fail "Couldn't read labels."
: > "$tmp/issues"
: > "$tmp/open-issues"
has_label=0
LABEL=$label awk 'BEGIN { l = ENVIRON["LABEL"] } $0 == l { f = 1 } END { exit !f }' "$tmp/labels" && has_label=1
if [ "$has_label" = 1 ]; then
  gh issue list --state closed --label "$label" --search "closed:>=$sinceday" --limit 1000 \
    --json createdAt,closedAt,stateReason --jq "$(jq closed-issues)" > "$tmp/issues" 2>"$tmp/err" ||
    fail "Couldn't read closed issues labelled \"$shown_label\"."
  gh issue list --state open --label "$label" --limit 1000 --json createdAt --jq "$(jq open-issues)" \
    > "$tmp/open-issues" 2>"$tmp/err" || fail "Couldn't read open issues labelled \"$shown_label\"."
  [ "$(wc -l < "$tmp/open-issues")" -lt 1000 ] || echo "Open issues: only the first 1,000 were read." >> "$notes"
else
  echo "There is no \"$shown_label\" label, so bugs weren't measured. Pass the right one with --incident-label." >> "$notes"
fi

hex40() { [ ${#1} -eq 40 ] && case $1 in *[!0-9a-f]*) return 1 ;; esac; }
digits() { case $1 in '' | *[!0-9]*) return 1 ;; esac; }

# Which deploy first shipped each commit: walk the deploys oldest first, once, one rev-list each. When earlier deploys
# weren't read (a cap) or a deploy's commit is missing, the next deploy only sets the baseline: what it shipped could
# have shipped earlier, so those merges count as unknown.
: > "$tmp/shipped"
missing=0
if [ -s "$tmp/deploys" ]; then
  prev=""
  need_base=$truncated
  while IFS="$tab" read -r at sha; do
    digits "$at" && hex40 "$sha" || continue
    git cat-file -e "$sha^{commit}" 2>/dev/null || { missing=$((missing + 1)); need_base=1; continue; }
    if [ "$need_base" = 1 ]; then prev=$sha; need_base=0; continue; fi
    if [ -n "$prev" ]; then git rev-list "$sha" "^$prev" 2>/dev/null
    else git rev-list --since="$sinceday 00:00:00 +0000" "$sha" 2>/dev/null; fi |
      awk -v t="$at" '{ print $1 "\t" t }' >> "$tmp/shipped"
    prev=$sha
  done < "$tmp/deploys"
  [ "$missing" -eq 0 ] ||
    echo "Deploy runs on commits this clone doesn't have: $missing. Run git fetch for a fuller count." >> "$notes"
fi
last_deploy=$(awk -F "$tab" '$1 > m { m = $1 } END { print m }' "$tmp/deploys")

: > "$tmp/samples"
: > "$tmp/perpr"
: > "$tmp/waiting"
: > "$tmp/bydeploy"
before_merge=0
reverts=0
reruns=0
release_unknown=0
capped=0
while IFS="$tab" read -r num commit created ready approved merged merge checks rerun revert cut; do
  digits "$num" && digits "$commit" && digits "$ready" && digits "$merged" || continue
  hex40 "$merge" || merge=-
  echo "ready-to-merged$tab$((merged - ready))" >> "$tmp/samples"
  [ "$commit" -le "$ready" ] && echo "commit-to-ready$tab$((ready - commit))" >> "$tmp/samples"
  if digits "$approved"; then
    a=$((approved - ready))
    [ "$a" -lt 0 ] || echo "ready-to-approved$tab$a" >> "$tmp/samples"
  fi
  digits "$checks" && echo "checks$tab$checks" >> "$tmp/samples" || checks=-
  [ "$rerun" = 1 ] && reruns=$((reruns + 1))
  [ "$cut" = 1 ] && capped=$((capped + 1))
  if [ "$revert" = 1 ]; then
    reverts=$((reverts + 1))
  elif [ "$merge" != - ] && git log -1 --format=%s "$merge" 2>/dev/null | grep -q '^Revert '; then
    reverts=$((reverts + 1))
  fi
  dep=-
  if [ -n "$deploy" ]; then
    at=""
    [ "$merge" = - ] || at=$(awk -F "$tab" -v s="$merge" '$1 == s { print $2; exit }' "$tmp/shipped")
    if [ -n "$at" ] && [ "$at" -ge "$merged" ]; then
      dep=$((at - merged))
      echo "merged-to-deployed$tab$dep" >> "$tmp/samples"
      echo "merged-to-deployed$tab$at$tab$dep" >> "$tmp/bydeploy"
      if [ "$commit" -le "$at" ]; then
        echo "commit-to-deployed$tab$((at - commit))" >> "$tmp/samples"
        echo "commit-to-deployed$tab$at$tab$((at - commit))" >> "$tmp/bydeploy"
      fi
    elif [ -n "$at" ]; then
      dep="before merge"
      before_merge=$((before_merge + 1))
    elif [ -n "$last_deploy" ] && [ "$merged" -gt "$last_deploy" ]; then
      dep=waiting
      echo "$merged" >> "$tmp/waiting"
    else
      dep=unknown
      release_unknown=$((release_unknown + 1))
    fi
  else
    [ "$commit" -le "$merged" ] && echo "commit-to-merged$tab$((merged - commit))" >> "$tmp/samples"
  fi
  echo "$num$tab$((merged - ready))$tab$checks$tab$dep" >> "$tmp/perpr"
done < "$tmp/prs"
awk -F "$tab" '$1 ~ /^[0-9]+$/ && $2 ~ /^[0-9]+$/ && $2 >= $1 { print "issue-opened-to-closed" FS ($2 - $1) }' \
  "$tmp/issues" >> "$tmp/samples"

# PRs shipped by one deploy share its finish time, so the deploy windows' ranges use one value per deploy: the median
# of its PRs.
sort -t "$tab" -k1,1 -k2,2n -k3,3n "$tmp/bydeploy" | awk -F "$tab" '
  function out() { if (n) print w ".by-deploy" FS ((n % 2) ? v[(n + 1) / 2] : int((v[n / 2] + v[n / 2 + 1]) / 2)) }
  $1 FS $2 != key { out(); key = $1 FS $2; w = $1; n = 0 }
  { v[++n] = $3 }
  END { out() }' >> "$tmp/samples"
sort -t "$tab" -k1,1 -k2,2n "$tmp/samples" | awk -f "$here/stats.awk" > "$tmp/stats"

human() { # rounded to the nearest minute under a day, the nearest hour above
  case $1 in '' | *[!0-9]*) printf '%s' "$1"; return ;; esac
  awk -v s="$1" 'BEGIN {
    m = int((s + 30) / 60)
    if (m < 60) printf "%dm", m
    else if (m < 1440) printf "%dh %dm", int(m / 60), m % 60
    else { h = int((s + 1800) / 3600); printf "%dd %dh", int(h / 24), h % 24 } }'
}
row() { # window, what it measures; the range of a deploy window comes from one value per deploy
  line=$(awk -F "$tab" -v w="$1" '$1 == w' "$tmp/stats")
  if [ -z "$line" ]; then printf '| %s | %s | no data | | | 0 |\n' "$1" "$2"; return; fi
  n=$(echo "$line" | cut -f2)
  if [ "$n" -lt "$min" ]; then printf '| %s | %s | too few to tell | | | %s |\n' "$1" "$2" "$n"; return; fi
  r=$line
  count=$n
  case $1 in *-deployed)
    r=$(awk -F "$tab" -v w="$1.by-deploy" '$1 == w' "$tmp/stats")
    count="$n PRs, $(echo "$r" | cut -f2) deploys" ;;
  esac
  lo=$(echo "$r" | cut -f5)
  if [ -z "$r" ] || [ "$lo" = - ]; then range="too few for a range"
  else range="$(human "$lo") to $(human "$(echo "$r" | cut -f6)")"; fi
  printf '| %s | %s | %s | %s | %s | %s |\n' "$1" "$2" "$(human "$(echo "$line" | cut -f3)")" "$range" \
    "$(human "$(echo "$line" | cut -f4)")" "$count"
}
ages() { # label, file of start times
  awk -v now="$now" '$1 ~ /^[0-9]+$/ { print now - $1 }' "$2" | sort -n > "$tmp/ages"
  n=$(wc -l < "$tmp/ages" | tr -d ' ')
  if [ "$n" -eq 0 ]; then echo "$1: none"; return; fi
  echo "$1: $n, median age $(human "$(sed -n "$(((n + 1) / 2))p" "$tmp/ages")"), oldest $(human "$(tail -n 1 "$tmp/ages")")"
}

echo "Elapsed time in $repo, for the $prs PRs merged into $branch since $sinceday ($days days)."
echo "Elapsed is clock time, nights and weekends included. History can't tell waiting from working inside a window."
echo "Range is a 95% confidence range for the median."
echo
echo "| Window | Measures | Median | Range | 75th percentile | Count |"
echo "|---|---|---|---|---|---|"
row commit-to-ready "First commit's author date to PR opened, or marked ready"
row ready-to-merged "PR opened, or marked ready, to merged"
row ready-to-approved "PR opened, or marked ready, to the last approval by a person before the merge"
row checks "First check suite created to last check finished on the PR's final commit, before the merge"
if [ -n "$deploy" ]; then
  row merged-to-deployed "Merged to the last job of the first successful \"$deploy_name\" run on $where that contains it"
  row commit-to-deployed "First commit's author date to that deploy"
else
  echo "| merged-to-deployed | Merged to live | unknown: no deploy workflow given | | | |"
  row commit-to-merged "First commit's author date to merged"
fi
[ "$has_label" = 0 ] || row issue-opened-to-closed "\"$shown_label\" issue opened to closed as completed"
echo
echo "Still open now:"
ages "- PRs ready for review" "$tmp/open"
[ -z "$deploy" ] || ages "- merged, not yet deployed" "$tmp/waiting"
[ "$has_label" = 0 ] || ages "- \"$shown_label\" issues" "$tmp/open-issues"
echo
if [ -n "$deploy" ]; then
  echo "Successful deploys of \"$deploy_name\" on $where: $(wc -l < "$tmp/deploys" | tr -d ' ')."
  [ "$release_unknown" -eq 0 ] ||
    echo "Release unknown for $release_unknown of $prs PRs: no deploy read that first shipped the merge commit."
  [ "$before_merge" -eq 0 ] ||
    echo "PRs deployed before their merge: $before_merge, from a tag or branch cut before the PR merged."
fi
echo "PRs where a check ran more than once on the final commit: $reruns of $prs."
echo "Reverted-change PRs: $reverts of $prs (title or merge commit subject starts with \"Revert\")."
echo "Not measured: Plan and Design need a tracker, or intent and spec files with history. A commit-to-ready near zero"
echo "means the commits land at the end of the work, so the time spent building isn't visible, not that it was fast."
echo "These aren't DORA's metrics. DORA's lead time ends in production, its change fail rate counts failed"
echo "deployments, and its recovery time starts at a failed deployment."
[ "$capped" -eq 0 ] ||
  echo "Checks were read up to 10 suites and 30 checks a suite; $capped of $prs PRs had more, so their checks may read short."
cat "$notes"
echo
# Name a longest window only among windows that don't overlap, with at least two measured, and only when the longest
# one's range sits above every other's.
awk -F "$tab" -v m="$min" -v d="$deploy" '
  $1 == "merged-to-deployed.by-deploy" { blo = $5; bhi = $6 }
  ($1 == "commit-to-ready" || $1 == "ready-to-merged" || (d != "" && $1 == "merged-to-deployed")) && $2 >= m {
    c++; cw[c] = $1; cmed[c] = $3; clo[c] = $5; chi[c] = $6 }
  END {
    for (i = 1; i <= c; i++) if (cw[i] == "merged-to-deployed") { clo[i] = blo; chi[i] = bhi }
    if (c < 2) { print "Verdict: too few windows measured to name the longest one."; exit }
    b = 1; for (i = 2; i <= c; i++) if (cmed[i] > cmed[b]) b = i
    for (i = 1; i <= c; i++) if (clo[i] == "" || clo[i] == "-") {
      print "Verdict: can'"'"'t name the longest window. " cw[i] " has too few deploys for a range."; exit }
    for (i = 1; i <= c; i++) if (i != b && chi[i] >= clo[b]) {
      print "Verdict: can'"'"'t name the longest window. The ranges for " cw[b] " and " cw[i] " overlap."; exit }
    print "Verdict: the longest window is " cw[b] ". Its range sits above every other window'"'"'s." }' "$tmp/stats"

if [ "$perpr" = 1 ]; then
  echo
  echo "| PR | Ready to merged | Checks | Merged to deployed |"
  echo "|---|---|---|---|"
  while IFS="$tab" read -r num rtm c dep; do
    printf '| #%s | %s | %s | %s |\n' "$num" "$(human "$rtm")" "$(human "$c")" "$(human "$dep")"
  done < "$tmp/perpr"
fi
