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
    "readlink", "stat", "file", "diff", "less", "more", "tree", "du", "df", "set", "export", "unset", "local",
    "declare", "readonly", "typeset", "alias", "unalias", "shopt", "mkdir",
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
    "apply": frozenset({"-p", "-C", "--directory", "--exclude", "--include", "--whitespace"}),
    "cherry-pick": frozenset({"-m", "--mainline", "--strategy", "-X", "--strategy-option"}),
    "sparse-checkout": frozenset(),
}
GLOB = re.compile(r"[*?\[]")
HEREDOC = re.compile(r"<<(-?)[ \t]*(?:(['\"])([A-Za-z_][\w.-]*)\2|(\\?)([A-Za-z_][\w.-]*))")
REPO_VARIABLE = re.compile(r"^GIT_(DIR|WORK_TREE|INDEX_FILE|COMMON_DIR|CEILING_DIRECTORIES|CONFIG\w*)=")
BRACE_EXPANSION = re.compile(r"\{[^{}]*(?:,|\.\.)[^{}]*\}")  # {a,b} and {1..3}, not stash@{0}.
# Stand-ins for a backtick and `$(` that quoting makes plain text, so they aren't taken for commands. They are put back
# when that text is itself run by a shell (`bash -c '...'`), which does run them.
TICK_MARK, PAREN_MARK = "", ""
MAX_CHARS = 200_000  # Longer commands block: Python's shell lexer gets too slow to finish inside the hook's limit.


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
    dry_run: tuple[str, ...] = ()  # A git command that lists, one per line, what this one would delete.
    dry_run_noun: str = "file"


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
    targets: list[str] = field(default_factory=list)  # Redirect targets, whose substitutions run.
    piped_in: bool = False


# ---------------------------------------------------------------------------------------------------------------------
# Tokenizing


def prepare(command: str) -> str:
    """Reads the command the way bash does, in one pass, and rewrites it for the tokenizer. It joins line
    continuations; drops comments (a `#` that starts a word, outside quotes and substitutions, to the end of the line);
    marks backticks and `$(` inside single quotes as text; reads `$'...'` as a quoted string; turns unquoted backticks
    and `<(...)` into `$(...)`; and handles heredocs: a body a shell reads stays as commands, an unquoted body keeps
    only the substitutions in it, and a quoted body is dropped."""
    out: list[str] = []
    stack: list[str] = []  # Open contexts: '"' (double quotes), ")" (a substitution or subshell inside one), "`".
    pending: list[tuple[str, bool, str]] = []  # Heredocs whose bodies start at the next line: (delimiter, tabs, kind).
    line_start, shell_line = 0, False
    i, n = 0, len(command)
    while i < n:
        c = command[i]
        top = stack[-1] if stack else None
        if c == "\\" and i + 1 < n:
            following = command[i + 1]
            if following == "\n":
                pass  # A line continuation: the two lines join.
            elif following == "`":
                out.append(TICK_MARK)
            elif command.startswith("$(", i + 1):
                out.append("\\$" + PAREN_MARK)
                i += 1
            else:
                out.append(command[i : i + 2])
            i += 2
            continue
        if c == "'" and top != '"':
            end = command.find("'", i + 1)
            end = n if end < 0 else end
            out.append("'" + as_text(command[i + 1 : end]) + ("'" if end < n else ""))
            i = end + 1
            continue
        if c == '"':
            nested = '"' in stack[:-1] or (top != '"' and '"' in stack)
            if top == '"':
                stack.pop()
            else:
                stack.append('"')
            out.append('\\"' if nested else '"')
            i += 1
            continue
        elif top == '"':
            if command.startswith("$(", i):
                stack.append(")")
                out.append("$(")
                i += 2
                continue
        elif command.startswith("$'", i):
            end = i + 2
            while end < n and command[end] != "'":
                end += 2 if command[end] == "\\" else 1
            decoded = command[i + 2 : end].replace("\\n", "\n").replace("\\t", "\t").replace("\\'", "'")
            out.append(shlex.quote(as_text(decoded)))
            i = end + 1
            continue
        elif command.startswith("$((", i):
            end = command.find("))", i)
            end = n if end < 0 else end + 2
            out.append(command[i:end])
            i = end
            continue
        elif command.startswith("$(", i) or (c in "<>" and command.startswith("(", i + 1)):
            stack.append(")")
            out.append("$(")
            i += 2
            continue
        elif c == "(" and top == ")":
            stack.append(")")
        elif c == ")" and top == ")":
            stack.pop()
        elif c == "`":
            # An unquoted `...` is $(...): its output is part of the word it sits in, such as a path.
            if top == "`":
                stack.pop()
                out.append(")")
            else:
                stack.append("`")
                out.append("$(")
            i += 1
            continue
        elif c == "#" and not stack and word_start(command, i):
            while i < n and command[i] != "\n":
                i += 1
            continue
        elif command.startswith("<<", i) and not command.startswith("<<<", i):
            match = HEREDOC.match(command, i)
            if match is not None:
                if not pending:
                    # A shell named anywhere on the line, before or after `<<`, reads the body.
                    line_end = command.find("\n", i)
                    shell_line = names_shell(command[line_start : n if line_end < 0 else line_end])
                quoted = bool(match.group(2) or match.group(4))
                kind = "shell" if shell_line else "data" if quoted else "expand"
                pending.append((match.group(3) or match.group(5), match.group(1) == "-", kind))
                out.append(match.group(0))
                i = match.end()
                continue
        elif c == "\n" and pending:
            out.append("\n")
            i = _heredoc_bodies(command, i + 1, pending, out)
            pending = []
            line_start = i
            continue
        if c == "\n":
            line_start = i + 1
        out.append(c)
        i += 1
    return "".join(out)


