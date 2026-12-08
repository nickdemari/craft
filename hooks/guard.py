#!/usr/bin/env python3
"""craft's dirty-tree guard: a Claude Code PreToolUse hook for the Bash tool.

Before Claude runs a shell command, this parses it and finds git invocations that would discard work that exists
nowhere else: uncommitted edits, untracked or ignored files, or stash entries. When one would actually lose something,
or when the guard can't tell, it asks the user to approve the command. Everything else passes untouched.

When in doubt it asks: a directory it can't resolve, a git check that is too slow, an earlier command in the same line
that may have changed the repository, or shell nesting deeper than it follows all lead to a prompt, never to a silent
pass. It is a guard against honest mistakes, not a security boundary; SECURITY.md lists what it does not follow.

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
MAX_DEPTH = 4

# A directory the guard can't resolve (`cd -`, `cd "$X"`, a missing path). Any risky git command there asks.
UNKNOWN = "\0unknown"

SEPARATORS = {";", "&&", "||", "|", "&", "|&", ";;", "\n"}
OPENERS = {"(", "{", "`"}
CLOSERS = {")", "}"}
KEYWORDS = {"!", "if", "then", "elif", "else", "do", "while", "until", "time", "{", "fi", "done"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "mksh"}
# Wrappers that run the command after them: their options that take a separate value, the options among those that
# change directory, and how many positional words they consume before the command (timeout's DURATION).
WRAPPERS: Dict[str, Tuple[Set[str], Set[str], int]] = {
    "command": (set(), set(), 0),
    "builtin": (set(), set(), 0),
    "exec": ({"-a"}, set(), 0),
    "nohup": (set(), set(), 0),
    "time": ({"-f", "-o"}, set(), 0),
    "sudo": ({"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-T", "-R", "--chdir"}, {"-D", "--chdir"}, 0),
    "doas": ({"-u", "-C"}, set(), 0),
    "nice": ({"-n"}, set(), 0),
    "ionice": ({"-c", "-n", "-p", "-P", "-u"}, set(), 0),
    "env": ({"-u", "-C", "-S", "--unset", "--chdir", "--split-string"}, {"-C", "--chdir"}, 0),
    "timeout": ({"-s", "-k", "--signal", "--kill-after"}, set(), 1),
    "stdbuf": ({"-i", "-o", "-e"}, set(), 0),
    "watch": ({"-n", "-d", "--interval"}, set(), 0),
    "xargs": ({"-I", "-n", "-L", "-P", "-s", "-d", "-E", "-a", "--max-args", "--max-procs", "--delimiter"}, set(), 0),
    "chronic": (set(), set(), 0),
    "caffeinate": ({"-t", "-w"}, set(), 0),
}
# Commands that can't change the repository's files (without a redirection). Anything else earlier in the same line
# makes the guard stop trusting what it sees on disk for the git commands after it.
READ_ONLY = {"echo", "printf", "ls", "pwd", "cat", "head", "tail", "grep", "egrep", "rg", "wc", "true", ":", "test",
             "[", "[[", "which", "type", "date", "sleep", "whoami", "uname", "env", "printenv", "cd", "pushd", "popd",
             "basename", "dirname", "realpath", "readlink", "stat", "file", "diff", "less", "more", "tree", "du", "df"}
GIT_READ_ONLY = {"status", "diff", "log", "show", "rev-parse", "ls-files", "ls-tree", "cat-file", "describe", "blame",
                 "grep", "shortlog", "fetch", "help", "version", "whatchanged", "rev-list", "merge-base", "name-rev",
                 "show-ref", "for-each-ref", "count-objects", "check-ignore", "var", "show-branch", "range-diff"}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env",
                       "--super-prefix", "--list-cmds"}
SUB_OPTS_WITH_VALUE = {"-s", "--source", "-b", "-B", "-c", "-C", "--orphan", "--conflict", "-U", "--unified",
                       "--inter-hunk-context", "-e", "--exclude", "--pathspec-from-file", "--reason", "-m", "--message",
                       "--strategy", "-X", "--track"}
GLOB = re.compile(r"[*?\[]")
HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\2")
SHELL_AT_LINE = re.compile(r"(^|[|;&(]\s*|\b(?:then|do)\s+)(?:\S*/)?(?:sh|bash|zsh|dash|ksh|mksh)\b")


@dataclass
class Risk:
    """A git invocation that may discard work, and what to check to know whether it would."""

    summary: str
    # "tracked", "untracked", "ignored", "stash", "worktree", "overlap-all", "overlap-ignored", "require-force",
    # or "unknown" (the guard can't tell; ask).
    checks: List[str]
    paths: List[str] = field(default_factory=list)
    cwd: str = "."
    target: Optional[str] = None  # The commit a checkout/switch/reset moves to, for the overlap checks.
    force: bool = False  # worktree remove --force
    why_unknown: str = ""


@dataclass
class Decision:
    decision: str  # "ask" or "allow"
    reason: str


@dataclass
class Segment:
    argv: List[str]
    redirected: bool = False
    herestrings: List[str] = field(default_factory=list)
    piped_in: bool = False


# ---------------------------------------------------------------------------------------------------------------------
# Tokenizing


def split_heredocs(command: str) -> str:
    """Drops heredoc bodies, which are data, unless a shell reads them (`bash <<EOF`), in which case they are commands."""
    lines = command.split("\n")
    out: List[str] = []
    pending: List[Tuple[str, bool, bool]] = []  # (delimiter, strip tabs, keep body)
    for line in lines:
        if pending:
            delimiter, strip_tabs, keep = pending[0]
            if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                pending.pop(0)
                out.append("")
            else:
                out.append(line if keep else "")
            continue
        out.append(line)
        for match in HEREDOC.finditer(line):
            if line[max(0, match.start() - 1) : match.start()] == "<":
                continue  # <<< is a here-string, handled by the tokenizer.
            keep = bool(SHELL_AT_LINE.search(line[: match.start()]))
            pending.append((match.group(3), match.group(1) == "-", keep))
    return "\n".join(out)


def tokenize(command: str) -> List[str]:
    """Shell words and operators, close enough to bash for finding commands."""
    text = split_heredocs(command.replace("\\\n", " "))
    text = text.replace("\n", " \n ").replace("`", " ` ")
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


def parse(tokens: Sequence[str]) -> Iterator[Tuple[str, Optional[Segment]]]:
    """Yields ("cmd", Segment) per simple command, ("open"/"close", None) at subshells, ("pipe", None) at `|`."""
    current = Segment([])
    in_comment = False
    backtick_open = False
    piped = False
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        operator = token in SEPARATORS or token in OPENERS or token in CLOSERS
        if not operator and token and set(token) <= set(";&|(){}") and not _is_redirect(token):
            operator = True  # A run of operators the lexer grouped, such as `;(`.
        if operator:
            in_comment = False
            if current.argv:
                current.piped_in = piped
                yield "cmd", current
            current = Segment([])
            piped = token in ("|", "|&")
            if piped:
                yield "pipe", None
            if token == "`":
                backtick_open = not backtick_open
                yield ("open" if backtick_open else "close"), None
            elif token == "(" or token == "{" or token.endswith("("):
                yield "open", None
            elif token in CLOSERS or token.startswith(")"):
                yield "close", None
            continue
        if in_comment:
            continue
        if token.startswith("#") and not current.argv:
            # A comment, skipped only up to the next operator: it can make the guard ask more, never less.
            in_comment = True
            continue
        if _is_redirect(token):
            if current.argv and current.argv[-1].isdigit():
                current.argv.pop()
            target = tokens[i] if i < len(tokens) and tokens[i] not in SEPARATORS else None
            if token == "<<<" and target is not None:
                current.herestrings.append(target)
            if ">" in token:
                current.redirected = True
            if not token.endswith("&") and target is not None:
                i += 1
            continue
        current.argv.append(token)
    if current.argv:
        current.piped_in = piped
        yield "cmd", current


def substitutions(word: str) -> List[str]:
    """The commands inside `$(...)` and backticks within one quoted word."""
    found: List[str] = []
    i = 0
    while i < len(word):
        if word.startswith("$(", i):
            depth, j = 1, i + 2
            while j < len(word) and depth:
                depth += {"(": 1, ")": -1}.get(word[j], 0)
                j += 1
            found.append(word[i + 2 : j - 1])
            i = j
        elif word[i] == "`":
            j = word.find("`", i + 1)
            if j < 0:
                found.append(word[i + 1 :])
                break
            found.append(word[i + 1 : j])
            i = j + 1
        else:
            i += 1
    return [inner for inner in found if inner.strip()]


# ---------------------------------------------------------------------------------------------------------------------
# Resolving directories


def resolve_dir(base: str, target: Optional[str]) -> str:
    """Where `cd target` (or `git -C target`) lands from `base`; UNKNOWN when that can't be known statically."""
    if base == UNKNOWN:
        return UNKNOWN
    if target is None:
        return os.path.expanduser("~")
    if target in ("$(git rev-parse --show-toplevel)", "`git rev-parse --show-toplevel`"):
        top = _toplevel(base)
        return top if top else UNKNOWN
    if target == "-" or "$" in target or "`" in target or GLOB.search(target):
        return UNKNOWN
    target = os.path.expanduser(target)
    path = os.path.normpath(target if os.path.isabs(target) else os.path.join(base, target))
    return path if os.path.isdir(path) else UNKNOWN


