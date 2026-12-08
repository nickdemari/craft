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
        self.assertIn(f"1 ignored file in {self.wt}", self.reason(f"git worktree remove {self.wt}", self.clean))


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