def _heredoc_bodies(command: str, i: int, pending: list[tuple[str, bool, str]], out: list[str]) -> int:
    """Reads the heredoc bodies that start at `i` into `out`, and returns where the command goes on."""
    for delimiter, strips_tabs, kind in pending:
        body: list[str] = []
        while i < len(command):
            end = command.find("\n", i)
            end = len(command) if end < 0 else end
            line, i = command[i:end], end + 1
            if (line.lstrip("\t") if strips_tabs else line) == delimiter:
                break
            body.append(line)
        if kind == "shell":
            out.append(prepare("\n".join(body)) + "\n")
        elif kind == "expand":
            found = [inner for line in body for inner in substitutions(line)]
            out.append("".join(f"$({inner}) ;" for inner in found) + "\n")
        else:
            out.append("\n")
    return i


def names_shell(text: str) -> bool:
    return any(command_name(word) in SHELLS for word in re.split(r"[\s|;&()]+", text))


def word_start(text: str, i: int) -> bool:
    return i == 0 or text[i - 1] in " \t\n;&|(<>"


def as_text(text: str) -> str:
    """Marks the backticks and `$(` in quoted text, so they aren't taken for commands."""
    return text.replace("`", TICK_MARK).replace("$(", "$" + PAREN_MARK)


def as_shell_text(text: str) -> str:
    """Text a shell is about to run: what quoting marked as text in it is live again."""
    return text.replace(TICK_MARK, "`").replace("$" + PAREN_MARK, "$(").replace(PAREN_MARK, "(")


def tokenize(command: str) -> list[str]:
    """Shell words and operators, close enough to bash for finding commands."""
    text = prepare(command).replace("\n", " \n ").replace("`", " ` ")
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


def split_operators(tokens: Sequence[str]) -> list[str]:
    """Splits runs of operators the lexer grouped, such as `;(`, into one token each."""
    out: list[str] = []
    for token in tokens:
        if len(token) > 1 and token not in SEPARATORS and set(token) <= OPERATOR_CHARS:
            j = 0
            while j < len(token):
                width = 2 if token[j : j + 2] in ("&&", "||", ";;", "|&") else 1
                out.append(token[j : j + width])
                j += width
        else:
            out.append(token)
    return out


def parse(tokens: Sequence[str]) -> Iterator[tuple[str, Segment | None]]:
    """Yields ("cmd", Segment) per simple command; ("open"/"close", None) at a subshell, which keeps its own directory,
    and ("open-group"/"close-group", None) at `{ ... }`, which doesn't; ("pipe", None) at `|`; ("and"/"or", None) at
    `&&` and `||`; ("bg", None) at `&`; and ("sep", None) where a list ends (`;`, a newline)."""
    tokens = split_operators(tokens)
    current = Segment([])
    backtick_open = False
    piped = False
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if is_operator(token):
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
            elif token == "{":
                yield "open-group", None
            elif token == "}":
                yield "close-group", None
            elif token.endswith(("(", "{")):
                yield "open", None
            elif token.startswith((")", "}")):
                yield "close", None
            elif token in ("&&", "||"):
                yield ("and" if token == "&&" else "or"), None
            elif token == "&":
                yield "bg", None
            else:
                yield "sep", None
            continue
        if is_redirect(token):
            if current.argv and current.argv[-1].isdigit():
                current.argv.pop()  # The file descriptor glued in front, as in `2>`.
            target = tokens[i] if i < len(tokens) and not is_operator(tokens[i]) else None
            if token == "<<<" and target is not None:
                current.herestrings.append(target)
            if target is not None:
                current.targets.append(target)
            current.redirected = current.redirected or ">" in token
            if target is not None:
                i += 1  # The file, or the descriptor of `2>&1`: not an argument.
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


