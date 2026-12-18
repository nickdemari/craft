# Tag names, without "refs/tags/".
.[] | .ref | sub("^refs/tags/"; "")
