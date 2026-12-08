#!/usr/bin/env python3
"""craft's dirty-tree guard: a Claude Code PreToolUse hook for the Bash tool.

Before Claude runs a shell command, this parses it and finds git invocations that would discard work that exists
nowhere else: uncommitted edits, untracked or ignored files, or stash entries. When one would actually lose something,
or when the guard can't tell, it asks the user to approve the command. Everything else passes untouched.

When in doubt it asks: a directory it can't resolve, a git check that is too slow, or an option it can't place all
lead to a prompt, never to a silent pass. It is a guard against honest mistakes, not a security boundary; see
SECURITY.md for what it does not follow.

Input: the hook payload as JSON on stdin. Output: a PreToolUse decision as JSON on stdout, or nothing to allow.
Standard library only; Python 3.9+.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional, Sequence, Set, Tuple

# The hook's own timeout (hooks.json) is 15s. All git checks together get less than half of that, so a slow repository
# produces a prompt from this script rather than a killed hook, which Claude Code would treat as "allow".
GIT_CALL_SECONDS = 3.0
GIT_TOTAL_SECONDS = 6.0

# A directory the guard can't resolve (`cd -`, `cd "$X"`, a missing path). Any risky git command there asks.
UNKNOWN = "\0unknown"

SEPARATORS = {";", "&&", "||", "|", "&", "|&", ";;", "\n"}
OPENERS = {"(", "{", "$(", "`("}
CLOSERS = {")", "}"}
# Words that start a command's position without being the command.
KEYWORDS = {"!", "if", "then", "elif", "else", "do", "while", "until", "time", "{"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "mksh", "fish"}
# Wrappers that run the command after them, with their options that take a separate value, and how many leading
# positional words they consume before the command (timeout's DURATION).
WRAPPERS: Dict[str, Tuple[Set[str], int]] = {
    "command": (set(), 0),
    "builtin": (set(), 0),
    "exec": ({"-a"}, 0),
    "nohup": (set(), 0),
    "time": ({"-f", "-o"}, 0),
    "sudo": ({"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-T", "-R"}, 0),
    "doas": ({"-u", "-C"}, 0),
    "nice": ({"-n"}, 0),
    "ionice": ({"-c", "-n", "-p", "-P", "-u"}, 0),
    "env": ({"-u", "-C", "-S", "--unset", "--chdir", "--split-string"}, 0),
    "timeout": ({"-s", "-k", "--signal", "--kill-after"}, 1),
    "stdbuf": ({"-i", "-o", "-e"}, 0),
    "watch": ({"-n", "-d", "--interval"}, 0),
    "xargs": ({"-I", "-n", "-L", "-P", "-s", "-d", "-E", "-a", "--max-args", "--max-procs", "--delimiter"}, 0),
    "chronic": (set(), 0),
    "caffeinate": ({"-t", "-w"}, 0),
}
# git's global options that take a separate value.
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env",
                       "--super-prefix", "--list-cmds"}
# Subcommand options that take a separate value, so the value is not mistaken for a path.
SUB_OPTS_WITH_VALUE = {"-s", "--source", "-b", "-B", "--orphan", "--conflict", "-U", "--unified", "--inter-hunk-context",
                       "-e", "--exclude", "--pathspec-from-file", "--reason", "-m", "--message", "--strategy", "-X"}
STASH_REF = "refs/stash"


@dataclass
class Risk:
    """A git invocation that may discard work, and how to check whether it would."""

    summary: str
    # What would be lost: "tracked", "untracked", "ignored", "stash"; or "unknown" when the guard can't tell.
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
    """Shell words and operators, close enough to bash for finding commands.

    Redirections are split off so they can be dropped. A word that starts with `#` starts a comment only at the start
    of a word, as in bash; the comment is skipped up to the next separator, which can only make the guard ask more.
    """
    text = command.replace("\\\n", " ").replace("\n", " \n ").replace("`", " ` ")
    lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|(){}<>")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        # Unbalanced quotes: still find the operators, so `git reset --hard; echo 'oops` is checked.
        tokens: List[str] = []
        for part in re.split(r"(&&|\|\||;|\||&|\n|\(|\)|`)", text):
            tokens += [part] if part in SEPARATORS or part in "()`" else part.split()
        return tokens


def _is_redirect(token: str) -> bool:
    return bool(token) and set(token) <= set("<>&|0123456789") and ("<" in token or ">" in token)


def commands(tokens: Sequence[str]) -> Iterator[Tuple[str, List[str]]]:
    """Yields ("cmd", argv) for each simple command and ("open"/"close", []) at subshell boundaries."""
    current: List[str] = []
    in_comment = False
    backtick_open = False
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        is_operator = token in SEPARATORS or token in OPENERS or token in CLOSERS or token == "`"
        if not is_operator and token and set(token) <= set(";&|(){}") and not _is_redirect(token):
            is_operator = True  # A run of operators the lexer grouped, such as `;(`.
        if is_operator:
            in_comment = False
            if current:
                yield "cmd", current
            current = []
            if token == "`":
                backtick_open = not backtick_open
                yield ("open" if backtick_open else "close"), []
            elif token in OPENERS or token.endswith("("):
                yield "open", []
            elif token in CLOSERS or token.startswith(")"):
                yield "close", []
            continue
        if in_comment:
            continue
        if token.startswith("#") and not current:
            in_comment = True
            continue
        if _is_redirect(token):
            # Drop the operator, its target and a file-descriptor number glued in front of it (`2>`).
            if current and current[-1].isdigit():
                current.pop()
            if not token.endswith("&") and i < len(tokens) and tokens[i] not in SEPARATORS:
                i += 1
            continue
        current.append(token)
    if current:
        yield "cmd", current


# ---------------------------------------------------------------------------------------------------------------------
# Resolving directories


def resolve_dir(base: str, target: Optional[str]) -> str:
    """Where `cd target` (or `git -C target`) lands from `base`; UNKNOWN when that can't be known statically."""
    if base == UNKNOWN:
        return UNKNOWN
    if target is None:
        return os.path.expanduser("~")
    if target == "-" or "$" in target or "`" in target or "*" in target or "?" in target:
        return UNKNOWN
    target = os.path.expanduser(target)
    path = target if os.path.isabs(target) else os.path.join(base, target)
    path = os.path.normpath(path)
    return path if os.path.isdir(path) else UNKNOWN