def dynamic(word: str) -> bool:
    """Whether the shell builds this word when it runs (`$VAR`, `$(...)`, backticks, `{a,b}`), so it can't be read."""
    return "$" in word or "`" in word or TICK_MARK in word or bool(BRACE_EXPANSION.search(word))


def resolve_dir(base: str | None, target: str | None) -> str | None:
    """Where `cd target` (or `git -C target`) lands from `base`; None when that can't be known before it runs."""
    if target in ("$(git rev-parse --show-toplevel)", "`git rev-parse --show-toplevel`"):
        return toplevel(base) if base is not None else None
    if target is not None and (target == "-" or dynamic(target) or GLOB.search(target)):
        return None
    if target is None:
        return os.path.expanduser("~") if base is not None else None
    target = os.path.expanduser(target)
    if not os.path.isabs(target) and base is None:
        return None
    path = os.path.normpath(target if os.path.isabs(target) else os.path.join(base or "", target))
    return path if os.path.isdir(path) else None


# English output for the dry run's "Would remove", no index lock, and no fetching of missing objects in a partial clone.
GIT_ENV = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C", "GIT_NO_LAZY_FETCH": "1"}


def toplevel(cwd: str) -> str | None:
    budget = min(GIT_CALL_SECONDS, lookups.remaining())
    if budget <= 0:
        return None
    try:
        result = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=budget,
            env=GIT_ENV,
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
    split = False  # env -S has split its string already.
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
                if os.path.basename(word) == "env" and option.startswith("-S") and len(option) > 2:
                    inline, head = option[2:], "-S"
                if head in ("-S", "--split-string") and os.path.basename(word) == "env" and not split:
                    split = True
                    # env splits this string into the command and its first arguments.
                    if inline:
                        argv = [*argv[:i], *inline.split(), *argv[i:]]
                    elif i < len(argv):
                        argv = [*argv[:i], *argv[i].split(), *argv[i + 1 :]]
                    continue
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
            i += 2 if ("o" in word[1:] or "O" in word[1:]) else 1
        elif word.startswith("--"):
            i += 1
        else:
            break
    return argv[i] if wants_c and i < len(argv) else None


