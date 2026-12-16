# Security

## What the plugin does on your machine

- At session start, `sed` prints `skills/using-craft/SKILL.md`, and `hooks/session-start.sh` reads the titles of
  decision records in `docs/decisions/`, `docs/adr/` and `doc/adr/` folders up to five levels down. It skips a record
  that is a symlink, makes no network calls, writes nothing and always exits 0.
- A record's title reaches Claude's context, so the script treats it as untrusted text. It takes only the first `# `
  heading outside front matter and code fences, at most 100 bytes. It drops control characters and invisible Unicode,
  and stops the whole output at 9,000 bytes. A record can still say something misleading in plain words: records are
  part of your repository and need the same review as its code.
- `craft:choosing` publishes its page to your claude.ai account, private unless you share it, or writes a local HTML
  file where it can't. It and `craft:reviewer` read public documentation. They send nothing from your project.
- `craft:recording` writes records in the app's records folder and commits nothing.

## Reporting a problem

Open an issue with what happened and what you expected. For anything you'd rather not post publicly, use the contact
page at [demarily.dev/contact](https://demarily.dev/contact/).