def _toplevel(cwd: str) -> Optional[str]:
    try:
        result = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                                timeout=GIT_CALL_SECONDS)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() or None if result.returncode == 0 else None


# ---------------------------------------------------------------------------------------------------------------------
# Classifying


def strip_prefix(argv: List[str], cwd: str) -> Tuple[List[str], str]:
    """Drops shell keywords, VAR=value assignments and wrappers, keeping what they run and where they run it."""
    i = 0
    while i < len(argv):
        word = argv[i]
        name = os.path.basename(word)
        if word in KEYWORDS:
            i += 1
        elif re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word):
            i += 1
        elif name in WRAPPERS:
            takes_value, changes_dir, positional = WRAPPERS[name]
            i += 1
            while i < len(argv) and argv[i].startswith("-") and argv[i] != "--":
                option, i = argv[i], i + 1
                head, _, inline = option.partition("=")
                if head in changes_dir:
                    cwd = resolve_dir(cwd, inline or (argv[i] if i < len(argv) else None))
                if option in takes_value and not inline:
                    i += 1
            if i < len(argv) and argv[i] == "--":
                i += 1
            i += positional
        else:
            break
    return argv[i:], cwd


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
    return argv[i] if wants_c and i < len(argv) else None


def _unknown(summary: str, cwd: str, why: str) -> Risk:
    return Risk(summary, ["unknown"], cwd=cwd, why_unknown=why)


