#!/usr/bin/env python3
"""craft's dirty-tree guard: a Claude Code PreToolUse hook for the Bash tool.

Before Claude runs a shell command, this parses it and finds git invocations that would discard work that exists
nowhere else: uncommitted edits, untracked or ignored files, or stash entries. When one would actually lose something,
or when the guard can't tell, it blocks the command and tells Claude why. Everything else passes untouched.

When in doubt it blocks: a directory it can't resolve, a git check that is too slow, an earlier command in the same line
that may have changed the repository, or shell nesting deeper than it follows all lead to a block, never to a silent
pass. It is a guard against honest mistakes, not a security boundary; SECURITY.md lists what it does not follow.

Input: the hook payload as JSON on stdin. Output: a PreToolUse decision as JSON on stdout, or nothing to allow.
Standard library only; Python 3.9+.

Layout: tokenizing (shell text -> words), parsing (words -> simple commands), classifying (commands -> the git
invocations that may lose work, as Risks), checking (asking git what each Risk would actually lose), deciding.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import Callable, Union

# The hook's own timeout (hooks.json) is 15s. All git checks together get less than half of that, so a slow repository
# produces a block from this script rather than a killed hook, which Claude Code would treat as "allow".
GIT_CALL_SECONDS = 3.0
GIT_TOTAL_SECONDS = 6.0
MAX_DEPTH = 4

SEPARATORS = frozenset({";", "&&", "||", "|", "&", "|&", ";;", "\n"})
OPENERS = frozenset({"(", "{", "`"})
CLOSERS = frozenset({")", "}"})
OPERATOR_CHARS = frozenset(";&|()")  # `{` and `}` group commands only as standalone words.
# Words that can stand where a command name goes without being one.
KEYWORDS = frozenset({"!", "if", "then", "elif", "else", "do", "while", "until", "fi", "done"})
SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "mksh"})


@dataclass(frozen=True)
class Wrapper:
    """A command that runs the command after it (sudo, env, timeout...)."""

    takes_value: frozenset[str] = frozenset()  # Options whose value is the next word.
    changes_dir: frozenset[str] = frozenset()  # Options among those that set the working directory.
    positionals: int = 0  # Words consumed before the command, such as timeout's DURATION.
    feeds_args: bool = False  # Appends arguments read from elsewhere (xargs, parallel), so paths can't be known.


WRAPPERS: dict[str, Wrapper] = {
    "command": Wrapper(),
    "builtin": Wrapper(),
    "nohup": Wrapper(),
    "chronic": Wrapper(),
    "exec": Wrapper(frozenset({"-a"})),
    "time": Wrapper(frozenset({"-f", "-o"})),
    "sudo": Wrapper(
        frozenset({"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-T", "-R", "--chdir"}),
        frozenset({"-D", "--chdir"}),
    ),
    "doas": Wrapper(frozenset({"-u", "-C"})),
    "nice": Wrapper(frozenset({"-n"})),
    "ionice": Wrapper(frozenset({"-c", "-n", "-p", "-P", "-u"})),
    "env": Wrapper(frozenset({"-u", "-C", "-S", "--unset", "--chdir", "--split-string"}), frozenset({"-C", "--chdir"})),
    "timeout": Wrapper(frozenset({"-s", "-k", "--signal", "--kill-after"}), positionals=1),
    "stdbuf": Wrapper(frozenset({"-i", "-o", "-e"})),
    "watch": Wrapper(frozenset({"-n", "-d", "--interval"})),
    "xargs": Wrapper(
        frozenset({"-I", "-n", "-L", "-P", "-s", "-d", "-E", "-a", "--max-args", "--max-procs", "--delimiter"}),
        feeds_args=True,
    ),
    "parallel": Wrapper(frozenset({"-j", "--jobs", "-S", "--sshlogin", "--joblog", "-a"}), feeds_args=True),
    "flock": Wrapper(frozenset({"-w", "--timeout", "-E", "--conflict-exit-code"}), positionals=1),
    "caffeinate": Wrapper(frozenset({"-t", "-w"})),
}

# Commands that can't change the repository's files (without a redirection). Anything else earlier in the same line
# makes the guard stop trusting what it sees on disk for the git commands after it.
READ_ONLY = frozenset({
    "echo", "printf", "ls", "pwd", "cat", "head", "tail", "grep", "egrep", "rg", "wc", "true", ":", "test", "[",
    "[[", "which", "type", "date", "sleep", "whoami", "uname", "printenv", "basename", "dirname", "realpath",
    "readlink", "stat", "file", "diff", "less", "more", "tree", "du", "df",
})  # fmt: skip
GIT_READ_ONLY = frozenset({
    "status", "diff", "log", "show", "rev-parse", "ls-files", "ls-tree", "cat-file", "describe", "blame", "grep",
    "shortlog", "fetch", "help", "version", "whatchanged", "rev-list", "merge-base", "name-rev", "show-ref",
    "for-each-ref", "count-objects", "check-ignore", "var", "show-branch", "range-diff",
})  # fmt: skip
GIT_GLOBAL_VALUE_OPTIONS = frozenset({
    "-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env", "--super-prefix",
    "--list-cmds",
})  # fmt: skip
# Per subcommand, the options whose value is the next word, so that value isn't mistaken for a path or ref. Per
# subcommand because git's options differ: `-m` takes a message in `commit` but is a plain switch in `checkout`.
SUBCOMMAND_VALUE_OPTIONS: dict[str, frozenset[str]] = {
    "checkout": frozenset({"-b", "-B", "--orphan", "--conflict", "--pathspec-from-file"}),
    "switch": frozenset({"-c", "-C", "--orphan", "--conflict"}),
    "restore": frozenset({"-s", "--source", "--conflict", "--pathspec-from-file"}),
    "reset": frozenset({"--pathspec-from-file"}),
    "rm": frozenset({"--pathspec-from-file"}),
    "clean": frozenset({"-e", "--exclude"}),
    "stash": frozenset({"-m", "--message", "--pathspec-from-file"}),
    "worktree": frozenset({"--reason"}),
    "update-ref": frozenset({"-m"}),
    "merge": frozenset({"-m", "-F", "--file", "-s", "--strategy", "-X", "--strategy-option", "--into-name"}),
    "pull": frozenset({"-s", "--strategy", "-X", "--strategy-option", "--depth", "-j", "--jobs", "-o"}),
    "rebase": frozenset({"--onto", "-s", "--strategy", "-X", "--strategy-option", "-x", "--exec"}),
    "cherry-pick": frozenset({"-m", "--mainline", "-s", "--strategy", "-X", "--strategy-option"}),
    "sparse-checkout": frozenset(),
}
GLOB = re.compile(r"[*?\[]")
HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\2")
SHELL_BEFORE = re.compile(r"(^|[|;&(]\s*|\b(?:then|do)\s+)(?:\S*/)?(?:sh|bash|zsh|dash|ksh|mksh)\b")


# ---------------------------------------------------------------------------------------------------------------------
# Data


@dataclass
class Risk:
    """A git invocation that may discard work, and what to ask git to know whether it would.

    `checks` names what may be lost: "tracked" (uncommitted changes), "untracked", "ignored", "stash" (entries),
    "worktree" (a linked worktree's files), "overlap-all" / "overlap-ignored" (files on disk that `target` tracks and
    would overwrite), "require-force" (only if clean.requireForce is off). A Risk with `unknown_reason` set is not
    checked at all: the guard asks.
    """

    summary: str
    cwd: str | None  # None: a directory the guard couldn't resolve.
    checks: tuple[str, ...] = ()
    paths: tuple[str, ...] = ()
    target: str | None = None
    force: bool = False
    unknown_reason: str | None = None


@dataclass(frozen=True)
class Safe:
    """Nothing would be lost."""


@dataclass(frozen=True)
class Loses:
    what: str


@dataclass(frozen=True)
class Unknown:
    why: str


Outcome = Union[Safe, Loses, Unknown]


@dataclass
class Segment:
    """One simple command, with what the parser learned around it."""

    argv: list[str]
    redirected: bool = False  # Has an output redirection, so it may write files.
    herestrings: list[str] = field(default_factory=list)
    piped_in: bool = False


# ---------------------------------------------------------------------------------------------------------------------
# Tokenizing


def drop_heredoc_bodies(command: str) -> str:
    """Removes heredoc bodies, which are data, unless a shell reads them (`bash <<EOF`): then they are commands."""
    out: list[str] = []
    pending: list[tuple[str, bool, bool]] = []  # (delimiter, strips leading tabs, body is commands)
    for line in command.split("\n"):
        if pending:
            delimiter, strips_tabs, keep = pending[0]
            if (line.lstrip("\t") if strips_tabs else line) == delimiter:
                pending.pop(0)
                out.append("")
            else:
                out.append(line if keep else "")
            continue
        out.append(line)
        for match in HEREDOC.finditer(line):
            if line[max(0, match.start() - 1) : match.start()] == "<":
                continue  # `<<<` is a here-string, handled by the parser.
            pending.append((match.group(3), match.group(1) == "-", bool(SHELL_BEFORE.search(line[: match.start()]))))
    return "\n".join(out)


def tokenize(command: str) -> list[str]:
    """Shell words and operators, close enough to bash for finding commands."""
    text = drop_heredoc_bodies(command.replace("\\\n", " "))
    text = text.replace("\n", " \n ").replace("`", " ` ")
    lexer = shlex.shlex(text, posix=True, punctuation_chars="".join(sorted(OPERATOR_CHARS | {"<", ">"})))
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""  # bash starts a comment only at a word's start; the parser handles that.
    try:
        return list(lexer)
    except ValueError:
        # Unbalanced quotes: still find the operators, so `git reset --hard; echo 'oops` is checked.
        tokens: list[str] = []
        for part in re.split(r"(&&|\|\||;|\||&|\n|\(|\)|`)", text):
            if part in SEPARATORS or part in ("(", ")", "`"):
                tokens.append(part)
            else:
                tokens += part.split()
        return tokens


# ---------------------------------------------------------------------------------------------------------------------
# Parsing


def is_redirect(token: str) -> bool:
    return bool(token) and set(token) <= set("<>&|0123456789") and ("<" in token or ">" in token)


def is_operator(token: str) -> bool:
    if token in SEPARATORS or token in OPENERS or token in CLOSERS:
        return True
    # A run of operators the lexer grouped, such as `;(`.
    return bool(token) and set(token) <= OPERATOR_CHARS


def parse(tokens: Sequence[str]) -> Iterator[tuple[str, Segment | None]]:
    """Yields ("cmd", Segment) per simple command, ("open"/"close", None) at subshells, ("pipe", None) at `|`."""
    current = Segment([])
    in_comment = False
    backtick_open = False
    piped = False
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if is_operator(token):
            in_comment = False
            if current.argv:
                current.piped_in = piped
                yield "cmd", current
            current = Segment([])
            piped = token in ("|", "|&")
            if piped:
                yield "pipe", None
            elif token == "`":
                backtick_open = not backtick_open
                yield ("open" if backtick_open else "close"), None
            elif token.endswith(("(", "{")):
                yield "open", None
            elif token.startswith((")", "}")):
                yield "close", None
            continue
        if in_comment:
            continue
        if token.startswith("#") and not current.argv:
            # A comment, skipped only up to the next operator: it can make the guard block more, never less.
            in_comment = True
            continue
        if is_redirect(token):
            if current.argv and current.argv[-1].isdigit():
                current.argv.pop()  # The file descriptor glued in front, as in `2>`.
            target = tokens[i] if i < len(tokens) and not is_operator(tokens[i]) else None
            if token == "<<<" and target is not None:
                current.herestrings.append(target)
            current.redirected = current.redirected or ">" in token
            if target is not None and not token.endswith("&"):
                i += 1
            continue
        current.argv.append(token)
    if current.argv:
        current.piped_in = piped
        yield "cmd", current


def substitutions(word: str) -> list[str]:
    """The commands inside `$(...)` and backticks within one word, including quoted ones."""
    found: list[str] = []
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
            found.append(word[i + 1 :] if j < 0 else word[i + 1 : j])
            i = len(word) if j < 0 else j + 1
        else:
            i += 1
    return [inner for inner in found if inner.strip()]


# ---------------------------------------------------------------------------------------------------------------------
# Resolving directories


def resolve_dir(base: str | None, target: str | None) -> str | None:
    """Where `cd target` (or `git -C target`) lands from `base`; None when that can't be known before it runs."""
    if base is None:
        return None
    if target is None:
        return os.path.expanduser("~")
    if target in ("$(git rev-parse --show-toplevel)", "`git rev-parse --show-toplevel`"):
        return toplevel(base)
    if target == "-" or "$" in target or "`" in target or GLOB.search(target):
        return None
    target = os.path.expanduser(target)
    path = os.path.normpath(target if os.path.isabs(target) else os.path.join(base, target))
    return path if os.path.isdir(path) else None