def classify(command: str, cwd: str | None, depth: int = 0) -> list[Risk]:
    """Every git invocation in `command` that may discard work, with the directory each one acts on. `command` is
    text a shell runs, so anything quoting marked as text in it is live again."""
    if depth > MAX_DEPTH:
        return [Risk("a command nested deeper than craft follows", cwd, unknown_reason="it is nested too deeply")]
    risks: list[Risk] = []
    stack: list[str | None] = []
    here = cwd
    changed = UNCHANGED  # What an earlier command in this line may have changed on disk.
    echoed: str | None = None  # What the previous command printed, for `echo '...' | sh`.
    # Whether the current directory is still known after a cd that may not have run. A cd after `&&` holds for the
    # commands joined to it by `&&`; a cd after `||`, in a pipeline, a conditional group or an if/while/for body
    # doesn't hold at all; a cd run in the background (`cd x &`) doesn't change this shell.
    prev_op: str | None = None  # "and" or "or" before the current command, None at the start of a list.
    chain_cd = False
    groups: list[bool] = []  # Per open `{ }` group: whether it runs only conditionally.
    blocks = 0  # Open if/while/until/for/case bodies.
    before_cd: str | None = cwd
    last_was_cd = False
    git_env = False  # An earlier command set a GIT_* variable, such as GIT_DIR, that later git commands may see.
    group_starts: list[str | None] = []
    group_before: str | None = cwd
    last_was_group = piped = False
    for kind, segment in parse(tokenize(as_shell_text(command))):
        cd_now, last_was_cd = last_was_cd, False
        group_now, last_was_group = last_was_group, False
        piped_now, piped = piped, kind == "pipe"
        if kind == "open":
            stack.append(here)
            prev_op = None
        elif kind == "close":
            here = stack.pop() if stack else here
        elif kind == "open-group":
            groups.append(prev_op is not None or blocks > 0 or piped_now)
            group_starts.append(here)
            prev_op = None
        elif kind == "close-group":
            if groups:
                groups.pop()
            group_before = group_starts.pop() if group_starts else here
            last_was_group = True
        elif kind == "pipe":
            if cd_now:
                here = before_cd  # Not the last stage of a pipeline: it runs in a subshell.
            elif group_now:
                here = group_before
        elif kind in ("and", "or"):
            if chain_cd and kind == "or":
                here, chain_cd = None, False
            prev_op = kind
        elif kind in ("sep", "bg"):
            if kind == "bg" and (cd_now or group_now):
                here = before_cd if cd_now else group_before
            elif chain_cd:
                here = None
            chain_cd, prev_op = False, None
        elif kind == "cmd" and segment is not None:
            first = segment.argv[0]
            blocks += first in ("if", "while", "until", "for", "case", "select")
            blocks = max(0, blocks - (first in ("fi", "done", "esac")))
            before_cd = here
            here, changed, echoed, found = _classify_segment(segment, here, changed, echoed, depth)
            if git_env:
                for risk in found:
                    risk.unknown_reason = risk.unknown_reason or "an earlier command sets a GIT_* variable"
            risks += found
            git_env = git_env or sets_git_env(segment.argv)
            last_was_cd = is_cd(segment)
            if last_was_cd:
                if segment.piped_in or prev_op == "or" or blocks or first in KEYWORDS or any(groups):
                    here = None  # zsh runs a pipeline's last stage in this shell, so a piped cd may hold too.
                elif prev_op == "and":
                    chain_cd = True
    return risks


def sets_git_env(argv: list[str]) -> bool:
    """`export GIT_DIR=...`, `declare -x GIT_WORK_TREE=...`, or a bare `GIT_DIR=...` on its own."""
    setters = ("export", "declare", "typeset", "readonly", "local")
    bare = all(re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word) for word in argv)
    return (bare or argv[0] in setters) and any(REPO_VARIABLE.match(word) for word in argv)


def is_cd(segment: Segment) -> bool:
    argv = strip_prefix(segment.argv, None)[0]
    return bool(argv) and os.path.basename(argv[0]) in ("cd", "pushd", "chdir", "popd")


# How much earlier commands in the same line may have changed, in increasing order. Git commands that change the
# repository (add, commit, checkout, pull, ...) can't create ignored files, so ignored-file checks stay exact after
# them; anything else (a build, a redirect, a script, `git stash pop` of an --all stash) may have changed any file.
UNCHANGED, GIT_CHANGED, ANY_CHANGED = 0, 1, 2


def _classify_segment(
    segment: Segment, here: str | None, changed: int, echoed: str | None, depth: int
) -> tuple[str | None, int, str | None, list[Risk]]:
    """Classifies one simple command. Returns the new (directory, what may have changed, echoed text, risks)."""
    argv, where, fed = strip_prefix(segment.argv, here)
    # Every word's substitutions run, including those in VAR=value assignments and wrapper options.
    words = [*segment.argv, *segment.targets]
    risks = [risk for word in words for inner in substitutions(word) for risk in classify(inner, where, depth + 1)]
    if not argv:
        return here, changed, None, risks
    if any(REPO_VARIABLE.match(word) for word in segment.argv[: len(segment.argv) - len(argv)]):
        for inner_risk in risks:
            inner_risk.unknown_reason = inner_risk.unknown_reason or "the command sets a GIT_* variable"
    name = command_name(argv[0])
    prints = printed(name, argv[1:])
    if name in ("tee", "cat") and segment.piped_in:
        prints = echoed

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
            if depth + 1 > MAX_DEPTH:
                return here, ANY_CHANGED, None, [*risks, *classify("", where, depth + 1)]
            in_matches = any(word in ("-execdir", "-okdir") for word in argv)
            _, _, _, found = _classify_segment(
                Segment(["xargs", *executed]), None if in_matches else where, changed, None, depth + 1
            )
            risks += found
        return here, ANY_CHANGED, None, risks
    if name == "git":
        risk, mutates = classify_git(argv[1:], where, segment.argv, depth, fed)
        if risk is not None:
            risks += after_earlier([risk])
        restores_files = "stash" in argv and ("pop" in argv or "apply" in argv)
        level = ANY_CHANGED if segment.redirected or restores_files else GIT_CHANGED if mutates else UNCHANGED
        return here, max(changed, level), None, risks
    if name not in READ_ONLY:
        # Any other command that runs git as one of its arguments (`arch -arm64 git ...`, `script -q f git ...`,
        # zsh's `noglob git ...`): check that git command too.
        for k, word in enumerate(argv[1:], start=1):
            if command_name(word) == "git":
                risk, _ = classify_git(argv[k + 1 :], where, segment.argv, depth, fed)
                if risk is not None:
                    risks += after_earlier([risk])
                break
    level = ANY_CHANGED if segment.redirected or name not in READ_ONLY else UNCHANGED
    return here, max(changed, level), prints, risks


