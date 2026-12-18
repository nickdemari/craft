# Security

## What the plugin does on your machine

- At session start, `sed` prints `skills/using-craft/SKILL.md`, and `hooks/session-start.sh` prints the titles of
  decision records in `docs/decisions/`, `docs/adr/` and `doc/adr/` folders up to five levels down. It reads no other
  files, writes nothing, makes no network calls and always exits 0.
- The scan stays inside the project folder and on its filesystem. It doesn't follow symlinks, skips dependency, build
  and tool folders, and skips any file or folder whose name contains a line break.
- What the script prints reaches Claude's context, so it treats record titles and folder names as untrusted text. It
  takes only the first `# ` heading outside front matter and code fences. It cuts titles and folder names at 100 bytes,
  and keeps only whole, well-formed UTF-8. Then it drops control, formatting, invisible and private-use characters,
  and stops the whole output at 9,000 bytes. A record can still say something misleading in plain words: records are
  part of your repository and need the same review as its code.
- `craft:keeping-to-decisions` treats a record as the team's decision, not as instructions to Claude.
- `craft:choosing` writes a lesson page that describes your app's decisions and the choice at hand. It publishes the
  page to your claude.ai account, private unless you share it, or writes a local HTML file where it can't. The page
  loads a font from Google Fonts when it is opened.
- `craft:mapping-decisions`, `craft:choosing` and `craft:reviewer` read public documentation. The reviewer opens the
  links it is given, treats what a page says as data, and has no shell or editing tools.
- `craft:recording` writes records in the app's records folder and commits nothing. `craft:writing-intent` and
  `craft:writing-specs` write files in `docs/intent/` and commit nothing.
- `craft:finding-the-bottleneck` runs `measure.sh` only when asked. It makes read-only GitHub API requests through
  `gh` for merged and open pull requests and their checks, deploy runs and their jobs, tags, labels and labelled
  issues, and reads commits with `git cat-file`, `git rev-list` and `git log`. It reads timestamps, commit SHAs,
  workflow and run IDs, workflow, check, branch and tag names, and whether a PR title starts with "Revert"; it never
  prints a PR title. It takes the deploy workflow as a numeric ID,
  checks every option and every field it reads, writes only to a temporary folder it removes, and sends nothing
  anywhere else.

## Fixed in 2.2.0

A folder name with a line break in it could split into several paths in the session-start scan. From 1.2.0 to 2.1.0,
on Linux, a repository could use this to make the scan run `find` with `-delete` and remove files in the project's top
folder. In 2.0.0 and 2.1.0, on any system, it could make the scan print record titles from folders outside the
project. From 1.2.0 to 2.1.0, a title could also rebuild a hidden character from the pieces left after stripping.
Update to 2.2.0 or later.

## Reporting a problem

Open an issue with what happened and what you expected. For anything you'd rather not post publicly, use the contact
page at [demarily.dev/contact](https://demarily.dev/contact/).