def classify(command: str, cwd: str, depth: int = 0) -> List[Risk]:
    """Every git invocation in `command` that may discard work, with the directory each one acts on."""
    if depth > MAX_DEPTH:
        return [_unknown("a command nested deeper than craft follows", cwd, "it is nested too deeply")]
    risks: List[Risk] = []
    stack: List[str] = []
    here = cwd
    changed = False  # Whether an earlier command in this line may have changed what is on disk.
    last_text: Optional[str] = None  # What the previous command echoed, for `echo '...' | sh`.
    for kind, segment in parse(tokenize(command)):
        if kind == "open":
            stack.append(here)
            continue
        if kind == "close":
            here = stack.pop() if stack else here
            continue
        if kind == "pipe" or segment is None:
            continue
        argv, where = strip_prefix(segment.argv, here)
        for word in argv:
            for inner in substitutions(word):
                risks += classify(inner, where, depth + 1)
        if not argv:
            continue
        name = os.path.basename(argv[0])
        echoed = last_text
        last_text = " ".join(argv[1:]) if name in ("echo", "printf") else None

        if name in ("cd", "pushd", "chdir"):
            operands = [a for a in argv[1:] if a not in ("-L", "-P", "-e", "-@")]
            here = resolve_dir(where, operands[0] if operands else None)
            continue
        if name == "popd":
            here = UNKNOWN
            continue
        if name in SHELLS:
            inner = shell_command_string(argv)
            sources = [inner] if inner is not None else list(segment.herestrings)
            if inner is None and segment.piped_in and echoed is not None:
                sources.append(echoed)
            for source in sources:
                found = classify(source, where, depth + 1)
                risks += [_after_changes(r) for r in found] if changed else found
            changed = True
            continue
        if name == "eval":
            found = classify(" ".join(argv[1:]), where, depth + 1)
            risks += [_after_changes(r) for r in found] if changed else found
            changed = True
            continue
        if name == "git":
            risk, mutates = classify_git(argv[1:], where, segment.argv, depth)
            if risk:
                risks.append(_after_changes(risk) if changed else risk)
            changed = changed or mutates or segment.redirected
            continue
        if name not in READ_ONLY or segment.redirected:
            changed = True
    return risks