def command_name(word: str) -> str:
    """The command a word names: `/usr/bin/git` and zsh's `=git` are git, and so is `GIT` on a case-insensitive disk."""
    return os.path.basename(word).lstrip("=").lower()


def printed(name: str, args: list[str]) -> str | None:
    """What `echo` or `printf` prints, for `echo '...' | sh`. printf and `echo -e` turn \\n and \\t into whitespace."""
    if name not in ("echo", "printf"):
        return None
    while name == "echo" and args and re.fullmatch(r"-[neE]+", args[0]):
        args = args[1:]
    # printf, `echo -e` and zsh's plain echo turn \n into a line break; take the reading that runs more.
    return " ".join(args).replace("\\n", "\n").replace("\\t", "\t")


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
                bundle_ends_in_value = not word.startswith("--") and len(word) > 2 and f"-{word[-1]}" in value_options
                skip = word in value_options or (bundle_ends_in_value and not any(
                    f"-{letter}" in value_options for letter in word[1:-1]))  # fmt: skip
            else:
                operands.append(word)
        return cls(sub, before, operands, after, cwd, config)

    def has(self, *flags: str) -> bool:
        return has([self.flags_only(word) for word in self.options], *flags)

    def flags_only(self, word: str) -> str:
        """A short-flag bundle up to the first flag that takes a value: the rest of the word is that value."""
        if not word.startswith("-") or word.startswith("--"):
            return word
        value_options = SUBCOMMAND_VALUE_OPTIONS.get(self.sub, frozenset())
        for j, letter in enumerate(word[1:], start=1):
            if f"-{letter}" in value_options:
                return word[: j + 1]
        return word

    def risk(self, summary: str, checks: Sequence[str] = (), paths: Sequence[str] = (), **extra: object) -> Risk:
        if any(dynamic(path) for path in paths):
            paths = (":/",)  # Paths the shell builds at run time could be any path in the repository.
        return Risk(summary, self.cwd, tuple(checks), tuple(paths), **extra)  # type: ignore[arg-type]

    def looks_like_path(self, word: str) -> bool:
        if word in (".", ":/") or word.startswith(":") or GLOB.search(word) or dynamic(word):
            return True
        return self.cwd is not None and os.path.exists(os.path.join(self.cwd, word))

    def value(self, *flags: str) -> str | None:
        """The value given to an option, as `-s X`, `-sX`, `--source=X` or `--source X`."""
        for i, word in enumerate(self.options):
            for flag in flags:
                if flag.startswith("--") and matches(word, flag):
                    _, eq, inline = word.partition("=")
                    if eq:
                        return inline
                    return self.options[i + 1] if i + 1 < len(self.options) else None
                if not flag.startswith("--") and word.startswith(flag) and not word.startswith("--"):
                    if len(word) > len(flag):
                        return word[len(flag) :]
                    return self.options[i + 1] if i + 1 < len(self.options) else None
        return None