def toplevel(cwd: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=GIT_CALL_SECONDS,
            check=False,
        )
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    return (result.stdout.strip() or None) if result.returncode == 0 else None


# ---------------------------------------------------------------------------------------------------------------------
# Classifying: shell level


def strip_prefix(argv: list[str], cwd: str | None) -> tuple[list[str], str | None, bool]:
    """Drops shell keywords, VAR=value assignments and wrappers, keeping what they run, where they run it, and whether
    a wrapper appends arguments the guard can't see (xargs)."""
    fed = False
    i = 0
    while i < len(argv):
        word = argv[i]
        wrapper = WRAPPERS.get(os.path.basename(word))
        if word in KEYWORDS or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word):
            i += 1
        elif wrapper is not None:
            fed = fed or wrapper.feeds_args
            i += 1
            while i < len(argv) and argv[i].startswith("-") and argv[i] != "--":
                option = argv[i]
                i += 1
                head, _, inline = option.partition("=")
                if head in wrapper.changes_dir:
                    cwd = resolve_dir(cwd, inline or (argv[i] if i < len(argv) else None))
                if option in wrapper.takes_value:
                    i += 1
            if i < len(argv) and argv[i] == "--":
                i += 1
            i += wrapper.positionals
        else:
            break
    return argv[i:], cwd, fed