# ---------------------------------------------------------------------------------------------------------------------
# Classifying


def strip_prefix(argv: List[str]) -> List[str]:
    """Drops shell keywords, VAR=value assignments and wrappers (sudo, env, timeout, ...), keeping what they run."""
    i = 0
    while i < len(argv):
        word = argv[i]
        name = os.path.basename(word)
        if word in KEYWORDS:
            i += 1
        elif re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word):
            i += 1
        elif name in WRAPPERS:
            takes_value, positional = WRAPPERS[name]
            i += 1
            while i < len(argv) and argv[i].startswith("-") and argv[i] != "--":
                option = argv[i]
                i += 1
                if option in takes_value and "=" not in option:
                    i += 1
            if i < len(argv) and argv[i] == "--":
                i += 1
            i += positional
        else:
            break
    return argv[i:]


def env_overrides_git(argv: List[str]) -> bool:
    return any(word.startswith(("GIT_DIR=", "GIT_WORK_TREE=")) for word in argv)


def shell_command_string(argv: List[str]) -> Optional[str]:
    """The string a shell runs with -c, including bundled flags (-lc, -ec) and `--`."""
    wants_c = False
    i = 1
    while i < len(argv):
        word = argv[i]
        if word == "--":
            i += 1
            break
        if word in ("-o", "+o", "-O", "+O"):
            i += 2
            continue
        if word.startswith(("-", "+")) and not word.startswith("--"):
            wants_c = wants_c or "c" in word[1:]
            i += 1
            continue
        if word.startswith("--"):
            i += 1
            continue
        break
    if wants_c and i < len(argv):
        return argv[i]
    return None


def classify(command: str, cwd: str, depth: int = 0) -> List[Risk]:
    """Every risky git invocation in `command`, with the directory each one acts on."""
    risks: List[Risk] = []
    stack: List[str] = []
    here = cwd
    for kind, argv in commands(tokenize(command)):
        if kind == "open":
            stack.append(here)
            continue
        if kind == "close":
            here = stack.pop() if stack else here
            continue
        prefixless = strip_prefix(argv)
        if not prefixless:
            continue
        name = os.path.basename(prefixless[0])
        if name in ("cd", "pushd", "chdir"):
            args = [a for a in prefixless[1:] if a not in ("-L", "-P", "-e", "-@")]
            here = resolve_dir(here, args[0] if args else None)
            continue
        if name == "popd":
            here = UNKNOWN
            continue
        if name in SHELLS and depth < 4:
            inner = shell_command_string(prefixless)
            if inner is not None:
                risks += classify(inner, here, depth + 1)
            continue
        if name == "eval" and depth < 4:
            risks += classify(" ".join(prefixless[1:]), here, depth + 1)
            continue
        if name == "git":
            risk = classify_git(prefixless[1:], here, opaque_env=env_overrides_git(argv))
            if risk:
                risks.append(risk)
    return risks