def classify_git(
    args: list[str], cwd: str | None, raw: list[str], depth: int, fed: bool = False
) -> tuple[Risk | None, bool]:
    """(the risk this git invocation carries, whether it may change the repository)."""
    here = cwd
    opaque = any(REPO_VARIABLE.match(word) for word in raw)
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
                opaque = opaque or key.lower() in ("core.worktree", "core.excludesfile")
            elif option in ("--git-dir", "--work-tree"):
                opaque = True
            i += 2
            continue
        if option.startswith("-c") and len(option) > 2:  # `-ckey=value`, glued.
            opaque = opaque or option[2:].partition("=")[0].lower() in ("core.worktree", "core.excludesfile")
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
            risk.unknown_reason = "the repository or its ignore rules are set by the command itself"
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
    # The branch moved to, or when creating one, its start point (the new name was an option's value). A bare `-`, the
    # previous branch, reads as an option.
    target = inv.operands[0] if inv.operands else ("-" if "-" in inv.options else None)
    if creating and target is None:
        return None
    if forced:
        checks = ["tracked", "overlap-all"] if target else ["tracked"]
        flag = "--force" if inv.has("-f", "--force") else "--discard-changes"
        return inv.risk(
            f"git {sub} {flag} discards uncommitted changes and overwrites files in its way", checks, target=target
        )
    if target:
        name = "the previous branch" if target == "-" else target
        target = "@{-1}" if target == "-" else target
        return inv.risk(f"git {sub} overwrites ignored files that {name} tracks", ["overlap-ignored"], target=target)
    return None


def _checkout_paths(inv: Invocation) -> Risk | None:
    """`git checkout` used to overwrite paths rather than to switch branches."""
    summary = "git checkout <paths> overwrites uncommitted changes in those paths"
    if inv.has("-p", "--patch"):
        return inv.risk("git checkout --patch discards the hunks it is told to", ["tracked"], inv.after)
    if inv.has("--pathspec-from-file"):
        return inv.risk("git checkout --pathspec-from-file overwrites changes in the listed paths", ["tracked"])
    if inv.after:
        return _paths_from(inv, summary, inv.operands[0] if inv.operands else None, inv.after)
    if inv.has("-b", "-B", "--orphan") or not inv.operands:
        return None
    if inv.cwd is None:
        return inv.risk(
            "git checkout may overwrite uncommitted changes",
            unknown_reason="craft couldn't tell whether its arguments are paths",
        )
    paths = [word for word in inv.operands if inv.looks_like_path(word)]
    if not paths:
        return None
    commits = [word for word in inv.operands if word not in paths]
    return _paths_from(inv, summary, commits[0] if commits else None, paths)


def _paths_from(inv: Invocation, summary: str, commit: str | None, paths: Sequence[str]) -> Risk:
    """Overwriting paths, from the index or from a commit. From a commit, files on disk that the commit tracks but this
    branch doesn't (untracked or ignored) are overwritten too."""
    if commit is None:
        return inv.risk(summary, ["tracked"], paths)
    return inv.risk(summary, ["tracked", "overlap-all"], paths, target=commit)


def _restore(inv: Invocation) -> Risk | None:
    if inv.has("-S", "--staged") and not inv.has("-W", "--worktree"):
        return None
    summary = "git restore discards uncommitted changes in those paths"
    if inv.has("-p", "--patch"):
        return inv.risk("git restore --patch discards the hunks it is told to", ["tracked"], inv.after or inv.operands)
    if inv.has("--pathspec-from-file"):
        return inv.risk("git restore --pathspec-from-file discards changes in the listed paths", ["tracked"])
    paths = inv.after or [word for word in inv.operands if word != inv.value("-s", "--source")]
    if not paths:
        return None  # git refuses: "you must specify path(s) to restore".
    return _paths_from(inv, summary, inv.value("-s", "--source"), paths)


def _apply(inv: Invocation) -> Risk | None:
    """`git apply -R` takes changes back out of the working tree, which can be the uncommitted ones."""
    if inv.has("-R", "--reverse") and not inv.has("--cached", "--check", "--stat", "--numstat", "--summary"):
        return inv.risk("git apply --reverse can take uncommitted changes out of the working tree", ["tracked"])
    return None


def _clean(inv: Invocation) -> Risk | None:
    if inv.has("-n", "--dry-run", "-i", "--interactive"):
        return None
    flags = [flag for flag in ("-d", "-x", "-X") if inv.has(flag)]
    forces = sum(inv.flags_only(word).count("f") for word in inv.options if re.match(r"^-[^-]", word))
    forces += sum(1 for word in inv.options if matches(word, "--force"))
    if forces > 1:
        flags += ["-f", "-f"]  # With -n, lists the nested repositories a double -f deletes.
    excludes = [f"--exclude={value}" for value in _values(inv.options, "-e", "--exclude")]
    paths = inv.after or inv.operands
    if any(dynamic(path) for path in paths):
        paths = [":/"]
    forced = inv.has("-f", "--force") or inv.config.get("clean.requireforce") in ("false", "no", "off", "0")
    kind = "ignored file" if "-X" in flags else "untracked or ignored file" if "-x" in flags else "untracked file"
    return inv.risk(
        "git clean deletes files git doesn't track",
        [] if forced else ["require-force"],
        dry_run=("clean", "-n", *flags, *excludes, "--", *paths),
        dry_run_noun=kind,
    )