def shell_command_string(argv: list[str]) -> str | None:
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
        elif word.startswith(("-", "+")) and not word.startswith("--"):
            wants_c = wants_c or "c" in word[1:]
            i += 1
        elif word.startswith("--"):
            i += 1
        else:
            break
    return argv[i] if wants_c and i < len(argv) else None


def classify(command: str, cwd: str | None, depth: int = 0) -> list[Risk]:
    """Every git invocation in `command` that may discard work, with the directory each one acts on."""
    if depth > MAX_DEPTH:
        return [Risk("a command nested deeper than craft follows", cwd, unknown_reason="it is nested too deeply")]
    risks: list[Risk] = []
    stack: list[str | None] = []
    here = cwd
    changed = UNCHANGED  # What an earlier command in this line may have changed on disk.
    echoed: str | None = None  # What the previous command printed, for `echo '...' | sh`.
    for kind, segment in parse(tokenize(command)):
        if kind == "open":
            stack.append(here)
        elif kind == "close":
            here = stack.pop() if stack else here
        elif kind == "cmd" and segment is not None:
            here, changed, echoed, found = _classify_segment(segment, here, changed, echoed, depth)
            risks += found
    return risks


# How much earlier commands in the same line may have changed, in increasing order. Git commands that change the
# repository (add, commit, checkout, pull, ...) can't create ignored files, so ignored-file checks stay exact after
# them; anything else (a build, a redirect, a script, `git stash pop` of an --all stash) may have changed any file.
UNCHANGED, GIT_CHANGED, ANY_CHANGED = 0, 1, 2