def classify_git(args: List[str], cwd: str, opaque_env: bool = False) -> Optional[Risk]:
    here = cwd
    opaque = opaque_env  # --git-dir / --work-tree / GIT_DIR: the repository can't be resolved reliably.
    i = 0
    while i < len(args) and args[i].startswith("-"):
        option = args[i]
        if option in GIT_OPTS_WITH_VALUE and i + 1 < len(args):
            if option == "-C":
                here = resolve_dir(here, args[i + 1])
            if option in ("--git-dir", "--work-tree"):
                opaque = True
            i += 2
            continue
        if option.startswith(("--git-dir=", "--work-tree=")):
            opaque = True
        i += 1
    if i >= len(args):
        return None
    risk = _classify_subcommand(args[i], args[i + 1 :], here)
    if risk is None:
        return None
    risk.cwd = here
    if opaque or here == UNKNOWN:
        risk.checks = ["unknown"]
    return risk


def _matches(word: str, flag: str) -> bool:
    """Whether `word` is `flag`. Long options match by prefix, as git accepts unambiguous abbreviations."""
    if flag.startswith("--"):
        head = word.split("=", 1)[0]
        return len(head) > 2 and head.startswith("--") and flag.startswith(head)
    if word == flag:
        return True
    # Bundled short flags: -fd, -xdf.
    return len(flag) == 2 and word.startswith("-") and not word.startswith("--") and flag[1] in word[1:]


def _has(words: Sequence[str], *flags: str) -> bool:
    return any(_matches(word, flag) for word in words for flag in flags)


def _operands(before: List[str]) -> List[str]:
    """Non-option words, skipping the values of options that take one."""
    out: List[str] = []
    skip = False
    for word in before:
        if skip:
            skip = False
            continue
        if word.startswith("-"):
            if word in SUB_OPTS_WITH_VALUE:
                skip = True
            continue
        out.append(word)
    return out


def _classify_subcommand(sub: str, rest: List[str], cwd: str) -> Optional[Risk]:
    if "--" in rest:
        cut = rest.index("--")
        before, after = rest[:cut], rest[cut + 1 :]
    else:
        before, after = rest, []
    words = _operands(before)
    from_file = _has(before, "--pathspec-from-file")

    def on_disk(word: str) -> bool:
        return word in (".", ":/") or word.startswith(":") or (cwd != UNKNOWN and os.path.exists(os.path.join(cwd, word)))

    if sub == "reset":
        if _has(before, "--hard"):
            return Risk("git reset --hard discards every uncommitted change to tracked files", ["tracked"], after)
        if _has(before, "--merge"):
            return Risk("git reset --merge can discard staged changes", ["tracked"], after)
        return None

    if sub == "checkout":
        if _has(before, "-f", "--force"):
            return Risk("git checkout --force overwrites uncommitted changes", ["tracked"])
        if _has(before, "-p", "--patch"):
            return Risk("git checkout --patch discards the hunks it is told to", ["tracked"], after)
        if _has(before, "-b", "-B", "--orphan", "--detach") and not after and not from_file:
            return None
        if from_file:
            return Risk("git checkout --pathspec-from-file overwrites changes in the listed paths", ["tracked"])
        if after:
            return Risk("git checkout <paths> overwrites uncommitted changes in those paths", ["tracked"], after)
        # Without `--`, git decides per word whether it is a ref or a path; a word that exists on disk is a path.
        paths = [w for w in words if on_disk(w)]
        if paths:
            return Risk("git checkout <paths> overwrites uncommitted changes in those paths", ["tracked"], paths)
        return None

    if sub == "restore":
        if _has(before, "-S", "--staged") and not _has(before, "-W", "--worktree"):
            return None
        if from_file:
            return Risk("git restore --pathspec-from-file discards changes in the listed paths", ["tracked"])
        paths = after or words
        if not paths:
            return None  # git refuses: "you must specify path(s) to restore".
        return Risk("git restore discards uncommitted changes in those paths", ["tracked"], paths)

    if sub == "switch":
        if _has(before, "-f", "--force", "--discard-changes"):
            return Risk("git switch --discard-changes overwrites uncommitted changes", ["tracked"])
        return None

    if sub == "clean":
        if _has(before, "-n", "--dry-run", "-i", "--interactive") or not _has(before, "-f", "--force"):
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
            if from_file:
                return Risk("git rm --force deletes the listed files with their changes", ["tracked"])
            return Risk("git rm --force deletes files with uncommitted changes", ["tracked"], after or words)
        return None

    if sub in ("merge", "rebase", "cherry-pick", "revert", "am") and _has(before, "--abort"):
        return Risk(f"git {sub} --abort can discard uncommitted changes", ["tracked"])

    if sub == "read-tree" and _has(before, "-u") and _has(before, "--reset"):
        return Risk("git read-tree -u --reset overwrites the working tree", ["tracked"])

    if sub == "checkout-index" and _has(before, "-f", "--force"):
        return Risk("git checkout-index --force overwrites the working tree", ["tracked"], after or words)

    if sub == "worktree" and words[:1] == ["remove"] and _has(before, "-f", "--force"):
        target = words[1] if len(words) > 1 else None
        return Risk(
            "git worktree remove --force deletes that worktree's uncommitted and untracked files",
            ["worktree"],
            [target] if target else [],
        )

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


