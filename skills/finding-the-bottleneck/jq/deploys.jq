# One row per successful deploy run: run ID, started, commit, the branch or tag it ran on (control characters
# replaced), attempt.
.workflow_runs[] | [ .id, ((.run_started_at // .created_at) | fromdateiso8601), (.head_sha // "-"),
  ((.head_branch // "") | gsub("[\u0000-\u001f\u007f]"; " ") | .[0:100]), (.run_attempt // 1) ] | @tsv