def _classify_segment(
    segment: Segment, here: str | None, changed: int, echoed: str | None, depth: int
) -> tuple[str | None, int, str | None, list[Risk]]:
    """Classifies one simple command. Returns the new (directory, what may have changed, echoed text, risks)."""
    argv, where, fed = strip_prefix(segment.argv, here)
    risks = [risk for word in argv for inner in substitutions(word) for risk in classify(inner, where, depth + 1)]
    if not argv:
        return here, changed, None, risks
    name = os.path.basename(argv[0])
    prints = " ".join(argv[1:]) if name in ("echo", "printf") else None

    def after_earlier(found: list[Risk]) -> list[Risk]:
        if changed == ANY_CHANGED:
            return [_after_changes(risk) for risk in found]
        if changed == GIT_CHANGED:
            return [_after_git_changes(risk) for risk in found]
        return found

    if name in ("cd", "pushd", "chdir"):
        operands = [a for a in argv[1:] if a not in ("-L", "-P", "-e", "-@")]
        return resolve_dir(where, operands[0] if operands else None), changed, None, risks
    if name == "popd":
        return None, changed, None, risks
    if name in SHELLS:
        inner = shell_command_string(argv)
        sources = [inner] if inner is not None else list(segment.herestrings)
        if inner is None and segment.piped_in and echoed is not None:
            sources.append(echoed)
        for source in sources:
            risks += after_earlier(classify(source, where, depth + 1))
        return here, ANY_CHANGED, None, risks
    if name == "eval":
        risks += after_earlier(classify(" ".join(argv[1:]), where, depth + 1))
        return here, ANY_CHANGED, None, risks
    if name == "find":
        executed = find_exec_command(argv)
        if executed:
            # Each found path is appended to the command, like xargs: its arguments can't be known in advance.
            _, _, _, found = _classify_segment(Segment(["xargs", *executed]), where, changed, None, depth)
            risks += found
        return here, ANY_CHANGED, None, risks
    if name == "git":
        risk, mutates = classify_git(argv[1:], where, segment.argv, depth, fed)
        if risk is not None:
            risks += after_earlier([risk])
        restores_files = "stash" in argv and ("pop" in argv or "apply" in argv)
        level = ANY_CHANGED if segment.redirected or restores_files else GIT_CHANGED if mutates else UNCHANGED
        return here, max(changed, level), None, risks
    level = ANY_CHANGED if segment.redirected or name not in READ_ONLY else UNCHANGED
    return here, max(changed, level), prints, risks


def find_exec_command(argv: list[str]) -> list[str]:
    """The command `find -exec ... ;` (or -execdir, -ok, -okdir) runs, without the `{}` placeholders."""
    for i, word in enumerate(argv):
        if word in ("-exec", "-execdir", "-ok", "-okdir"):
            command: list[str] = []
            for part in argv[i + 1 :]:
                if part in (";", "\\;", "+"):
                    break
                if part != "{}":
                    command.append(part)
            return command
    return []


def _after_git_changes(risk: Risk) -> Risk:
    """After earlier git commands, an ignored-file check stays exact; widen it to every untracked file, since those
    commands may change what .gitignore covers. Any other check can't be trusted."""
    if risk.unknown_reason is None and risk.checks == ("overlap-ignored",):
        risk.checks = ("overlap-all",)
        return risk
    return _after_changes(risk)


def _after_changes(risk: Risk) -> Risk:
    if risk.unknown_reason is None:
        risk.unknown_reason = "an earlier command in the same line may change the repository first"
    return risk


# ---------------------------------------------------------------------------------------------------------------------
# Classifying: git level


def matches(word: str, flag: str) -> bool:
    """Whether `word` is `flag`. Long options match by prefix, as git accepts unambiguous abbreviations; short flags
    match inside bundles (`-xdf`)."""
    if flag.startswith("--"):
        head = word.split("=", 1)[0]
        return len(head) > 2 and head.startswith("--") and flag.startswith(head)
    if word == flag:
        return True
    return len(flag) == 2 and word.startswith("-") and not word.startswith("--") and flag[1] in word[1:]