def _values(options: Sequence[str], short: str, long: str) -> list[str]:
    """Every value given to a repeatable option."""
    found: list[str] = []
    for i, word in enumerate(options):
        if word in (short, long) and i + 1 < len(options):
            found.append(options[i + 1])
        elif word.startswith(long + "="):
            found.append(word.partition("=")[2])
        elif word.startswith(short) and len(word) > len(short) and not word.startswith("--"):
            found.append(word[len(short) :])
    return found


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
    for flag in ("--abort", "--skip"):
        if inv.has(flag):
            return inv.risk(f"git {inv.sub} {flag} can discard uncommitted changes", ["tracked"])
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
        target = inv.value("--onto") or (words[0] if words else "@{upstream}")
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
    "apply": _apply,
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
    """git couldn't answer in time, or at all. `why` says which, for the reason Claude is given."""

    def __init__(self, why: str = "its git checks didn't finish in time") -> None:
        super().__init__(why)
        self.why = why


class Clock:
    def __init__(self, budget: float) -> None:
        self.deadline = time.monotonic() + budget

    def remaining(self) -> float:
        return self.deadline - time.monotonic()


# The git lookups made while reading the command (`cd "$(git rev-parse --show-toplevel)"`) share the checks' budget.
# decide() sets its deadline.
lookups = Clock(float("inf"))


