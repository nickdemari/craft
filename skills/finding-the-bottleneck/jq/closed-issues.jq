# One row per issue closed as completed: opened, closed.
.[] | select(.stateReason == "COMPLETED") | [ (.createdAt | fromdateiso8601), (.closedAt | fromdateiso8601) ] | @tsv