def has(words: Sequence[str], *flags: str) -> bool:
    return any(matches(word, flag) for word in words for flag in flags)


@dataclass
class Invocation:
    """One git subcommand's arguments, split the way the classifiers need them."""

    sub: str
    options: list[str]  # Everything before `--`.
    operands: list[str]  # Non-option words before `--`, without option values.
    after: list[str]  # Paths after `--`.
    cwd: str | None
    config: dict[str, str]  # From `git -c key=value`, keys lower-cased.

    @classmethod
    def build(cls, sub: str, rest: list[str], cwd: str | None, config: dict[str, str]) -> Invocation:
        if "--" in rest:
            cut = rest.index("--")
            before, after = rest[:cut], rest[cut + 1 :]
        else:
            before, after = rest, []
        value_options = SUBCOMMAND_VALUE_OPTIONS.get(sub, frozenset())
        operands: list[str] = []
        skip = False
        for word in before:
            if skip:
                skip = False
            elif word.startswith("-"):
                skip = word in value_options
            else:
                operands.append(word)
        return cls(sub, before, operands, after, cwd, config)

    def has(self, *flags: str) -> bool:
        return has(self.options, *flags)

    def risk(self, summary: str, checks: Sequence[str] = (), paths: Sequence[str] = (), **extra: object) -> Risk:
        return Risk(summary, self.cwd, tuple(checks), tuple(paths), **extra)  # type: ignore[arg-type]

    def looks_like_path(self, word: str) -> bool:
        if word in (".", ":/") or word.startswith(":") or GLOB.search(word):
            return True
        return self.cwd is not None and os.path.exists(os.path.join(self.cwd, word))


def classify_git(
    args: list[str], cwd: str | None, raw: list[str], depth: int, fed: bool = False
) -> tuple[Risk | None, bool]:
    """(the risk this git invocation carries, whether it may change the repository)."""
    here = cwd
    opaque = any(word.startswith(("GIT_DIR=", "GIT_WORK_TREE=")) for word in raw)
    config: dict[str, str] = {}
    i = 0
    while i < len(args) and args[i].startswith("-"):
        option = args[i]
        if option in GIT_GLOBAL_VALUE_OPTIONS and i + 1 < len(args):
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
        opaque = opaque or option.startswith(("--git-dir=", "--work-tree="))
        i += 1
    if i >= len(args):
        return None, False
    sub, rest = args[i], args[i + 1 :]

    if sub == "submodule" and rest[:1] == ["foreach"]:
        inner = " ".join(word for word in rest[1:] if not word.startswith("--"))
        found = classify(inner, None, depth + 1)
        return (found[0] if found else None), True

    invocation = Invocation.build(sub, rest, here, config)
    classifier = CLASSIFIERS.get(sub)
    risk = classifier(invocation) if classifier else None
    if fed and classifier is not None:
        # xargs or find appends more arguments, such as paths, that the guard can't see.
        why = "its arguments come from another command's output"
        risk = risk or Risk(f"git {sub} with arguments from xargs or find may discard work", here)
        risk.unknown_reason = risk.unknown_reason or why
    if risk is not None and risk.unknown_reason is None:
        if opaque:
            risk.unknown_reason = "the repository is set by --git-dir, --work-tree or GIT_DIR"
        elif here is None:
            risk.unknown_reason = "craft couldn't work out which directory it runs in"
    return risk, not git_read_only(invocation)


def git_read_only(inv: Invocation) -> bool:
    if inv.sub in GIT_READ_ONLY:
        return True
    words = inv.operands
    if inv.sub in ("branch", "tag"):
        return not words or inv.has("--list", "-l")
    if inv.sub == "remote":
        return not words or words[0] in ("show", "get-url")
    if inv.sub == "config":
        return inv.has("--get", "--get-all", "--list", "-l", "--get-regexp")
    if inv.sub in ("stash", "worktree"):
        return words[:1] in (["list"], ["show"])
    if inv.sub == "reflog":
        return not words or words[0] == "show"
    return False


def _reset(inv: Invocation) -> Risk | None:
    target = inv.operands[0] if inv.operands else None
    if inv.has("--hard"):
        checks = ["tracked", "overlap-all"] if target else ["tracked"]
        summary = "git reset --hard discards uncommitted changes and overwrites files in its way"
        return inv.risk(summary, checks, inv.after, target=target)
    if inv.has("--merge"):
        return inv.risk("git reset --merge can discard staged changes", ["tracked"], inv.after)
    if inv.has("--keep") and target:
        return inv.risk(
            f"git reset --keep overwrites ignored files that {target} tracks", ["overlap-ignored"], target=target
        )
    return None