def _after_changes(risk: Risk) -> Risk:
    if "unknown" not in risk.checks:
        risk.checks = ["unknown"]
        risk.why_unknown = "an earlier command in the same line may change the repository first"
    return risk


def classify_git(args: List[str], cwd: str, raw: List[str], depth: int) -> Tuple[Optional[Risk], bool]:
    """(the risk, whether this invocation may change the repository)."""
    here = cwd
    opaque = any(word.startswith(("GIT_DIR=", "GIT_WORK_TREE=")) for word in raw)
    config: Dict[str, str] = {}
    i = 0
    while i < len(args) and args[i].startswith("-"):
        option = args[i]
        if option in GIT_OPTS_WITH_VALUE and i + 1 < len(args):
            value = args[i + 1]
            if option == "-C":
                here = resolve_dir(here, value)
            elif option == "-c":
                key, _, val = value.partition("=")
                config[key.lower()] = val.lower()
            elif option in ("--git-dir", "--work-tree"):
                opaque = True
            i += 2
            continue
        if option.startswith(("--git-dir=", "--work-tree=")):
            opaque = True
        i += 1
    if i >= len(args):
        return None, False
    sub, rest = args[i], args[i + 1 :]

    if sub == "submodule" and rest[:1] == ["foreach"]:
        inner = " ".join(w for w in rest[1:] if not w.startswith("--"))
        found = classify(inner, UNKNOWN, depth + 1)
        return (found[0] if found else None), True

    risk = _classify_subcommand(sub, rest, here, config)
    if risk is not None:
        risk.cwd = here
        if opaque:
            risk.checks, risk.why_unknown = ["unknown"], "the repository is set by --git-dir, --work-tree or GIT_DIR"
        elif here == UNKNOWN and "unknown" not in risk.checks:
            risk.checks, risk.why_unknown = ["unknown"], "craft couldn't work out which directory it runs in"
    return risk, not _git_read_only(sub, rest)


def _git_read_only(sub: str, rest: List[str]) -> bool:
    if sub in GIT_READ_ONLY:
        return True
    words = [w for w in rest if not w.startswith("-")]
    if sub in ("branch", "tag"):
        return not words or _has(rest, "--list", "-l")
    if sub == "remote":
        return not words or words[0] in ("show", "get-url")
    if sub == "config":
        return _has(rest, "--get", "--get-all", "--list", "-l", "--get-regexp")
    if sub == "stash":
        return words[:1] in (["list"], ["show"])
    if sub in ("worktree", "reflog"):
        return words[:1] in (["list"], ["show"]) or (sub == "reflog" and not words)
    return False


def _matches(word: str, flag: str) -> bool:
    """Whether `word` is `flag`. Long options match by prefix, as git accepts unambiguous abbreviations."""
    if flag.startswith("--"):
        head = word.split("=", 1)[0]
        return len(head) > 2 and head.startswith("--") and flag.startswith(head)
    if word == flag:
        return True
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