def git_result(clock: Clock, cwd: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Runs a read-only git command. Raises CannotTell when it can't answer in time or at all."""
    budget = min(GIT_CALL_SECONDS, clock.remaining())
    if budget <= 0:
        raise CannotTell
    try:
        return subprocess.run(
            ["git", "-C", cwd, *args],
            capture_output=True,
            text=True,
            timeout=budget,
            env=GIT_ENV,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise CannotTell from error
    except OSError as error:
        raise CannotTell("craft couldn't run git") from error
    except ValueError as error:
        raise CannotTell("craft couldn't read git's answer") from error


def run_git(clock: Clock, cwd: str, *args: str) -> str | None:
    """git's stdout, or None when it exits non-zero."""
    result = git_result(clock, cwd, *args)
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
        raise CannotTell("git status failed")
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


def overwritten(clock: Clock, cwd: str, target: str, ignored_only: bool, paths: Sequence[str] = ()) -> int:
    """How many untracked (or only ignored) files on disk `target` tracks, which moving to it (or checking out `paths`
    from it) would overwrite."""
    if run_git(clock, cwd, "rev-parse", "--verify", "--quiet", f"{target}^{{tree}}") is None:
        return 0  # Not a commit: git itself refuses, or the word is a path handled elsewhere.
    limit = ["--", *paths] if paths and ":/" not in paths and not any(GLOB.search(path) for path in paths) else []
    args = ["ls-files", "--others", "--directory", "--full-name", "-z"]
    if ignored_only:
        args += ["--ignored", "--exclude-standard"]
    others = run_git(clock, cwd, *args, *limit)
    tree_args = ["ls-tree", "-r", "-z", "--name-only", "--full-name"] + ([] if limit else ["--full-tree"])
    tree = run_git(clock, cwd, *tree_args, target, *limit)
    if others is None or tree is None:
        raise CannotTell("git couldn't list the files involved")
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
    inside = git_result(clock, cwd, "rev-parse", "--is-inside-work-tree")
    if inside.returncode != 0:
        if "safe.directory" in inside.stderr:
            # Not "not a repository": git won't read a repository another user owns, and the command may set
            # safe.directory for itself. The guard doesn't use the command's settings, so it can't look.
            return Unknown("git won't let craft read that repository, which another user owns")
        return Safe()  # Not a repository: git itself refuses.

    if "stash" in risk.checks:
        stashes = run_git(clock, cwd, "stash", "list")
        if stashes is None:
            raise CannotTell("git stash list failed")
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
    if risk.dry_run:
        listing = run_git(clock, cwd, *risk.dry_run)
        if listing is None:
            raise CannotTell("git couldn't list what it would delete")
        removed = [line for line in listing.splitlines() if line.startswith("Would remove ")]
        folders = sum(1 for line in removed if line.endswith("/"))
        kind = risk.dry_run_noun.removesuffix(" file")
        if len(removed) - folders:
            phrases.append(plural(len(removed) - folders, risk.dry_run_noun))
        if folders:
            phrases.append(plural(folders, f"{kind} folder"))
    kinds = [kind for kind in checks if kind in ("tracked", "untracked", "ignored")]
    if kinds:
        described = describe(status_counts(clock, cwd, kinds, risk.paths), kinds)
        if described:
            phrases.append(described)
    for kind in ("overlap-all", "overlap-ignored"):
        if kind in checks and risk.target:
            count = overwritten(clock, cwd, risk.target, kind == "overlap-ignored", risk.paths)
            if count:
                noun = "ignored file" if kind == "overlap-ignored" else "untracked or ignored file"
                phrases.append(f"{plural(count, noun)} that {risk.target} would overwrite")
    return Loses(", ".join(phrases)) if phrases else Safe()


def _worktree_at_stake(risk: Risk, cwd: str, clock: Clock) -> Outcome:
    listing = run_git(clock, cwd, "worktree", "list", "--porcelain")
    if listing is None or not risk.paths:
        raise CannotTell("git worktree list failed")
    worktrees = [line[len("worktree ") :] for line in listing.splitlines() if line.startswith("worktree ")]
    named = risk.paths[0].rstrip("/")
    given = os.path.realpath(os.path.join(cwd, os.path.expanduser(named)))
    found = [path for path in worktrees if os.path.realpath(path) == given]
    found = found or [path for path in worktrees if path.endswith("/" + named)]  # git also takes a unique suffix.
    if len(found) != 1:
        return Unknown("craft couldn't tell which worktree that is")
    target = found[0]
    counts = status_counts(clock, target, ["tracked", "untracked", "ignored"], [])
    if not risk.force and (counts["tracked"] or counts["untracked"]):
        return Safe()  # git refuses to remove a worktree with changes unless forced.
    phrases = [describe(counts, ["tracked", "untracked", "ignored"] if risk.force else ["ignored"])]
    head = run_git(clock, target, "rev-parse", "HEAD")
    if head and run_git(clock, target, "symbolic-ref", "-q", "HEAD") is None:
        holders = run_git(clock, cwd, "for-each-ref", "--contains", head.strip(), "--format=%(refname)",
                          "refs/heads", "refs/tags", "refs/remotes")  # fmt: skip
        if holders is not None and not holders.strip():
            phrases.append("commits that no branch or tag holds")
    described = ", ".join(phrase for phrase in phrases if phrase)
    return Loses(f"{described} in {target}") if described else Safe()


# ---------------------------------------------------------------------------------------------------------------------
# Deciding


def decide(command: str, cwd: str | None) -> str | None:
    """The reason to block, or None to let the command through."""
    if "git" not in re.sub(r"[\\'\"]", "", command).lower():
        return None  # Nothing here can run git. (Aliases, scripts and assembled names are out of scope.)
    clock = Clock(GIT_TOTAL_SECONDS)
    lookups.deadline = clock.deadline
    if len(command) > 4 * MAX_CHARS or len(prepare(command)) > MAX_CHARS:
        return blocked(["this command is too long for craft to check"])
    reasons: list[str] = []
    for risk in classify(command, cwd):
        try:
            outcome = at_stake(risk, clock)
        except CannotTell as error:
            outcome = Unknown(error.why)
        if isinstance(outcome, Unknown):
            reasons.append(f"{risk.summary}, and {outcome.why}")
        elif isinstance(outcome, Loses):
            where = "" if "worktree" in risk.checks else f" in {risk.cwd}"
            reasons.append(f"{risk.summary}: {outcome.what}{where} would be lost")
    return blocked(reasons) if reasons else None


def blocked(reasons: list[str]) -> str:
    return (
        "craft: "
        + "; ".join(reasons)
        + ". Blocked: tell the user what would be lost. To keep it, run `git stash push -u` on its own first, then"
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
    try:
        reason = decide(command, cwd if isinstance(cwd, str) and os.path.isabs(cwd) else None)
    except Exception as error:  # Any failure here must block, not let the command through.
        reason = blocked([f"craft's guard failed ({type(error).__name__}) and couldn't check this command"])
    if reason is not None:
        decision = {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}
        print(json.dumps({"hookSpecificOutput": decision}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
