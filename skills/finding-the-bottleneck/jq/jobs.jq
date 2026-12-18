# When the run's last job finished, or "-".
[ .jobs[]? | select(.completed_at != null) | .completed_at | fromdateiso8601 ] | max // "-"