def _classify_subcommand(sub: str, rest: List[str], cwd: str, config: Dict[str, str]) -> Optional[Risk]:
    if "--" in rest:
        cut = rest.index("--")
        before, after = rest[:cut], rest[cut + 1 :]
    else:
        before, after = rest, []
    words = _operands(before)
    from_file = _has(before, "--pathspec-from-file")

    def looks_like_path(word: str) -> bool:
        if word in (".", ":/") or word.startswith(":") or GLOB.search(word):
            return True
        return cwd != UNKNOWN and os.path.exists(os.path.join(cwd, word))

    if sub == "reset":
        target = words[0] if words else None
        if _has(before, "--hard"):
            checks = ["tracked"] + (["overlap-all"] if target else [])
            return Risk("git reset --hard discards uncommitted changes and overwrites files in its way", checks,
                        after, target=target)
        if _has(before, "--merge"):
            return Risk("git reset --merge can discard staged changes", ["tracked"], after, target=target)
        return None

    if sub in ("checkout", "switch"):
        forced = _has(before, "-f", "--force") or (sub == "switch" and _has(before, "--discard-changes"))
        creating = _has(before, "-b", "-B", "--orphan", "-c", "-C")
        if sub == "checkout" and _has(before, "-p", "--patch"):
            return Risk("git checkout --patch discards the hunks it is told to", ["tracked"], after)
        if sub == "checkout" and from_file:
            return Risk("git checkout --pathspec-from-file overwrites changes in the listed paths", ["tracked"])
        if sub == "checkout" and after:
            checks = ["tracked"] + (["untracked"] if words else [])
            return Risk("git checkout <paths> overwrites uncommitted changes in those paths", checks, after)
        if sub == "checkout" and not creating and words:
            if cwd == UNKNOWN:
                return _unknown("git checkout may overwrite uncommitted changes", cwd,
                                "craft couldn't tell whether its arguments are paths")
            paths = [w for w in words if looks_like_path(w)]
            if paths:
                return Risk("git checkout <paths> overwrites uncommitted changes in those paths", ["tracked"], paths)
        target = (words[0] if words else None) if not creating else (words[0] if words else None)
        if forced:
            return Risk(f"git {sub} --force discards uncommitted changes and overwrites files in its way",
                        ["tracked"] + (["overlap-all"] if target else []), target=target)
        if target and target != "-":
            return Risk(f"git {sub} overwrites ignored files that {target} tracks", ["overlap-ignored"], target=target)
        return None

    if sub == "restore":
        if _has(before, "-S", "--staged") and not _has(before, "-W", "--worktree"):
            return None
        if from_file:
            return Risk("git restore --pathspec-from-file discards changes in the listed paths", ["tracked"])
        paths = after or words
        if not paths:
            return None  # git refuses: "you must specify path(s) to restore".
        checks = ["tracked"] + (["untracked"] if _has(before, "-s", "--source") else [])
        return Risk("git restore discards uncommitted changes in those paths", checks, paths)

    if sub == "clean":
        if _has(before, "-n", "--dry-run", "-i", "--interactive"):
            return None
        if _has(before, "-X"):
            checks = ["ignored"]
        elif _has(before, "-x"):
            checks = ["untracked", "ignored"]
        else:
            checks = ["untracked"]
        if not _has(before, "-f", "--force"):
            if config.get("clean.requireforce") in ("false", "no", "off", "0"):
                return Risk("git clean deletes files git doesn't track", checks, after)
            return Risk("git clean deletes files git doesn't track", ["require-force"] + checks, after)
        return Risk("git clean deletes files git doesn't track", checks, after)

    if sub == "rm" and _has(before, "-f", "--force") and not _has(before, "--cached"):
        if from_file:
            return Risk("git rm --force deletes the listed files with their changes", ["tracked"])
        return Risk("git rm --force deletes files with uncommitted changes", ["tracked"], after or words)

    if sub == "mv" and _has(before, "-f", "--force") and len(words) >= 2:
        return Risk("git mv --force overwrites its destination", ["tracked", "untracked"], [words[-1]])

    if sub in ("merge", "rebase", "cherry-pick", "revert", "am") and _has(before, "--abort"):
        return Risk(f"git {sub} --abort can discard uncommitted changes", ["tracked"])

    if sub == "read-tree" and _has(before, "-u") and _has(before, "--reset"):
        return Risk("git read-tree -u --reset overwrites the working tree", ["tracked"])

    if sub == "checkout-index" and _has(before, "-f", "--force"):
        return Risk("git checkout-index --force overwrites the working tree", ["tracked"], after or words)

    if sub == "worktree" and words[:1] == ["remove"]:
        target = words[1] if len(words) > 1 else None
        return Risk("git worktree remove deletes that worktree's files", ["worktree"], [target] if target else [],
                    force=_has(before, "-f", "--force"))

    if sub == "submodule" and words[:1] in (["update"], ["deinit"]) and _has(before, "-f", "--force"):
        return _unknown(f"git submodule {words[0]} --force can discard changes in submodules", cwd,
                        "craft doesn't check inside submodules")

    if sub == "stash":
        action = words[0] if words else ""
        if action in ("drop", "clear"):
            return Risk(f"git stash {action} deletes saved work", ["stash"])
        return None

    if sub == "update-ref" and _has(before, "-d") and any(w in ("refs/stash", "stash") for w in words):
        return Risk("deleting refs/stash deletes every stash entry", ["stash"])

    if sub == "reflog" and words[:1] in (["expire"], ["delete"]):
        refs = words[1:]
        if _has(before, "--all") or any(r.startswith(("stash", "refs/stash")) for r in refs):
            return Risk(f"git reflog {words[0]} can delete stash entries", ["stash"])
    return None


