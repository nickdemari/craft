#!/usr/bin/env python3
"""craft's dirty-tree guard: a Claude Code PreToolUse hook for the Bash tool.

Before Claude runs a shell command, this parses it and finds git invocations that would discard work that exists
nowhere else: uncommitted edits, untracked or ignored files, or stash entries. When one would actually lose something,
it asks the user to approve the command instead of letting it run. Everything else passes untouched.

It is a guard against honest mistakes, not a security boundary: aliases, scripts, `eval` and variables that build a
command at run time are not followed. See SECURITY.md.

Input: the hook payload as JSON on stdin. Output: a PreToolUse decision as JSON on stdout, or nothing to allow.
Standard library only; Python 3.8+.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Iterator, List, Optional, Sequence

GIT_TIMEOUT_SECONDS = 4

# Tokens that end one simple command and start the next.
SEPARATORS = {";", "&&", "||", "|", "&", "\n", "(", ")", "{", "}", "|&", ";;"}
# Wrappers that run the command after them.
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "sudo", "doas", "nice", "env", "xargs"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
# git's global options that take a separate value.
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
STASH_REF = "refs/stash"


@dataclass
class Risk:
    """A git invocation that may discard work, and how to check whether it would."""

    summary: str
    # What to look for: "tracked", "untracked", "ignored", "stash", or "unknown" (could not tell; ask).
    checks: List[str]
    paths: List[str] = field(default_factory=list)
    cwd: str = "."


@dataclass
class Decision:
    decision: str  # "ask" or "allow"
    reason: str


# ---------------------------------------------------------------------------------------------------------------------
# Tokenizing


def tokenize(command: str) -> List[str]:
    """Shell words and operators. Newlines become separators. On unbalanced quotes, falls back to whitespace."""
    lexer = shlex.shlex(command.replace("\n", " \n "), posix=True, punctuation_chars=";&|(){}")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = "#"
    try:
        return list(lexer)
    except ValueError:
        # Unbalanced quotes: still find the operators, so `git reset --hard; echo 'oops` is checked.
        tokens: List[str] = []
        for part in re.split(r"(&&|\|\||;|\||&|\n|\(|\))", command):
            tokens += [part] if part in SEPARATORS else part.split()
        return tokens


def segments(tokens: Sequence[str]) -> Iterator[List[str]]:
    current: List[str] = []
    for token in tokens:
        if token in SEPARATORS or (token and set(token) <= set(";&|(){}\n")):
            if current:
                yield current
            current = []
        else:
            current.append(token)
    if current:
        yield current


# ---------------------------------------------------------------------------------------------------------------------
# Classifying


def strip_prefix(argv: List[str]) -> List[str]:
    """Drops VAR=value assignments and wrappers (sudo, env, command, ...), keeping what they run."""
    i = 0
    while i < len(argv):
        word = argv[i]
        if "=" in word and not word.startswith("-") and word.split("=", 1)[0].replace("_", "").isalnum():
            i += 1
        elif os.path.basename(word) in WRAPPERS:
            i += 1
            while i < len(argv) and argv[i].startswith("-"):
                i += 1
        else:
            break
    return argv[i:]


def env_overrides_git(argv: List[str]) -> bool:
    return any(word.startswith(("GIT_DIR=", "GIT_WORK_TREE=")) for word in argv)


def classify(command: str, cwd: str, depth: int = 0) -> List[Risk]:
    """Every risky git invocation in `command`, with the directory each one acts on."""
    risks: List[Risk] = []
    here = cwd
    for argv in segments(tokenize(command)):
        prefixless = strip_prefix(argv)
        if not prefixless:
            continue
        name = os.path.basename(prefixless[0])
        if name in ("cd", "pushd") and len(prefixless) > 1:
            target = os.path.expanduser(prefixless[1])
            here = target if os.path.isabs(target) else os.path.normpath(os.path.join(here, target))
            continue
        if name in SHELLS and depth < 3 and "-c" in prefixless:
            index = prefixless.index("-c")
            if index + 1 < len(prefixless):
                risks += classify(prefixless[index + 1], here, depth + 1)
            continue
        if name == "eval" and depth < 3:
            risks += classify(" ".join(prefixless[1:]), here, depth + 1)
            continue
        if name == "git":
            risk = classify_git(prefixless[1:], here, opaque_env=env_overrides_git(argv))
            if risk:
                risks.append(risk)
    return risks


def classify_git(args: List[str], cwd: str, opaque_env: bool = False) -> Optional[Risk]:
    here = cwd
    opaque = opaque_env  # --git-dir / --work-tree / GIT_DIR: the repo can't be resolved reliably, so ask.
    i = 0
    while i < len(args) and args[i].startswith("-"):
        option = args[i]
        if option in GIT_OPTS_WITH_VALUE and i + 1 < len(args):
            value = args[i + 1]
            if option == "-C":
                value = os.path.expanduser(value)
                here = value if os.path.isabs(value) else os.path.normpath(os.path.join(here, value))
            if option in ("--git-dir", "--work-tree"):
                opaque = True
            i += 2
            continue
        if option.startswith(("--git-dir=", "--work-tree=")):
            opaque = True
        i += 1
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1 :]
    risk = _classify_subcommand(sub, rest, here)
    if risk is None:
        return None
    risk.cwd = here
    if opaque:
        risk.checks = ["unknown"]
    return risk


def _split_pathspec(rest: List[str]) -> tuple[List[str], List[str]]:
    """(options and other words before `--`, paths after `--`)."""
    if "--" in rest:
        cut = rest.index("--")
        return rest[:cut], rest[cut + 1 :]
    return rest, []


def _has(words: List[str], *flags: str) -> bool:
    for word in words:
        if word in flags:
            return True
        # Bundled short flags: -fd, -xdf.
        if word.startswith("-") and not word.startswith("--"):
            if any(len(flag) == 2 and flag[0] == "-" and flag[1] in word[1:] for flag in flags):
                return True
    return False


def _classify_subcommand(sub: str, rest: List[str], cwd: str = ".") -> Optional[Risk]:
    before, after = _split_pathspec(rest)
    words = [w for w in before if not w.startswith("-")]

    if sub == "reset":
        if _has(before, "--hard"):
            return Risk("git reset --hard discards every uncommitted change to tracked files", ["tracked"], after)
        if _has(before, "--merge"):
            return Risk("git reset --merge can discard staged changes", ["tracked"], after)
        return None

    if sub == "checkout":
        if _has(before, "-f", "--force"):
            return Risk("git checkout --force overwrites uncommitted changes", ["tracked"])
        if _has(before, "-b", "-B", "--orphan", "--detach"):
            return None
        if after:
            return Risk("git checkout <paths> overwrites uncommitted changes in those paths", ["tracked"], after)
        # Without `--`, git decides per word whether it is a ref or a path; a word that exists on disk is a path.
        paths = [w for w in words if w in (".", ":/") or os.path.exists(os.path.join(cwd, w))]
        if paths:
            return Risk("git checkout <paths> overwrites uncommitted changes in those paths", ["tracked"], paths)
        return None

    if sub == "restore":
        staged_only = _has(before, "-S", "--staged") and not _has(before, "-W", "--worktree")
        if staged_only:
            return None
        paths = after or words
        return Risk("git restore discards uncommitted changes in those paths", ["tracked"], paths)

    if sub == "switch":
        if _has(before, "-f", "--force", "--discard-changes"):
            return Risk("git switch --discard-changes overwrites uncommitted changes", ["tracked"])
        return None

    if sub == "clean":
        if _has(before, "-n", "--dry-run") or not _has(before, "-f", "--force"):
            return None
        if _has(before, "-X"):
            checks = ["ignored"]
        elif _has(before, "-x"):
            checks = ["untracked", "ignored"]
        else:
            checks = ["untracked"]
        return Risk("git clean deletes files git doesn't track", checks, after)

    if sub == "rm":
        if _has(before, "-f", "--force") and not _has(before, "--cached"):
            return Risk("git rm --force deletes files with uncommitted changes", ["tracked"], after or words)
        return None

    if sub == "stash":
        action = words[0] if words else ""
        if action in ("drop", "clear"):
            return Risk(f"git stash {action} deletes saved work", ["stash"])
        return None

    if sub == "update-ref" and _has(before, "-d") and STASH_REF in words:
        return Risk("deleting refs/stash deletes every stash entry", ["stash"])

    if sub == "reflog" and words[:1] in (["expire"], ["delete"]) and any(STASH_REF in w for w in words):
        return Risk("expiring the stash reflog deletes stash entries", ["stash"])

    return None


# ---------------------------------------------------------------------------------------------------------------------
# Checking what would be lost


class GitTimeout(Exception):
    pass


def _git(cwd: str, *args: str) -> Optional[str]:
    """git's stdout, or None when it exits non-zero. Raises GitTimeout when it can't answer in time."""
    try:
        result = subprocess.run(
            ["git", "-C", cwd, *args],
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
    except subprocess.TimeoutExpired as error:
        raise GitTimeout from error
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


def at_stake(risk: Risk) -> Optional[str]:
    """What this invocation would lose, as a short phrase; "" when nothing; None when it can't tell."""
    if "unknown" in risk.checks:
        return None
    if not os.path.isdir(risk.cwd) or _git(risk.cwd, "rev-parse", "--is-inside-work-tree") is None:
        return ""  # Not a repository: git itself will refuse.

    if risk.checks == ["stash"]:
        stashes = _git(risk.cwd, "stash", "list")
        if stashes is None:
            return None
        count = len(stashes.splitlines())
        return f"{count} stash entr{'y' if count == 1 else 'ies'}" if count else ""

    untracked_mode = "all" if ("untracked" in risk.checks or "ignored" in risk.checks) else "no"
    args = ["status", "--porcelain=v1", "-z", f"--untracked-files={untracked_mode}"]
    if "ignored" in risk.checks:
        args.append("--ignored")
    if risk.paths:
        args += ["--", *risk.paths]
    status = _git(risk.cwd, *args)
    if status is None:
        return None

    counts = {"tracked": 0, "untracked": 0, "ignored": 0}
    entries = status.split("\0")
    skip_next = False
    for entry in entries:
        if skip_next or not entry:
            skip_next = False
            continue
        code = entry[:2]
        if code[0] in "RC":
            skip_next = True  # A rename's original path follows.
        if code == "??":
            counts["untracked"] += 1
        elif code == "!!":
            counts["ignored"] += 1
        else:
            counts["tracked"] += 1

    lost = [
        f"{counts[kind]} {label}"
        for kind, label in (
            ("tracked", "changed tracked file(s)"),
            ("untracked", "untracked file(s)"),
            ("ignored", "ignored file(s)"),
        )
        if kind in risk.checks and counts[kind]
    ]
    return ", ".join(lost)


def decide(command: str, cwd: str) -> Decision:
    reasons = []
    for risk in classify(command, cwd):
        try:
            lost = at_stake(risk)
        except GitTimeout:
            lost = None
        if lost == "":
            continue
        if lost is None:
            reasons.append(f"{risk.summary}, and craft couldn't check what is at stake in {risk.cwd}")
        else:
            reasons.append(f"{risk.summary}: {lost} in {risk.cwd} would be lost")
    if not reasons:
        return Decision("allow", "")
    return Decision(
        "ask",
        "craft: " + "; ".join(reasons) + ". Approve only if losing that is intended; otherwise commit or stash first.",
    )


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
        command = payload.get("tool_input", {}).get("command", "")
        cwd = payload.get("cwd") or os.getcwd()
    except (ValueError, AttributeError):
        print("craft guard: could not read the hook payload, so this command was not checked.", file=sys.stderr)
        return 1
    if not isinstance(command, str) or not command.strip():
        return 0

    decision = decide(command, cwd)
    if decision.decision == "ask":
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "ask",
                        "permissionDecisionReason": decision.reason,
                    }
                }
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