def _checkout_or_switch(inv: Invocation) -> Risk | None:
    sub = inv.sub
    if sub == "checkout":
        paths_risk = _checkout_paths(inv)
        if paths_risk is not None:
            return paths_risk
    creating = inv.has("-b", "-B", "--orphan") if sub == "checkout" else inv.has("-c", "-C", "--orphan")
    forced = inv.has("-f", "--force") or (sub == "switch" and inv.has("--discard-changes"))
    # The branch moved to, or when creating one, its start point (the new name was an option's value).
    target = inv.operands[0] if inv.operands else None
    if creating and target is None:
        return None
    if forced:
        checks = ["tracked", "overlap-all"] if target else ["tracked"]
        flag = "--force" if inv.has("-f", "--force") else "--discard-changes"
        return inv.risk(
            f"git {sub} {flag} discards uncommitted changes and overwrites files in its way", checks, target=target
        )
    if target and target != "-":
        return inv.risk(f"git {sub} overwrites ignored files that {target} tracks", ["overlap-ignored"], target=target)
    return None


def _checkout_paths(inv: Invocation) -> Risk | None:
    """`git checkout` used to overwrite paths rather than to switch branches."""
    summary = "git checkout <paths> overwrites uncommitted changes in those paths"
    if inv.has("-p", "--patch"):
        return inv.risk("git checkout --patch discards the hunks it is told to", ["tracked"], inv.after)
    if inv.has("--pathspec-from-file"):
        return inv.risk("git checkout --pathspec-from-file overwrites changes in the listed paths", ["tracked"])
    if inv.after:
        # With a commit before `--`, files untracked here but present in that commit are overwritten too.
        return inv.risk(summary, ["tracked", "untracked"] if inv.operands else ["tracked"], inv.after)
    if inv.has("-b", "-B", "--orphan") or not inv.operands:
        return None
    if inv.cwd is None:
        return inv.risk(
            "git checkout may overwrite uncommitted changes",
            unknown_reason="craft couldn't tell whether its arguments are paths",
        )
    paths = [word for word in inv.operands if inv.looks_like_path(word)]
    return inv.risk(summary, ["tracked"], paths) if paths else None


def _restore(inv: Invocation) -> Risk | None:
    if inv.has("-S", "--staged") and not inv.has("-W", "--worktree"):
        return None
    if inv.has("--pathspec-from-file"):
        return inv.risk("git restore --pathspec-from-file discards changes in the listed paths", ["tracked"])
    paths = inv.after or inv.operands
    if not paths:
        return None  # git refuses: "you must specify path(s) to restore".
    checks = ["tracked", "untracked"] if inv.has("-s", "--source") else ["tracked"]
    return inv.risk("git restore discards uncommitted changes in those paths", checks, paths)


def _clean(inv: Invocation) -> Risk | None:
    if inv.has("-n", "--dry-run", "-i", "--interactive"):
        return None
    if inv.has("-X"):
        checks = ["ignored"]
    elif inv.has("-x"):
        checks = ["untracked", "ignored"]
    else:
        checks = ["untracked"]
    forced = inv.has("-f", "--force") or inv.config.get("clean.requireforce") in ("false", "no", "off", "0")
    return inv.risk(
        "git clean deletes files git doesn't track", checks if forced else ["require-force", *checks], inv.after
    )


def _rm(inv: Invocation) -> Risk | None:
    if not inv.has("-f", "--force") or inv.has("--cached"):
        return None
    if inv.has("--pathspec-from-file"):
        return inv.risk("git rm --force deletes the listed files with their changes", ["tracked"])
    return inv.risk("git rm --force deletes files with uncommitted changes", ["tracked"], inv.after or inv.operands)


def _mv(inv: Invocation) -> Risk | None:
    if inv.has("-f", "--force") and len(inv.operands) >= 2:
        return inv.risk("git mv --force overwrites its destination", ["tracked", "untracked"], [inv.operands[-1]])
    return None


def _abort(inv: Invocation) -> Risk | None:
    if inv.has("--abort"):
        return inv.risk(f"git {inv.sub} --abort can discard uncommitted changes", ["tracked"])
    return None


def _merge_like(inv: Invocation) -> Risk | None:
    """merge, pull, rebase and cherry-pick bring in another commit's files, overwriting ignored files it tracks."""
    aborted = _abort(inv)
    if aborted is not None or inv.has("--continue", "--skip", "--quit", "--edit-todo", "--show-current-patch"):
        return aborted
    words = inv.operands
    target: str | None
    if inv.sub == "pull":
        target = _pull_target(words)
    elif inv.sub == "rebase":
        target = words[0] if words else "@{upstream}"
    else:
        target = words[0] if words else None
    if target is None:
        return None
    return inv.risk(f"git {inv.sub} overwrites ignored files that {target} tracks", ["overlap-ignored"], target=target)


def _pull_target(words: list[str]) -> str:
    """The commit `git pull [remote [branch]]` merges, as last fetched: the incoming commits aren't known before the
    fetch, so this compares against the remote-tracking ref."""
    if len(words) < 2:
        return "@{upstream}"
    remote, branch = words[0], words[1]
    return branch if remote == "." else f"{remote}/{branch}"


def _sparse_checkout(inv: Invocation) -> Risk | None:
    if inv.operands[:1] in (["set"], ["reapply"], ["init"]):
        return inv.risk(
            f"git sparse-checkout {inv.operands[0]} deletes ignored files in directories it removes", ["ignored"]
        )
    return None


