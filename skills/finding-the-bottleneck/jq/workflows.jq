# One row per workflow: numeric ID, then its name with control characters replaced, cut at 80 characters.
.workflows[] | [ .id, ((.name // "") | gsub("[\u0000-\u001f\u007f]"; " ") | .[0:80]) ] | @tsv
