"""Tests for hooks/guard.py, run against real throwaway git repositories.

Run: python3 -m unittest discover -s tests -v

Each test gets fresh copies of five fixture repositories, built once per class:
  clean      committed tracked.txt, other.txt, .gitignore (ignores .env)
  dirty      clean + tracked.txt edited
  untracked  clean + an untracked new.txt
  ignored    clean + an ignored .env
  stashed    clean + one stash entry
The hook runs as Claude Code runs it: a JSON payload on stdin, in a subprocess. Git's global and system config are
ignored throughout, so a developer's own settings (signing, hooks paths) can't change the results.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / "hooks" / "guard.py"
sys.path.insert(0, str(ROOT / "hooks"))

import guard

ISOLATED_GIT = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
_saved_env: dict[str, str | None] = {}


def setUpModule() -> None:
    for key, value in ISOLATED_GIT.items():
        _saved_env[key] = os.environ.get(key)
        os.environ[key] = value


def tearDownModule() -> None:
    for key, value in _saved_env.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.email=t@example.com", "-c", "user.name=t", "-c", "commit.gpgsign=false", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def make_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    (root / "tracked.txt").write_text("one\n")
    (root / "other.txt").write_text("one\n")
    (root / ".gitignore").write_text(".env\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "init")
    return root


def run_hook_payload(payload: Any, env: dict[str, str] | None = None) -> tuple[int, str | None, str]:
    """(exit code, the "deny" reason or None, stderr)."""
    result = subprocess.run(
        [sys.executable, str(GUARD)],
        input=payload if isinstance(payload, str) else json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    reason = None
    if result.stdout.strip():
        output = json.loads(result.stdout)["hookSpecificOutput"]
        if output["hookEventName"] != "PreToolUse" or output["permissionDecision"] != "deny":
            raise AssertionError(f"unexpected hook output: {output}")
        reason = output["permissionDecisionReason"]
    return result.returncode, reason, result.stderr


def run_hook(command: str, cwd: Path) -> tuple[int, str | None, str]:
    return run_hook_payload({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)})


class GuardCase(unittest.TestCase):
    fixtures: Path
    _fixture_dir: tempfile.TemporaryDirectory[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls._fixture_dir = tempfile.TemporaryDirectory()
        base = Path(cls._fixture_dir.name)
        for name in ("clean", "dirty", "untracked", "ignored", "stashed"):
            make_repo(base / name)
        (base / "dirty" / "tracked.txt").write_text("edited\n")
        (base / "untracked" / "new.txt").write_text("new\n")
        (base / "ignored" / ".env").write_text("SECRET=1\n")
        (base / "stashed" / "tracked.txt").write_text("stashed\n")
        git(base / "stashed", "stash", "push", "-q", "-m", "keep")
        cls.fixtures = base

    @classmethod
    def tearDownClass(cls) -> None:
        cls._fixture_dir.cleanup()

    def setUp(self) -> None:
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.tmp = Path(work.name)
        for name in ("clean", "dirty", "untracked", "ignored", "stashed"):
            shutil.copytree(self.fixtures / name, self.tmp / name, symlinks=True)
        self.clean = self.tmp / "clean"
        self.dirty = self.tmp / "dirty"
        self.untracked = self.tmp / "untracked"
        self.ignored = self.tmp / "ignored"
        self.stashed = self.tmp / "stashed"

    def blocks(self, command: str, cwd: Path) -> bool:
        code, reason, stderr = run_hook(command, cwd)
        self.assertEqual(code, 0, stderr)
        return reason is not None

    def reason(self, command: str, cwd: Path) -> str:
        _, reason, _ = run_hook(command, cwd)
        self.assertIsNotNone(reason, command)
        return reason or ""

    def assert_blocks(self, cwd: Path, *commands: str) -> None:
        for command in commands:
            with self.subTest(command=command, repo=cwd.name):
                self.assertTrue(self.blocks(command, cwd))

    def assert_passes(self, cwd: Path, *commands: str) -> None:
        for command in commands:
            with self.subTest(command=command, repo=cwd.name):
                self.assertFalse(self.blocks(command, cwd))


class DiscardingCommands(GuardCase):
    """Each command blocks exactly when the repo holds the kind of work it would destroy."""

    def test_tracked_changes(self) -> None:
        commands = [
            "git reset --hard", "git reset --hard HEAD", "git reset --merge",
            "git checkout -- .", "git checkout .", "git checkout HEAD -- .", "git checkout -- tracked.txt",
            "git checkout tracked.txt", "git checkout main -- tracked.txt", "git checkout -m .",
            "git checkout -f", "git checkout --force main", "git checkout -p",
            "git switch -f main", "git switch --discard-changes main",
            "git restore .", "git restore tracked.txt", "git restore --source=HEAD :/",
            "git restore --staged --worktree .", "git restore --pathspec-from-file=list.txt",
            "git rm -f tracked.txt", "git rm -f --pathspec-from-file=list.txt",
            "git merge --abort", "git rebase --abort", "git cherry-pick --abort", "git revert --abort",
            "git am --abort",
            "git read-tree -u --reset HEAD", "git checkout-index -f -a",
            "git checkout --pathspec-from-file=list.txt HEAD",
        ]  # fmt: skip
        self.assert_blocks(self.dirty, *commands)
        self.assert_passes(self.clean, *commands)

    def test_clean_blocks_only_for_the_files_it_would_delete(self) -> None:
        self.assert_blocks(self.untracked, "git clean -f", "git clean -fd", "git clean --force -d", "git clean -xdf")
        self.assert_passes(self.ignored, "git clean -f", "git clean -fd")
        self.assert_blocks(self.ignored, "git clean -xdf", "git clean -Xf")
        self.assert_passes(self.untracked, "git clean -Xf", "git clean -n", "git clean -nd", "git clean -f -i")

    def test_stash_deletion_blocks_only_when_there_are_entries(self) -> None:
        commands = [
            "git stash drop", "git stash clear", "git update-ref -d refs/stash",
            "git reflog expire --expire-unreachable=now refs/stash", "git reflog delete stash@{0}",
            "git reflog expire --expire=now --all",
        ]  # fmt: skip
        self.assert_blocks(self.stashed, *commands)
        self.assert_passes(self.clean, *commands)

    def test_mv_force_onto_a_changed_file(self) -> None:
        (self.dirty / "dest.txt").write_text("x\n")
        git(self.dirty, "add", "dest.txt")
        self.assert_blocks(self.dirty, "git mv -f dest.txt tracked.txt")
        self.assert_passes(self.clean, "git mv -f tracked.txt other.txt")

    def test_only_the_named_paths_count(self) -> None:
        self.assert_passes(self.dirty, "git checkout -- other.txt", "git restore other.txt")

    def test_a_rename_counts_once(self) -> None:
        git(self.clean, "mv", "tracked.txt", "renamed.txt")
        self.assertIn("1 changed tracked file in", self.reason("git reset --hard", self.clean))


class WhatTheTargetOverwrites(GuardCase):
    def setUp(self) -> None:
        super().setUp()
        repo = self.clean
        git(repo, "switch", "-q", "-c", "other")
        (repo / "u.txt").write_text("theirs\n")
        (repo / ".env").write_text("THEIRS=1\n")
        git(repo, "add", "-f", "u.txt", ".env")
        git(repo, "commit", "-qm", "other tracks u.txt and .env")
        git(repo, "switch", "-q", "main")
        self.repo = repo

    def test_untracked_files_the_target_tracks(self) -> None:
        (self.repo / "u.txt").write_text("mine\n")
        self.assert_blocks(
            self.repo, "git reset --hard other", "git checkout -f other", "git switch --discard-changes other"
        )
        reason = self.reason("git reset --hard other", self.repo)
        self.assertIn("1 untracked or ignored file that other would overwrite", reason)

    def test_ignored_files_even_a_plain_checkout_overwrites(self) -> None:
        (self.repo / ".env").write_text("SECRET=1\n")
        self.assert_blocks(
            self.repo, "git checkout other", "git switch other", "git checkout -b new other", "git switch -c new other"
        )

    def test_nothing_in_the_way(self) -> None:
        self.assert_passes(self.repo, "git checkout other", "git reset --hard other", "git checkout -b new")


class ParsingTheShell(GuardCase):
    def test_compound_commands_wrappers_and_shell_syntax(self) -> None:
        self.assert_blocks(
            self.dirty,
            "git status && git reset --hard", "git restore --staged . && git checkout -- .", "true\ngit reset --hard",
            "git reset \\\n  --hard", "(git reset --hard)", "! git reset --hard", "if true; then git reset --hard; fi",
            "echo `git reset --hard`", "echo $(git reset --hard)", 'echo "$(git reset --hard)"',
            "git reset --hard>/dev/null", "git reset --hard 2>&1", "2>/dev/null git reset --hard",
            "git -c core.pager=cat reset --hard", "git --no-pager reset --hard", "git -P checkout -- .",
            "GIT_TRACE=0 git reset --hard", "command git reset --hard", "exec -a x git reset --hard",
            "env FOO=1 git reset --hard", "env -u FOO git reset --hard", "/usr/bin/git reset --hard",
            "sudo -u nobody git reset --hard", "sudo --user=nobody git reset --hard", "nice -n 10 git reset --hard",
            "timeout 5 git reset --hard", "timeout -s KILL 5 git reset --hard", "stdbuf -o L git reset --hard",
            "xargs -n 1 git reset --hard",
            "sh -c 'git reset --hard'", 'bash -c "git checkout -- ."', "bash -lc 'git reset --hard'",
            "sh -ec 'git reset --hard'", "bash -c -- 'git reset --hard'", "bash -o pipefail -c 'git reset --hard'",
            "eval git reset --hard", "bash <<< 'git reset --hard'", "echo 'git reset --hard' | sh",
            "bash <<'EOF'\ngit reset --hard\nEOF",
            "echo a#b; git reset --hard", "git log --format=%h#x; git reset --hard",
            "curl https://example.com/#frag && git reset --hard",
            "git reset --har", "git reset --ha", "git checkout --forc", "git rm --forc tracked.txt",
            "git checkout '*.txt'",
        )  # fmt: skip
        self.assert_blocks(self.stashed, "git -c x=y stash drop")
        self.assert_blocks(self.untracked, "git clean --forc -d", "git clean -d --f")

    def test_abbreviated_discard_changes(self) -> None:
        git(self.dirty, "branch", "other")
        self.assert_blocks(self.dirty, "git switch --discard other")

    def test_words_inside_arguments_and_heredocs_are_data(self) -> None:
        data = [
            'git commit -m "docs: never run git reset --hard"', "echo 'git stash drop'",
            'gh pr create --body "use git checkout -- . with care"', "grep -r 'git clean -fd' .",
            "# git reset --hard", "git commit -F - <<EOF\nNever run git checkout -- . here\nEOF",
            "cat > NOTES.md <<'EOF'\ngit clean -fdx\ngit reset --hard\nEOF",
            "git commit -m \"$(cat <<'EOF'\nfix: stop git reset --hard\nEOF\n)\"",
            "cat <<-EOF\n\tgit stash drop\n\tEOF",
        ]  # fmt: skip
        self.assert_passes(self.dirty, *data)
        self.assert_passes(self.stashed, *data)

    def test_braces_group_only_as_standalone_words(self) -> None:
        self.assertIn("stash@{0}", guard.tokenize("git stash drop stash@{0}"))
        self.assertIn("HEAD@{1}", guard.tokenize("git reset --hard HEAD@{1}"))
        self.assert_blocks(self.dirty, "{ git reset --hard; }", "git reset --hard HEAD@{0}")

    def test_unbalanced_quotes_still_parse(self) -> None:
        self.assert_blocks(self.dirty, "git reset --hard; echo 'oops", "git reset --hard;;echo 'x")
        self.assertNotIn("", guard.tokenize("git reset --hard;;echo 'x"))

    def test_nesting_deeper_than_followed_blocks(self) -> None:
        def nest(levels: int) -> str:
            command = "git status"
            for _ in range(levels):
                command = "bash -c " + json.dumps(command)
            return command

        self.assert_passes(self.clean, nest(guard.MAX_DEPTH))
        self.assert_blocks(self.clean, nest(guard.MAX_DEPTH + 1))

    def test_several_risks_are_all_named(self) -> None:
        (self.dirty / "new.txt").write_text("new\n")
        reason = self.reason("git clean -f; git checkout -- tracked.txt", self.dirty)
        self.assertIn("git clean deletes files git doesn't track: 1 untracked file", reason)
        self.assertIn("; git checkout <paths> overwrites", reason)


class ArgumentsFromElsewhere(GuardCase):
    def test_xargs_and_find_exec_ask(self) -> None:
        self.assert_blocks(
            self.dirty,
            "git diff --name-only | xargs git checkout --",
            "git ls-files -m | xargs git checkout --",
            "git ls-files -m | xargs git restore",
            "git ls-files -m | xargs -n 1 git rm -f",
            "find . -name tracked.txt -exec git checkout {} \\;",
            "find . -name '*.txt' -exec git restore {} +",
            "ls | parallel git checkout --",
            "flock /tmp/craft.lock git reset --hard",
        )

    def test_read_only_git_under_xargs_passes(self) -> None:
        self.assert_passes(self.dirty, "git ls-files | xargs git log -1 --", "find . -name '*.txt' -exec git diff {} +")


class IncomingCommits(GuardCase):
    def setUp(self) -> None:
        super().setUp()
        repo = self.clean
        git(repo, "switch", "-q", "-c", "other")
        (repo / ".env").write_text("FROM_OTHER=1\n")
        git(repo, "add", "-f", ".env")
        git(repo, "commit", "-qm", "other tracks .env")
        git(repo, "switch", "-q", "main")
        self.repo = repo

    def test_merge_rebase_pull_and_cherry_pick_check_ignored_files(self) -> None:
        commands = [
            "git merge other", "git merge --no-edit -m msg other", "git rebase other", "git cherry-pick other",
            "git pull . other", "git reset --keep other",
        ]  # fmt: skip
        self.assert_passes(self.repo, *commands)
        (self.repo / ".env").write_text("PRECIOUS=1\n")
        self.assert_blocks(self.repo, *commands)
        self.assert_passes(self.repo, "git rebase --continue", "git merge --quit")

    def test_everyday_sequences_still_check_ignored_files_exactly(self) -> None:
        git(self.repo, "branch", "-q", "--set-upstream-to=other", "main")
        sequences = [
            "git checkout main && git pull",
            "git stash && git pull && git stash pop",
            "git add -A && git commit -m x && git switch other",
            "git commit -am x && git rebase other",
            "git fetch && git merge other",
        ]
        self.assert_passes(self.repo, *sequences)
        (self.repo / ".env").write_text("PRECIOUS=1\n")
        self.assert_blocks(self.repo, *sequences[:4])

    def test_a_switch_that_changes_gitignore_is_accounted_for(self) -> None:
        # On `ignores`, u.txt becomes ignored, so the merge that follows would overwrite it without refusing.
        git(self.repo, "switch", "-q", "-c", "ignores")
        (self.repo / ".gitignore").write_text(".env\nu.txt\n")
        git(self.repo, "commit", "-qam", "ignore u.txt")
        git(self.repo, "switch", "-q", "other")
        (self.repo / "u.txt").write_text("theirs\n")
        git(self.repo, "add", "u.txt")
        git(self.repo, "commit", "-qm", "other tracks u.txt")
        git(self.repo, "switch", "-q", "main")
        (self.repo / "u.txt").write_text("mine, untracked and not ignored on main\n")
        self.assert_blocks(self.repo, "git switch ignores && git merge other")

    def test_after_anything_else_it_blocks(self) -> None:
        self.assert_blocks(self.repo, "make && git merge other", "git stash pop && git merge other")

    def test_sparse_checkout_with_ignored_files(self) -> None:
        self.assert_passes(self.clean, "git sparse-checkout set sub")
        (self.clean / ".env").write_text("SECRET=1\n")
        self.assert_blocks(self.clean, "git sparse-checkout set sub", "git sparse-checkout reapply")
        self.assert_passes(self.clean, "git sparse-checkout list")


class EarlierCommands(GuardCase):
    def test_anything_that_may_change_the_repo_first_makes_it_ask(self) -> None:
        self.assert_blocks(self.untracked, "git add -A && git reset --hard", "git stash -u && git stash clear")
        self.assert_blocks(self.dirty, "git stash && git stash drop")
        self.assert_blocks(
            self.clean, "echo x > tracked.txt && git checkout -- tracked.txt", "make build; git reset --hard"
        )

    def test_read_only_commands_first_do_not(self) -> None:
        self.assert_passes(
            self.clean,
            "git fetch && git status && git reset --hard origin/main",
            "ls && git diff && git reset --hard",
            "git branch && git stash list && git reset --hard",
        )


class Directories(GuardCase):
    def test_follows_cd_and_git_c(self) -> None:
        self.assert_blocks(
            self.clean,
            f"cd {self.dirty} && git reset --hard", "cd ../dirty && git reset --hard",
            f"git -C {self.dirty} reset --hard", f"env -C {self.dirty} git reset --hard",
            f"env --chdir={self.dirty} git reset --hard", f"pushd {self.dirty} && git reset --hard",
        )  # fmt: skip
        self.assert_passes(self.dirty, f"git -C {self.clean} reset --hard", f"pushd {self.clean} && git reset --hard")
        spaced = make_repo(self.tmp / "my repo")
        (spaced / "tracked.txt").write_text("edited\n")
        self.assert_blocks(self.clean, f'git -C "{spaced}" reset --hard')

    def test_cd_with_no_argument_goes_home(self) -> None:
        env = {**os.environ, "HOME": str(self.dirty)}
        payload = {"tool_input": {"command": "cd && git reset --hard"}, "cwd": str(self.clean)}
        self.assertIsNotNone(run_hook_payload(payload, env)[1])
        env = {**os.environ, "HOME": str(self.clean)}
        payload = {"tool_input": {"command": "cd && git reset --hard"}, "cwd": str(self.dirty)}
        self.assertIsNone(run_hook_payload(payload, env)[1])

    def test_show_toplevel_resolves(self) -> None:
        sub = self.dirty / "sub"
        sub.mkdir()
        self.assert_blocks(sub, 'cd "$(git rev-parse --show-toplevel)" && git checkout tracked.txt')
        self.assert_passes(self.clean, 'cd "$(git rev-parse --show-toplevel)" && git reset --hard')

    def test_a_subshell_cd_does_not_leak(self) -> None:
        self.assert_passes(self.clean, f"(cd {self.dirty} && git status); git reset --hard")
        self.assert_blocks(self.dirty, f"(cd {self.clean} && git status); git reset --hard")

    def test_what_it_cannot_resolve_blocks(self) -> None:
        self.assert_blocks(
            self.clean,
            "cd - && git reset --hard", 'cd "$PWD" && git reset --hard', 'git -C "$PWD" reset --hard',
            'cd "$HOME/x" && git reset --hard', "cd /does/not/exist; git reset --hard", "popd; git reset --hard",
            'cd "$SOMEWHERE" && git checkout tracked.txt', "git --git-dir=/elsewhere/.git reset --hard",
            "git --git-dir /elsewhere/.git reset --hard", "GIT_DIR=/elsewhere/.git git reset --hard",
            "git submodule foreach 'git reset --hard'", "git submodule update --force",
        )  # fmt: skip

    def test_a_relative_or_missing_cwd_counts_as_unresolved(self) -> None:
        for cwd in ["relative/path", 5, None]:
            with self.subTest(cwd=cwd):
                code, reason, _ = run_hook_payload({"tool_input": {"command": "git reset --hard"}, "cwd": cwd})
                self.assertEqual(code, 0)
                self.assertIsNotNone(reason)

    def test_outside_a_repository_nothing_is_at_stake(self) -> None:
        plain = self.tmp / "plain"
        plain.mkdir()
        self.assert_passes(plain, "git reset --hard")


class Worktrees(GuardCase):
    def setUp(self) -> None:
        super().setUp()
        self.wt = self.tmp / "wt"
        git(self.clean, "worktree", "add", "-q", str(self.wt), "-b", "wt")

    def test_force_blocks_when_the_worktree_has_changes(self) -> None:
        self.assert_passes(self.clean, f"git worktree remove --force {self.wt}")
        (self.wt / "scratch.txt").write_text("unsaved\n")
        self.assert_blocks(self.clean, f"git worktree remove --force {self.wt}")
        self.assert_passes(self.clean, f"git worktree remove {self.wt}")  # git refuses without --force.

    def test_without_force_git_refuses_when_there_are_changes(self) -> None:
        (self.wt / "scratch.txt").write_text("unsaved\n")
        (self.wt / ".env").write_text("SECRET=1\n")
        self.assert_passes(self.clean, f"git worktree remove {self.wt}")

    def test_without_force_ignored_files_are_still_deleted(self) -> None:
        (self.wt / ".env").write_text("SECRET=1\n")
        reason = self.reason(f"git worktree remove {self.wt}", self.clean)
        self.assertIn(f"1 ignored file in {os.path.realpath(self.wt)}", reason)


class CleanRequireForce(GuardCase):
    def test_clean_without_force(self) -> None:
        self.assert_passes(self.untracked, "git clean")  # git refuses without -f.
        self.assert_blocks(self.untracked, "git -c clean.requireForce=false clean")
        git(self.untracked, "config", "clean.requireForce", "false")
        self.assert_blocks(self.untracked, "git clean -d")


class Submodules(GuardCase):
    def test_a_dirty_submodule_counts_as_a_change(self) -> None:
        git(self.dirty, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(self.clean), "sub")
        git(self.dirty, "commit", "-qam", "add sub")
        (self.dirty / "sub" / "tracked.txt").write_text("edited in submodule\n")
        git(self.dirty, "checkout", "--", "tracked.txt")
        self.assert_blocks(self.dirty, "git reset --hard --recurse-submodules")


class SafeCommands(GuardCase):
    def test_everyday_commands_pass_on_a_dirty_tree(self) -> None:
        commands = [
            "git status", "git diff", "git checkout main", "git checkout -b feature", "git switch main",
            "git switch -c feature", "git reset --soft HEAD~1", "git reset", "git reset --keep HEAD",
            "git restore --staged .", "git restore -S tracked.txt", "git restore -s HEAD --staged tracked.txt",
            "git restore", "git stash push -u -m wip", "git stash pop", "git rm --cached -f tracked.txt",
            "git checkout -b HEAD", "ls -la",
        ]  # fmt: skip
        self.assert_passes(self.dirty, *commands)
        self.assert_passes(self.stashed, *commands)


class Output(GuardCase):
    def test_the_reason_says_what_and_where(self) -> None:
        reason = self.reason("git reset --hard", self.dirty)
        self.assertIn(f"1 changed tracked file in {self.dirty} would be lost", reason)
        self.assertTrue(reason.startswith("craft: "))
        self.assertIn("1 ignored file", self.reason("git clean -Xf", self.ignored))
        (self.untracked / "second.txt").write_text("x\n")
        self.assertIn("2 untracked files", self.reason("git clean -f", self.untracked))
        self.assertIn("1 stash entry", self.reason("git stash drop", self.stashed))

    def test_a_bad_payload_warns_and_does_not_decide(self) -> None:
        for payload in ["not json", "[]", json.dumps({"tool_input": None})]:
            with self.subTest(payload=payload):
                code, reason, stderr = run_hook_payload(payload)
                self.assertEqual(code, 1)
                self.assertIsNone(reason)
                self.assertIn("not checked", stderr)

    def test_an_empty_command_passes(self) -> None:
        self.assertEqual(run_hook_payload({"tool_input": {"command": "  "}, "cwd": str(self.dirty)})[:2], (0, None))


class FailingSafe(GuardCase):
    def _decide_with(self, **settings: float) -> str | None:
        saved = {name: getattr(guard, name) for name in settings}
        try:
            for name, value in settings.items():
                setattr(guard, name, value)
            return guard.decide("git reset --hard", str(self.clean))
        finally:
            for name, value in saved.items():
                setattr(guard, name, value)

    def test_an_exhausted_budget_blocks(self) -> None:
        self.assertIn("didn't finish in time", self._decide_with(GIT_TOTAL_SECONDS=0.0) or "")

    def test_a_single_slow_call_blocks(self) -> None:
        self.assertIn("didn't finish in time", self._decide_with(GIT_CALL_SECONDS=0.000001) or "")

    def test_a_missing_git_blocks(self) -> None:
        env = {**os.environ, "PATH": str(self.tmp / "no-bin")}
        payload = {"tool_input": {"command": "git reset --hard"}, "cwd": str(self.clean)}
        code, reason, _ = run_hook_payload(payload, env)
        self.assertEqual(code, 0)
        self.assertIsNotNone(reason)

    def test_a_nul_in_a_path_blocks_instead_of_crashing(self) -> None:
        self.assert_blocks(self.dirty, "git checkout -- a\x00b")


class ReviewFindings(GuardCase):
    """Each case was found losing work, or blocking for nothing, in an adversarial review of 1.2."""

    def test_paths_made_at_run_time_count_as_any_path(self) -> None:
        commands = [
            "git checkout -- $(git diff --name-only)", 'git checkout -- "$(git diff --name-only)"',
            "git checkout $(git diff --name-only)", "git checkout HEAD -- $(git diff --name-only HEAD)",
            "git restore $(git ls-files -m)", "git rm -f $(git ls-files -m)", 'f=tracked.txt; git checkout -- "$f"',
            'git checkout -- "$(git rev-parse --show-toplevel)/tracked.txt"', 'git restore -- "$PWD/tracked.txt"',
            "git checkout -- {tracked,other}.txt", "git checkout -- `git diff --name-only`",
        ]  # fmt: skip
        self.assert_blocks(self.dirty, *commands)
        self.assert_passes(self.clean, *commands)
        self.assert_blocks(self.untracked, "git clean -f -- $(git ls-files --others --exclude-standard)")
        self.assert_passes(self.dirty, "git stash drop stash@{0}", "git reset --hard HEAD@{0} -- other.txt")

    def test_a_comment_with_an_apostrophe_hides_nothing(self) -> None:
        self.assert_blocks(
            self.dirty,
            '# it\'s the wrong edit\ngit checkout -- "tracked.txt"',
            "# don't keep this\ngit restore 'tracked.txt'",
            "# don't keep this\nbash -c 'git reset --hard'",
        )

    def test_a_comment_runs_to_the_end_of_the_line(self) -> None:
        self.assert_passes(self.dirty, "git status # && git reset --hard", "echo hi # it's fine; git reset --hard")
        self.assert_blocks(self.dirty, "git status # note\ngit reset --hard")

    def test_a_hash_that_is_not_a_comment_hides_nothing(self) -> None:
        not_comments = [
            "echo $#", "echo ${#x}", "echo ${x#pre}", "echo a#b", 'echo "#"', "echo '#'", "echo $'#'", "echo \\#",
            "echo x#", "cd .#; true",
        ]  # fmt: skip
        self.assert_blocks(self.dirty, *[f"{command}; git reset --hard" for command in not_comments])
        self.assert_blocks(self.dirty, "cat <<'A#B'\ntext\nA#B\ngit reset --hard")

    def test_skip_discards_the_current_commit_like_abort(self) -> None:
        commands = ["git rebase --skip", "git cherry-pick --skip", "git am --skip", "git revert --skip"]
        self.assert_blocks(self.dirty, *commands)
        self.assert_passes(self.clean, *commands)

    def test_substitutions_in_assignments_are_commands(self) -> None:
        self.assert_blocks(self.dirty, 'x="$(git reset --hard)"', "x=`git reset --hard`", "x=$(git reset --hard)")

    def test_single_quotes_make_substitutions_text(self) -> None:
        self.assert_passes(
            self.dirty,
            "git commit -am 'docs: explain why `git reset --hard` is blocked'",
            "echo '$(git reset --hard)'",
            "grep -rn '`git reset --hard`' .",
            "echo $'git reset --hard'",
        )
        self.assert_passes(self.stashed, "echo 'Never run `git stash drop` here'")
        self.assert_blocks(self.dirty, 'echo "$(git reset --hard)"', 'echo "`git reset --hard`"')

    def test_more_ways_to_reach_a_shell(self) -> None:
        self.assert_blocks(
            self.dirty,
            "cat <<'EOF' | bash\ngit reset --hard\nEOF", "env bash <<'EOF'\ngit reset --hard\nEOF",
            "X=1 bash <<'EOF'\ngit reset --hard\nEOF", "command bash <<'EOF'\ngit reset --hard\nEOF",
            "printf 'git reset --hard\\n' | sh", "echo -e 'git reset --hard\\n' | sh",
            "find . -name tracked.txt -exec sh -c 'git checkout -- \"$1\"' _ {} \\;",
            "git ls-files -m | xargs sh -c 'git checkout -- \"$@\"' _", "env -S 'git reset --hard'",
            "bash -c $'git reset --hard'", "cat <(git reset --hard)", "tee >(git reset --hard) </dev/null",
            "yes | git restore -p", "git diff | git apply -R", "git apply --reverse x.patch",
        )  # fmt: skip

    def test_another_commits_paths_check_what_they_overwrite(self) -> None:
        repo = self.clean
        git(repo, "switch", "-q", "-c", "other")
        (repo / "u.txt").write_text("theirs\n")
        (repo / ".env").write_text("THEIRS=1\n")
        git(repo, "add", "-f", "u.txt", ".env")
        git(repo, "commit", "-qm", "other tracks u.txt and .env")
        git(repo, "switch", "-q", "main")
        commands = [
            "git checkout other -- .env", "git checkout other -- .", "git restore --source=other -- .",
            "git restore -s other .env", "git checkout other u.txt",
        ]  # fmt: skip
        self.assert_passes(repo, *commands)
        (repo / ".env").write_text("SECRET=1\n")
        (repo / "u.txt").write_text("mine\n")
        self.assert_blocks(repo, *commands)

    def test_the_previous_branch_is_checked_too(self) -> None:
        repo = self.clean
        git(repo, "switch", "-q", "-c", "other")
        (repo / ".env").write_text("THEIRS=1\n")
        git(repo, "add", "-f", ".env")
        git(repo, "commit", "-qm", "other tracks .env")
        git(repo, "switch", "-q", "main")
        (repo / ".env").write_text("SECRET=1\n")
        self.assert_blocks(repo, "git checkout -", "git switch -", "git checkout @{-1}")

    def test_where_a_cd_leaves_the_shell(self) -> None:
        self.assert_blocks(self.clean, f"{{ cd {self.dirty}; }}; git reset --hard")
        self.assert_blocks(self.dirty, f"cd {self.clean} | cat; git reset --hard")
        self.assert_blocks(self.dirty, f"test -d /does/not/exist && cd {self.clean}; git reset --hard")
        self.assert_passes(self.dirty, f"cd {self.clean} && git reset --hard", f"cd {self.clean}; git reset --hard")
        self.assert_passes(self.clean, f"test -d {self.clean} || cd {self.dirty} && git status")

    def test_an_internal_error_blocks(self) -> None:
        nested = "find . " + "-exec find . " * 1000 + "-print \\; ; git reset --hard"
        self.assert_blocks(self.dirty, nested)

    def test_a_huge_command_is_quick(self) -> None:
        started = time.monotonic()
        self.assert_blocks(self.dirty, "echo '" + "a" * 300_000 + "'; git reset --hard")
        big_heredoc = "cat > big.txt <<'EOF'\n" + "github\n" * 60_000 + "EOF"
        self.assert_passes(self.dirty, "echo '" + "a" * 300_000 + "'", big_heredoc)
        self.assertLess(time.monotonic() - started, 10)

    def test_clean_counts_only_what_it_would_delete(self) -> None:
        repo = self.clean
        (repo / "loose").mkdir()
        (repo / "loose" / "x.txt").write_text("x\n")
        self.assert_passes(repo, "git clean -f")
        self.assert_blocks(repo, "git clean -fd")
        (repo / "docs").mkdir()
        (repo / "docs" / "a.txt").write_text("a\n")
        git(repo, "add", "docs/a.txt")
        git(repo, "commit", "-qm", "docs")
        self.assert_passes(repo / "docs", "git clean -fd")
        self.assert_passes(repo, "git clean -fd docs/", "git clean -fd -- docs")
        self.assert_blocks(repo, "git clean -fd loose", "git clean -fd .")

    def test_without_a_cwd_an_absolute_git_c_still_resolves(self) -> None:
        payload = {"tool_input": {"command": f"git -C {self.clean} reset --hard"}}
        self.assertEqual(run_hook_payload(payload)[:2], (0, None))
        payload = {"tool_input": {"command": f"git -C {self.dirty} reset --hard"}}
        self.assertIsNotNone(run_hook_payload(payload)[1])

    def test_everyday_rails_commands_pass_on_a_dirty_tree(self) -> None:
        self.assert_passes(
            self.dirty,
            "bin/rails db:migrate", "bin/rails db:migrate RAILS_ENV=test", "bin/rails generate model Comment body:text",
            "bundle install", "bin/rails test", "bin/dev", "git stash && git pull && git stash pop",
            "git add -A && git commit -m 'add post'", "git checkout -b feature/comments", "git pull --rebase",
            "rm -rf tmp/cache && bin/rails test", "bin/rails db:migrate && git status",
        )  # fmt: skip


class SecondReview(GuardCase):
    """Found losing work, or blocking for nothing, in a second adversarial review."""

    def setUp(self) -> None:
        super().setUp()
        git(self.clean, "switch", "-q", "-c", "other")
        (self.clean / ".env").write_text("THEIRS=1\n")
        git(self.clean, "add", "-f", ".env")
        git(self.clean, "commit", "-qm", "other tracks .env")
        git(self.clean, "switch", "-q", "main")

    def test_redirects_into_a_file_descriptor_are_not_arguments(self) -> None:
        self.assert_blocks(
            self.untracked, "git clean -fd 2>&1", "git clean -fdx >/dev/null 2>&1", "git clean -fd 2>&1 | tail -5",
            "git clean -fd 1>&2",
        )  # fmt: skip
        (self.clean / ".env").write_text("SECRET=1\n")
        self.assert_blocks(self.clean, "git checkout - 2>&1", "git switch - 2>&1")

    def test_substitutions_in_unquoted_heredocs_run(self) -> None:
        self.assert_blocks(
            self.dirty, "cat > NOTES.md <<EOF\nRun `git reset --hard` to start over.\nEOF",
            "git commit --allow-empty -F - <<EOF\ndocs: explain `git reset --hard`\nEOF",
            'echo "$(cat <<EOF\n- blocks $(git checkout -- .)\nEOF\n)"',
        )  # fmt: skip
        self.assert_passes(self.dirty, "cat > NOTES.md <<'EOF'\nRun `git reset --hard` to start over.\nEOF")

    def test_quotes_nest_inside_substitutions(self) -> None:
        self.assert_blocks(
            self.dirty, 'echo "$(echo "issue #12")"; git reset --hard',
            'git log -1 --format="$(echo "%h # %s")"; git checkout -- .',
        )  # fmt: skip

    def test_a_cd_that_may_not_run(self) -> None:
        clean = self.untracked  # Nothing a reset would lose there.
        self.assert_blocks(
            self.dirty, f"[ -d /nope ] && {{ cd {clean}; }}; git reset --hard",
            f"[ -d /nope ] && cd {clean};(git reset --hard)", f"test -d /nope && cd {clean} || git checkout -- .",
            f"true || cd {clean} && git reset --hard", f"echo | cd {clean}; git reset --hard",
        )  # fmt: skip
        self.assert_passes(self.dirty, f"test -d {clean} && cd {clean} && git reset --hard")
        self.assert_passes(self.untracked, f"cd {self.dirty} & git reset --hard")

    def test_heredoc_markers_in_quotes_or_comments(self) -> None:
        self.assert_blocks(
            self.dirty, 'echo "use cat <<EOF here"\ngit reset --hard', "# heredoc: cat <<EOF\ngit checkout -- .",
            "# clean up \\\ngit reset --hard",
        )  # fmt: skip

    def test_odd_spellings(self) -> None:
        self.assert_blocks(
            self.dirty, 'bash -euo pipefail -c "git reset --hard"', "echo $(pwd)#; git reset --hard",
            "echo `echo a #b`; git reset --hard", "env -S'git reset --hard'",
            'echo "git reset --hard" | tee /dev/null | sh', "g\\it reset --hard", "gi''t reset --hard",
            "git -c core.worktree=/elsewhere reset --hard",
        )  # fmt: skip
        self.assert_blocks(self.untracked, "git clean -fd -enode_modules")

    def test_double_force_cleans_nested_repositories(self) -> None:
        nested = self.clean / "vendor"
        nested.mkdir()
        git(nested, "init", "-q")
        (nested / "a.txt").write_text("a\n")
        self.assert_passes(self.clean, "git clean -fd")
        self.assert_blocks(self.clean, "git clean -ffd", "git clean -f -f -d")

    def test_many_heredoc_markers_are_quick(self) -> None:
        started = time.monotonic()
        self.assert_blocks(self.dirty, 'git reset --hard; echo "' + "<<A " * 30_000 + '"')
        self.assertLess(time.monotonic() - started, 5)

    def test_worktrees(self) -> None:
        held = self.tmp / "held"
        git(self.clean, "worktree", "add", "-q", "--detach", str(held))
        (held / "work.txt").write_text("w\n")
        git(held, "add", "work.txt")
        git(held, "commit", "-qm", "only here")
        self.assert_blocks(self.clean, f"git worktree remove {held}")
        (self.clean / "app").mkdir()
        (self.clean / "app" / "x.txt").write_text("x\n")
        app = self.tmp / "wts" / "app"
        git(self.clean, "worktree", "add", "-q", "-b", "app-work", str(app))
        (app / "wip.txt").write_text("wip\n")
        self.assert_blocks(self.clean, "git worktree remove --force app")
        named = self.tmp / "agent-a1"
        git(self.clean, "worktree", "add", "-q", "-b", "agent", str(named))
        self.assert_passes(self.clean, "git worktree remove agent-a1")

    def test_setup_commands_first_do_not_count(self) -> None:
        self.assert_passes(
            self.clean, "set -euo pipefail; git pull", "export FOO=1 && git pull",
            "mkdir -p docs && git checkout other",
            "set -e\ngit checkout other\ngit pull",
        )  # fmt: skip

    def test_paths_from_a_commit_check_only_those_paths(self) -> None:
        (self.clean / ".env").write_text("SECRET=1\n")
        self.assert_passes(self.clean, "git checkout other -- other.txt", "git restore --source=other other.txt")
        self.assert_blocks(self.clean, "git checkout other -- .env", "git restore --source=other .env")


class ThirdLook(GuardCase):
    def test_git_variables_set_earlier_count(self) -> None:
        other = self.dirty / ".git"
        self.assert_blocks(
            self.clean, f"export GIT_DIR={other}; git reset --hard", f"declare -x GIT_DIR={other}; git reset --hard",
            f"GIT_DIR={other}; git reset --hard",
        )  # fmt: skip
        self.assert_passes(self.clean, "export FOO=1; git reset --hard")

    def test_a_long_pipeline_after_a_heredoc_is_quick(self) -> None:
        started = time.monotonic()
        self.assert_blocks(self.dirty, "cat <<A " + "| x " * 20_000 + "\nbody\nA\ngit reset --hard")
        self.assertLess(time.monotonic() - started, 5)

    def test_wildcard_paths_from_a_commit(self) -> None:
        repo = self.clean
        git(repo, "switch", "-q", "-c", "other")
        (repo / "app.env").write_text("THEIRS=1\n")
        git(repo, "add", "-f", "app.env")
        git(repo, "commit", "-qm", "other tracks app.env")
        git(repo, "switch", "-q", "main")
        (repo / ".gitignore").write_text(".env\n*.env\n")
        (repo / "app.env").write_text("SECRET=1\n")
        self.assert_blocks(repo, "git checkout other -- '*.env'", "git restore --source=other -- '*.env'")

    def test_a_group_in_a_pipeline_keeps_its_cd(self) -> None:
        clean = self.untracked
        self.assert_blocks(
            self.dirty, f"{{ cd {clean} && git status --short; }} 2>&1 | tail -5; git reset --hard",
            f"{{ cd {clean}; }} | cat\ngit checkout -- .", f"{{ cd {clean}; }} & git reset --hard",
            f"true | {{ cd {clean}; }}; git reset --hard",
        )  # fmt: skip

    def test_more_odd_spellings(self) -> None:
        self.assert_blocks(
            self.dirty, 'a="$(echo "Don\'t")"; git checkout -- .; b="$(echo "won\'t")"',
            "n=2; echo $((1<<n))\ngit reset --hard", "echo 'echo hi\\ngit checkout -- .' | sh",
            f"env GIT_DIR={self.dirty}/.git GIT_WORK_TREE={self.dirty} bash -c 'git reset --hard'",
            'cat <<< "$(git checkout -- .)"', 'echo x > "$(git checkout -- . ; echo out.txt)"',
            "git re\\\nset --hard", "cat<(git checkout -- .)", "<<'EOF' bash\ngit reset --hard\nEOF",
        )  # fmt: skip
        self.assert_blocks(self.untracked, "git clean -fdxe .cache")

    def test_cherry_pick_signoff_still_checks_the_commit(self) -> None:
        repo = self.clean
        git(repo, "switch", "-q", "-c", "other")
        (repo / "build.log").write_text("theirs\n")
        git(repo, "add", "-f", "build.log")
        git(repo, "commit", "-qm", "other tracks build.log")
        git(repo, "switch", "-q", "main")
        (repo / ".gitignore").write_text(".env\nbuild.log\n")
        (repo / "build.log").write_text("mine\n")
        self.assert_blocks(repo, "git cherry-pick -s other")

    def test_only_variables_that_move_the_repository_count(self) -> None:
        self.assert_passes(
            self.clean, "export GIT_PAGER=cat; git reset --hard", "export GIT_TERMINAL_PROMPT=0 && git pull"
        )

    def test_escaped_substitutions_are_text(self) -> None:
        self.assert_passes(
            self.dirty, 'echo "Run \\$(git checkout -- .) to discard"', "cat <<\\EOF\ngit reset --hard\nEOF"
        )

    def test_a_long_env_split_string_is_quick(self) -> None:
        started = time.monotonic()
        self.assert_blocks(self.dirty, "env " + "-S" * 30_000 + " git reset --hard")
        self.assertLess(time.monotonic() - started, 5)

    def test_a_path_with_an_f_is_not_a_second_force(self) -> None:
        nested = self.clean / "frontend"
        nested.mkdir()
        git(nested, "init", "-q")
        (nested / "a.txt").write_text("a\n")
        self.assert_passes(self.clean, "git clean -fd frontend/")


class ReasonsNameTheCause(GuardCase):
    def test_a_missing_git_says_so(self) -> None:
        env = {**os.environ, "PATH": str(self.tmp / "no-bin")}
        payload = {"tool_input": {"command": "git reset --hard"}, "cwd": str(self.clean)}
        reason = run_hook_payload(payload, env)[1] or ""
        self.assertIn("couldn't run git", reason)
        self.assertNotIn("in time", reason)

    def test_slow_lookups_share_the_budget(self) -> None:
        shim = self.tmp / "slow-bin"
        shim.mkdir()
        (shim / "git").write_text("#!/bin/sh\nsleep 20\n")
        (shim / "git").chmod(0o755)
        env = {**os.environ, "PATH": f"{shim}:{os.environ['PATH']}"}
        command = " ; ".join(['cd "$(git rev-parse --show-toplevel)" && git reset --hard'] * 6)
        started = time.monotonic()
        code, reason, _ = run_hook_payload({"tool_input": {"command": command}, "cwd": str(self.clean)}, env)
        self.assertLess(time.monotonic() - started, 12)
        self.assertEqual(code, 0)
        self.assertIsNotNone(reason)


class Matching(unittest.TestCase):
    def test_long_options_match_by_prefix_and_short_ones_in_bundles(self) -> None:
        self.assertTrue(guard.matches("--har", "--hard"))
        self.assertTrue(guard.matches("--pathspec-from-file=x", "--pathspec-from-file"))
        self.assertFalse(guard.matches("--", "--hard"))
        self.assertFalse(guard.matches("--hardx", "--hard"))
        self.assertTrue(guard.matches("-xdf", "-f"))
        self.assertFalse(guard.matches("--force", "-f"))

    def test_value_options_are_per_subcommand(self) -> None:
        self.assertEqual(guard.Invocation.build("checkout", ["-m", "."], "/", {}).operands, ["."])
        self.assertEqual(guard.Invocation.build("stash", ["push", "-m", "msg"], "/", {}).operands, ["push"])

    def test_wrapper_inline_values_do_not_consume_the_next_word(self) -> None:
        self.assertEqual(guard.strip_prefix(["sudo", "--user=x", "git", "status"], "/")[0], ["git", "status"])

    def test_read_tree_needs_both_flags(self) -> None:
        self.assertEqual(guard.classify("git read-tree --reset HEAD", "/"), [])
        self.assertEqual(guard.classify("git read-tree -u HEAD", "/"), [])

    def test_a_path_after_double_dash_is_not_an_operand(self) -> None:
        invocation = guard.Invocation.build("checkout", ["main", "--", "x"], "/", {})
        self.assertEqual((invocation.operands, invocation.after), (["main"], ["x"]))

    def test_read_only_commands_are_not_risks(self) -> None:
        self.assertEqual(guard.classify("git log --oneline", "/"), [])


if __name__ == "__main__":
    unittest.main()