def _read_tree(inv: Invocation) -> Risk | None:
    if inv.has("-u") and inv.has("--reset"):
        return inv.risk("git read-tree -u --reset overwrites the working tree", ["tracked"])
    return None


def _checkout_index(inv: Invocation) -> Risk | None:
    if inv.has("-f", "--force"):
        return inv.risk(
            "git checkout-index --force overwrites the working tree", ["tracked"], inv.after or inv.operands
        )
    return None


def _worktree(inv: Invocation) -> Risk | None:
    if inv.operands[:1] != ["remove"]:
        return None
    target = inv.operands[1:2]
    return inv.risk(
        "git worktree remove deletes that worktree's files", ["worktree"], target, force=inv.has("-f", "--force")
    )


def _submodule(inv: Invocation) -> Risk | None:
    action = inv.operands[0] if inv.operands else ""
    if action in ("update", "deinit") and inv.has("-f", "--force"):
        return inv.risk(
            f"git submodule {action} --force can discard changes in submodules",
            unknown_reason="craft doesn't check inside submodules",
        )
    return None


def _stash(inv: Invocation) -> Risk | None:
    action = inv.operands[0] if inv.operands else ""
    if action in ("drop", "clear"):
        return inv.risk(f"git stash {action} deletes saved work", ["stash"])
    return None


def _update_ref(inv: Invocation) -> Risk | None:
    if inv.has("-d") and any(word in ("refs/stash", "stash") for word in inv.operands):
        return inv.risk("deleting refs/stash deletes every stash entry", ["stash"])
    return None


def _reflog(inv: Invocation) -> Risk | None:
    action, refs = (inv.operands[0], inv.operands[1:]) if inv.operands else ("", [])
    if action in ("expire", "delete") and (
        inv.has("--all") or any(ref.startswith(("stash", "refs/stash")) for ref in refs)
    ):
        return inv.risk(f"git reflog {action} can delete stash entries", ["stash"])
    return None


CLASSIFIERS: dict[str, Callable[[Invocation], Risk | None]] = {
    "reset": _reset,
    "checkout": _checkout_or_switch,
    "switch": _checkout_or_switch,
    "restore": _restore,
    "clean": _clean,
    "rm": _rm,
    "mv": _mv,
    "merge": _merge_like,
    "pull": _merge_like,
    "rebase": _merge_like,
    "cherry-pick": _merge_like,
    "sparse-checkout": _sparse_checkout,
    "revert": _abort,
    "am": _abort,
    "read-tree": _read_tree,
    "checkout-index": _checkout_index,
    "worktree": _worktree,
    "submodule": _submodule,
    "stash": _stash,
    "update-ref": _update_ref,
    "reflog": _reflog,
}


# ---------------------------------------------------------------------------------------------------------------------
# Checking what would be lost


class CannotTell(Exception):  # noqa: N818 - control flow, not an error report.
    """git couldn't answer in time, or at all."""


class Clock:
    def __init__(self, budget: float) -> None:
        self.deadline = time.monotonic() + budget

    def remaining(self) -> float:
        return self.deadline - time.monotonic()


def run_git(clock: Clock, cwd: str, *args: str) -> str | None:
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
            check=False,
        )
    except (subprocess.TimeoutExpired, ValueError, OSError) as error:
        raise CannotTell from error
    return result.stdout if result.returncode == 0 else None


def plural(count: int, noun: str) -> str:
    if count == 1:
        return f"1 {noun}"
    return f"{count} {noun[:-1]}ies" if noun.endswith("y") else f"{count} {noun}s"


def status_counts(clock: Clock, cwd: str, kinds: Sequence[str], paths: Sequence[str]) -> dict[str, int]:
    """How many changed tracked, untracked and ignored files `git status` reports, limited to `paths`."""
    untracked = "all" if ("untracked" in kinds or "ignored" in kinds) else "no"
    args = ["status", "--porcelain=v1", "-z", f"--untracked-files={untracked}"]
    if "ignored" in kinds:
        args.append("--ignored")
    if paths:
        args += ["--", *paths]
    status = run_git(clock, cwd, *args)
    if status is None:
        raise CannotTell
    counts = {"tracked": 0, "untracked": 0, "ignored": 0}
    entries = iter(status.split("\0"))
    for entry in entries:
        if not entry:
            continue
        code = entry[:2]
        if code[0] in "RC":
            next(entries, None)  # A rename or copy is followed by its original path.
        counts["untracked" if code == "??" else "ignored" if code == "!!" else "tracked"] += 1
    return counts