class Clock:
    def __init__(self, budget: float) -> None:
        self.deadline = time.monotonic() + budget

    def remaining(self) -> float:
        return self.deadline - time.monotonic()


def _git(clock: Clock, cwd: str, *args: str) -> Optional[str]:
    """git's stdout, or None when it exits non-zero. Raises GitTimeout when the time budget runs out."""
    budget = min(GIT_CALL_SECONDS, clock.remaining())
    if budget <= 0:
        raise GitTimeout
    try:
        result = subprocess.run(
            ["git", "-C", cwd, *args],
            capture_output=True,
            text=True,
            timeout=budget,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
    except subprocess.TimeoutExpired as error:
        raise GitTimeout from error
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


def _count_status(status: str) -> Dict[str, int]:
    counts = {"tracked": 0, "untracked": 0, "ignored": 0}
    skip_next = False
    for entry in status.split("\0"):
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
    return counts


def at_stake(risk: Risk, clock: Clock) -> Optional[str]:
    """What this invocation would lose, as a short phrase; "" when nothing; None when it can't tell."""
    if "unknown" in risk.checks or not os.path.isdir(risk.cwd):
        return None
    if _git(clock, risk.cwd, "rev-parse", "--is-inside-work-tree") is None:
        return ""  # Not a repository: git itself will refuse.

    if risk.checks == ["stash"]:
        stashes = _git(clock, risk.cwd, "stash", "list")
        if stashes is None:
            return None
        count = len(stashes.splitlines())
        return f"{count} stash entr{'y' if count == 1 else 'ies'}" if count else ""

    cwd, paths, checks = risk.cwd, risk.paths, risk.checks
    if checks == ["worktree"]:
        if not paths:
            return None
        target = resolve_dir(cwd, paths[0])
        if target == UNKNOWN:
            return None
        cwd, paths, checks = target, [], ["tracked", "untracked"]

    untracked_mode = "all" if ("untracked" in checks or "ignored" in checks) else "no"
    args = ["status", "--porcelain=v1", "-z", f"--untracked-files={untracked_mode}", "--ignore-submodules=all"]
    if "ignored" in checks:
        args.append("--ignored")
    if paths:
        args += ["--", *paths]
    status = _git(clock, cwd, *args)
    if status is None:
        return None
    counts = _count_status(status)
    lost = [
        f"{counts[kind]} {label}"
        for kind, label in (
            ("tracked", "changed tracked file(s)"),
            ("untracked", "untracked file(s)"),
            ("ignored", "ignored file(s)"),
        )
        if kind in checks and counts[kind]
    ]
    return ", ".join(lost)


def decide(command: str, cwd: str) -> Decision:
    clock = Clock(GIT_TOTAL_SECONDS)
    reasons = []
    for risk in classify(command, cwd):
        try:
            lost = at_stake(risk, clock)
        except GitTimeout:
            lost = None
        if lost == "":
            continue
        where = "a directory craft couldn't resolve" if risk.cwd == UNKNOWN else risk.cwd
        if lost is None:
            reasons.append(f"{risk.summary}, and craft couldn't check what is at stake in {where}")
        else:
            reasons.append(f"{risk.summary}: {lost} in {where} would be lost")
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
        command = payload["tool_input"]["command"]
        cwd = payload.get("cwd")
    except (ValueError, KeyError, TypeError, AttributeError):
        print("craft guard: could not read the hook payload, so this command was not checked.", file=sys.stderr)
        return 1
    if not isinstance(command, str) or not command.strip():
        return 0
    if not isinstance(cwd, str) or not os.path.isabs(cwd):
        cwd = UNKNOWN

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