# ---------------------------------------------------------------------------------------------------------------------
# Checking what would be lost


class CannotTell(Exception):
    pass


class Clock:
    def __init__(self, budget: float) -> None:
        self.deadline = time.monotonic() + budget

    def remaining(self) -> float:
        return self.deadline - time.monotonic()


def _git(clock: Clock, cwd: str, *args: str) -> Optional[str]:
    """git's stdout, or None when it exits non-zero. Raises CannotTell when it can't answer in time or at all."""
    budget = min(GIT_CALL_SECONDS, clock.remaining())
    if budget <= 0:
        raise CannotTell
    try:
        result = subprocess.run(
            ["git", "-C", cwd, *args],
            capture_output=True,
            text=True,
            timeout=budget,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
    except (subprocess.TimeoutExpired, ValueError) as error:
        raise CannotTell from error
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


def _plural(count: int, noun: str) -> str:
    if count == 1:
        return f"1 {noun}"
    if noun.endswith("entry"):
        return f"{count} {noun[:-1]}ies"
    return f"{count} {noun}s"


def _status_counts(clock: Clock, cwd: str, kinds: Sequence[str], paths: Sequence[str]) -> Dict[str, int]:
    untracked = "all" if ("untracked" in kinds or "ignored" in kinds) else "no"
    args = ["status", "--porcelain=v1", "-z", f"--untracked-files={untracked}"]
    if "ignored" in kinds:
        args.append("--ignored")
    if paths:
        args += ["--", *paths]
    status = _git(clock, cwd, *args)
    if status is None:
        raise CannotTell
    counts = {"tracked": 0, "untracked": 0, "ignored": 0}
    skip_next = False
    for entry in status.split("\0"):
        if skip_next or not entry:
            skip_next = False
            continue
        code = entry[:2]
        if code[0] in "RC":
            skip_next = True  # A rename's original path follows.
        counts["untracked" if code == "??" else "ignored" if code == "!!" else "tracked"] += 1
    return counts


def _overlap(clock: Clock, cwd: str, target: str, ignored_only: bool) -> int:
    """How many untracked (or only ignored) files on disk the target commit tracks, which git would overwrite."""
    if _git(clock, cwd, "rev-parse", "--verify", "--quiet", f"{target}^{{tree}}") is None:
        return 0  # Not a commit: git itself will refuse, or it is a path handled elsewhere.
    args = ["ls-files", "--others", "--directory", "--full-name", "-z"]
    if ignored_only:
        args += ["--ignored", "--exclude-standard"]
    elif _git(clock, cwd, "rev-parse", "--show-toplevel") is None:
        return 0
    others = _git(clock, cwd, *args)
    tree = _git(clock, cwd, "ls-tree", "-r", "-z", "--name-only", "--full-tree", target)
    if others is None or tree is None:
        raise CannotTell
    files = {entry for entry in others.split("\0") if entry and not entry.endswith("/")}
    dirs = {entry.rstrip("/") for entry in others.split("\0") if entry.endswith("/")}
    count = 0
    for path in tree.split("\0"):
        if not path:
            continue
        if path in files:
            count += 1
            continue
        parts = path.split("/")
        if any("/".join(parts[:n]) in dirs for n in range(1, len(parts))):
            count += 1
    return count


def at_stake(risk: Risk, clock: Clock) -> Optional[str]:
    """What this invocation would lose, as a short phrase; "" when nothing; None when it can't tell."""
    if "unknown" in risk.checks or not os.path.isdir(risk.cwd):
        return None
    if _git(clock, risk.cwd, "rev-parse", "--is-inside-work-tree") is None:
        return ""  # Not a repository: git itself will refuse.

    if risk.checks == ["stash"]:
        stashes = _git(clock, risk.cwd, "stash", "list")
        if stashes is None:
            raise CannotTell
        count = len(stashes.splitlines())
        return _plural(count, "stash entry") if count else ""

    if risk.checks == ["worktree"]:
        if not risk.paths:
            return None
        target = resolve_dir(risk.cwd, risk.paths[0])
        if target == UNKNOWN:
            return None
        counts = _status_counts(clock, target, ["tracked", "untracked", "ignored"], [])
        if not risk.force and (counts["tracked"] or counts["untracked"]):
            return ""  # git refuses to remove a worktree with changes unless forced.
        kinds = ["tracked", "untracked", "ignored"] if risk.force else ["ignored"]
        return _describe(counts, kinds)

    checks = list(risk.checks)
    if "require-force" in checks:
        value = (_git(clock, risk.cwd, "config", "--type=bool", "clean.requireForce") or "true").strip()
        if value != "false":
            return ""  # git refuses to clean without -f.
        checks.remove("require-force")

    phrases: List[str] = []
    status_kinds = [k for k in checks if k in ("tracked", "untracked", "ignored")]
    if status_kinds:
        counts = _status_counts(clock, risk.cwd, status_kinds, risk.paths)
        described = _describe(counts, status_kinds)
        if described:
            phrases.append(described)
    for kind in ("overlap-all", "overlap-ignored"):
        if kind in checks and risk.target:
            count = _overlap(clock, risk.cwd, risk.target, ignored_only=(kind == "overlap-ignored"))
            if count:
                noun = "ignored file" if kind == "overlap-ignored" else "untracked or ignored file"
                phrases.append(f"{_plural(count, noun)} that {risk.target} would overwrite")
    return ", ".join(phrases)


def _describe(counts: Dict[str, int], kinds: Sequence[str]) -> str:
    labels = {"tracked": "changed tracked file", "untracked": "untracked file", "ignored": "ignored file"}
    return ", ".join(_plural(counts[k], labels[k]) for k in ("tracked", "untracked", "ignored") if k in kinds and counts[k])


def decide(command: str, cwd: str) -> Decision:
    clock = Clock(GIT_TOTAL_SECONDS)
    reasons = []
    for risk in classify(command, cwd):
        try:
            lost = at_stake(risk, clock)
        except CannotTell:
            lost = None
            risk.why_unknown = risk.why_unknown or "its git checks didn't finish in time"
        if lost == "":
            continue
        where = "a directory craft couldn't resolve" if risk.cwd == UNKNOWN else risk.cwd
        if lost is None:
            why = risk.why_unknown or "craft couldn't check what is at stake"
            reasons.append(f"{risk.summary}, and {why}")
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