def overwritten(clock: Clock, cwd: str, target: str, ignored_only: bool) -> int:
    """How many untracked (or only ignored) files on disk `target` tracks, which moving to it would overwrite."""
    if run_git(clock, cwd, "rev-parse", "--verify", "--quiet", f"{target}^{{tree}}") is None:
        return 0  # Not a commit: git itself refuses, or the word is a path handled elsewhere.
    args = ["ls-files", "--others", "--directory", "--full-name", "-z"]
    if ignored_only:
        args += ["--ignored", "--exclude-standard"]
    others = run_git(clock, cwd, *args)
    tree = run_git(clock, cwd, "ls-tree", "-r", "-z", "--name-only", "--full-tree", target)
    if others is None or tree is None:
        raise CannotTell
    entries = [entry for entry in others.split("\0") if entry]
    files = {entry for entry in entries if not entry.endswith("/")}
    dirs = {entry.rstrip("/") for entry in entries if entry.endswith("/")}

    def on_disk(path: str) -> bool:
        parts = path.split("/")
        return path in files or any("/".join(parts[:n]) in dirs for n in range(1, len(parts)))

    return sum(1 for path in tree.split("\0") if path and on_disk(path))


def describe(counts: dict[str, int], kinds: Sequence[str]) -> str:
    labels = {"tracked": "changed tracked file", "untracked": "untracked file", "ignored": "ignored file"}
    return ", ".join(
        plural(counts[k], labels[k]) for k in ("tracked", "untracked", "ignored") if k in kinds and counts[k]
    )


def at_stake(risk: Risk, clock: Clock) -> Outcome:
    """What running this invocation would lose."""
    if risk.unknown_reason is not None or risk.cwd is None:
        return Unknown(risk.unknown_reason or "craft couldn't work out which directory it runs in")
    cwd = risk.cwd
    if run_git(clock, cwd, "rev-parse", "--is-inside-work-tree") is None:
        return Safe()  # Not a repository: git itself refuses.

    if "stash" in risk.checks:
        stashes = run_git(clock, cwd, "stash", "list")
        if stashes is None:
            raise CannotTell
        count = len(stashes.splitlines())
        return Loses(plural(count, "stash entry")) if count else Safe()

    if "worktree" in risk.checks:
        return _worktree_at_stake(risk, cwd, clock)

    checks = list(risk.checks)
    if "require-force" in checks:
        value = (run_git(clock, cwd, "config", "--type=bool", "clean.requireForce") or "true").strip()
        if value != "false":
            return Safe()  # git refuses to clean without -f.
        checks.remove("require-force")

    phrases: list[str] = []
    kinds = [kind for kind in checks if kind in ("tracked", "untracked", "ignored")]
    if kinds:
        described = describe(status_counts(clock, cwd, kinds, risk.paths), kinds)
        if described:
            phrases.append(described)
    for kind in ("overlap-all", "overlap-ignored"):
        if kind in checks and risk.target:
            count = overwritten(clock, cwd, risk.target, ignored_only=(kind == "overlap-ignored"))
            if count:
                noun = "ignored file" if kind == "overlap-ignored" else "untracked or ignored file"
                phrases.append(f"{plural(count, noun)} that {risk.target} would overwrite")
    return Loses(", ".join(phrases)) if phrases else Safe()


def _worktree_at_stake(risk: Risk, cwd: str, clock: Clock) -> Outcome:
    target = resolve_dir(cwd, risk.paths[0]) if risk.paths else None
    if target is None:
        return Unknown("craft couldn't find that worktree")
    counts = status_counts(clock, target, ["tracked", "untracked", "ignored"], [])
    if not risk.force and (counts["tracked"] or counts["untracked"]):
        return Safe()  # git refuses to remove a worktree with changes unless forced.
    described = describe(counts, ["tracked", "untracked", "ignored"] if risk.force else ["ignored"])
    return Loses(f"{described} in {target}") if described else Safe()


# ---------------------------------------------------------------------------------------------------------------------
# Deciding


def decide(command: str, cwd: str | None) -> str | None:
    """The reason to block, or None to let the command through."""
    clock = Clock(GIT_TOTAL_SECONDS)
    reasons: list[str] = []
    for risk in classify(command, cwd):
        try:
            outcome = at_stake(risk, clock)
        except CannotTell:
            outcome = Unknown("its git checks didn't finish in time")
        if isinstance(outcome, Unknown):
            reasons.append(f"{risk.summary}, and {outcome.why}")
        elif isinstance(outcome, Loses):
            where = "" if "worktree" in risk.checks else f" in {risk.cwd}"
            reasons.append(f"{risk.summary}: {outcome.what}{where} would be lost")
    if not reasons:
        return None
    return (
        "craft: "
        + "; ".join(reasons)
        + ". Blocked: tell the user what would be lost. To keep it, commit or run `git stash push -u` first, then"
        " retry; to discard it, the user runs the command themselves."
    )


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read())
        command = payload["tool_input"]["command"]
        cwd = payload.get("cwd")
    except (ValueError, KeyError, TypeError, AttributeError):
        print("craft guard: could not read the hook payload, so this command was not checked.", file=sys.stderr)
        return 1
    if not isinstance(command, str) or not command.strip():
        return 0
    reason = decide(command, cwd if isinstance(cwd, str) and os.path.isabs(cwd) else None)
    if reason is not None:
        decision = {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}
        print(json.dumps({"hookSpecificOutput": decision}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
