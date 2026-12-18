# One row per merged PR: number, first commit (author date), opened, ready for review, last approval by a person at or
# before the merge ("-" if none), merged, merge commit, checks (seconds from the first check suite created to the last
# check finished on the final commit, before the merge, or "-"), 1 if a check ran more than once in a suite, 1 if the title
# starts with "Revert", 1 if the commit had more check suites or checks than the query reads.
.data.search.nodes[] | select(.number != null) | (.mergedAt | fromdateiso8601) as $m |
[ .last.nodes[0].commit.checkSuites.nodes[]?
  | select(any(.checkRuns.nodes[]?; .startedAt != null and (.startedAt | fromdateiso8601) <= $m)) ] as $suites |
([ $suites[].createdAt | fromdateiso8601 ] | min) as $start |
([ $suites[].checkRuns.nodes[] | select(.completedAt != null) | .completedAt | fromdateiso8601 | select(. <= $m) ] | max) as $end |
# A rerun is a check name that appears twice in one suite; the same name in two suites is two workflows, not a rerun.
([ $suites[] | [ .checkRuns.nodes[] | select(.startedAt != null and (.startedAt | fromdateiso8601) <= $m) | .name ]
   | (length > (unique | length)) ] | any) as $rerun |
[ .number,
  ((.first.nodes[0].commit.authoredDate // .createdAt) | fromdateiso8601),
  (.createdAt | fromdateiso8601),
  ((.timelineItems.nodes[0].createdAt // .createdAt) | fromdateiso8601),
  ([ .reviews.nodes[] | select((.author.__typename // "") != "Bot" and ((.author.login // "") | endswith("[bot]") | not))
     | .submittedAt | fromdateiso8601 | select(. <= $m) ] | max // "-"),
  $m,
  (.mergeCommit.oid // "-"),
  (if $start != null and $end != null and $end >= $start then $end - $start else "-" end),
  (if $rerun then 1 else 0 end),
  (if ((.title // "") | startswith("Revert")) then 1 else 0 end),
  (.last.nodes[0].commit.checkSuites as $cs
    | if $cs == null then 0
      elif ($cs.totalCount // 0) > ($cs.nodes | length) or any($cs.nodes[]?; (.checkRuns.totalCount // 0) > (.checkRuns.nodes | length))
      then 1 else 0 end) ] | @tsv
