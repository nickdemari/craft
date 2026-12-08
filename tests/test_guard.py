"""Tests for hooks/guard.py, against real throwaway git repositories.

Run: python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / "hooks" / "guard.py"
sys.path.insert(0, str(ROOT / "hooks"))

import guard  # noqa: E402


def git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.email=t@example.com", "-c", "user.name=t", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


def make_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    (root / "tracked.txt").write_text("one\n")
    (root / "other.txt").write_text("one\n")
    (root / ".gitignore").write_text(".env\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "init")
    return root


def run_hook(command: str, cwd: Path) -> tuple[int, dict | None, str]:
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)})
    result = subprocess.run([sys.executable, str(GUARD)], input=payload, capture_output=True, text=True)
    out = json.loads(result.stdout) if result.stdout.strip() else None
    return result.returncode, out, result.stderr


def run_hook_raw(payload: dict) -> tuple[int, dict | None, str]:
    result = subprocess.run(
        [sys.executable, str(GUARD)], input=json.dumps(payload), capture_output=True, text=True
    )
    out = json.loads(result.stdout) if result.stdout.strip() else None
    return result.returncode, out, result.stderr


def asks(command: str, cwd: Path) -> bool:
    code, out, _ = run_hook(command, cwd)
    assert code == 0, f"hook exited {code}"
    return bool(out and out["hookSpecificOutput"]["permissionDecision"] == "ask")


class GuardTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.clean = make_repo(self.tmp / "clean")
        self.dirty = make_repo(self.tmp / "dirty")
        (self.dirty / "tracked.txt").write_text("edited\n")
        self.untracked = make_repo(self.tmp / "untracked")
        (self.untracked / "new.txt").write_text("new\n")
        self.ignored = make_repo(self.tmp / "ignored")
        (self.ignored / ".env").write_text("SECRET=1\n")
        self.stashed = make_repo(self.tmp / "stashed")
        (self.stashed / "tracked.txt").write_text("stashed\n")
        git(self.stashed, "stash", "push", "-q", "-m", "keep")

    # -- Asks when work would be lost ---------------------------------------------------------------------------------

    def test_discards_of_tracked_changes_ask_on_a_dirty_tree(self) -> None:
        for command in [
            "git reset --hard",
            "git reset --hard HEAD~0",
            "git reset --merge",
            "git checkout -- .",
            "git checkout .",
            "git checkout HEAD -- .",
            "git checkout -- tracked.txt",
            "git checkout tracked.txt",
            "git checkout main -- tracked.txt",
            "git checkout -f",
            "git checkout --force main",
            "git switch -f main",
            "git switch --discard-changes main",
            "git restore .",
            "git restore tracked.txt",
            "git restore --source=HEAD :/",
            "git restore --staged --worktree .",
            "git rm -f tracked.txt",
        ]:
            with self.subTest(command=command):
                self.assertTrue(asks(command, self.dirty))
                self.assertFalse(asks(command, self.clean))

    def test_clean_asks_only_for_the_kind_of_file_it_would_delete(self) -> None:
        for command in ["git clean -f", "git clean -fd", "git clean --force -d"]:
            with self.subTest(command=command):
                self.assertTrue(asks(command, self.untracked))
                self.assertFalse(asks(command, self.ignored), "plain clean leaves ignored files")
        self.assertTrue(asks("git clean -xdf", self.ignored))
        self.assertTrue(asks("git clean -Xf", self.ignored))
        self.assertFalse(asks("git clean -Xf", self.untracked), "-X leaves untracked files")
        self.assertFalse(asks("git clean -n", self.untracked))
        self.assertFalse(asks("git clean -nd", self.untracked))

    def test_stash_deletion_asks_only_when_there_are_stashes(self) -> None:
        for command in [
            "git stash drop",
            "git stash clear",
            "git update-ref -d refs/stash",
            "git reflog expire --expire-unreachable=now refs/stash",
        ]:
            with self.subTest(command=command):
                self.assertTrue(asks(command, self.stashed))
                self.assertFalse(asks(command, self.clean))

    # -- Bypasses the first version missed ---------------------------------------------------------------------------

    def test_compound_commands_and_global_options(self) -> None:
        for command in [
            "git status && git reset --hard",
            "git restore --staged . && git checkout -- .",
            "git restore --staged tracked.txt; git reset --hard",
            "true\ngit reset --hard",
            "git -c core.pager=cat reset --hard",
            "git --no-pager reset --hard",
            "git -P checkout -- .",
            "GIT_TRACE=0 git reset --hard",
            "command git reset --hard",
            "env FOO=1 git reset --hard",
            "/usr/bin/git reset --hard",
            "sh -c 'git reset --hard'",
            "bash -c \"git checkout -- .\"",
            "eval git reset --hard",
            "(git reset --hard)",
            "git -c x=y stash drop",
        ]:
            with self.subTest(command=command):
                target = self.stashed if "stash" in command else self.dirty
                self.assertTrue(asks(command, target))

    def test_second_review_bypasses(self) -> None:
        for command in [
            # A `#` inside a word is not a comment.
            "echo a#b; git reset --hard",
            "git log --format=%h#x; git reset --hard",
            "curl https://example.com/#frag && git reset --hard",
            # Abbreviated long options, which git accepts.
            "git reset --har",
            "git reset --ha",
            "git checkout --forc",
            "git rm --forc tracked.txt",
            # Wrappers whose options take values, and more wrappers.
            "sudo -u nobody git reset --hard",
            "nice -n 10 git reset --hard",
            "env -u FOO git reset --hard",
            "timeout 5 git reset --hard",
            "timeout -s KILL 5 git reset --hard",
            "stdbuf -o L git reset --hard",
            "xargs -n 1 git reset --hard",
            # Shell syntax.
            "! git reset --hard",
            "if true; then git reset --hard; fi",
            "while false; do :; done; git reset --hard",
            "echo `git reset --hard`",
            "echo $(git reset --hard)",
            "git reset --hard>/dev/null",
            "git reset --hard 2>&1",
            "2>/dev/null git reset --hard",
            "git reset \\\n  --hard",
            # Shells with bundled -c.
            "bash -lc 'git reset --hard'",
            "sh -ec 'git reset --hard'",
            "bash -c -- 'git reset --hard'",
            "bash -o pipefail -c 'git reset --hard'",
            # Real loss the first rewrite had no rule for.
            "git checkout -p",
            "git merge --abort",
            "git rebase --abort",
            "git read-tree -u --reset HEAD",
            "git checkout-index -f -a",
            "git checkout --pathspec-from-file=list.txt HEAD",
        ]:
            with self.subTest(command=command):
                self.assertTrue(asks(command, self.dirty))
        for command in ["git clean --forc -d", "git clean -d --f"]:
            with self.subTest(command=command):
                self.assertTrue(asks(command, self.untracked))
        branch = make_repo(self.tmp / "switchy")
        git(branch, "branch", "other")
        (branch / "tracked.txt").write_text("edited\n")
        self.assertTrue(asks("git switch --discard other", branch))

    def test_directories_it_cannot_resolve_ask(self) -> None:
        for command in [
            "cd - && git reset --hard",
            'cd "$PWD" && git reset --hard',
            'git -C "$PWD" reset --hard',
            'cd "$HOME/x" && git reset --hard',
            "cd /does/not/exist; git reset --hard",
            "popd; git reset --hard",
        ]:
            with self.subTest(command=command):
                self.assertTrue(asks(command, self.clean))
        code, out, _ = run_hook_raw({"tool_input": {"command": "git reset --hard"}, "cwd": 5})
        self.assertEqual(code, 0)
        self.assertTrue(out and out["hookSpecificOutput"]["permissionDecision"] == "ask")

    def test_a_subshell_cd_does_not_leak(self) -> None:
        self.assertFalse(asks(f"(cd {self.dirty} && git status); git reset --hard", self.clean))
        self.assertTrue(asks(f"(cd {self.clean} && git status); git reset --hard", self.dirty))

    def test_worktree_remove_force_checks_that_worktree(self) -> None:
        wt = self.tmp / "wt"
        git(self.clean, "worktree", "add", "-q", str(wt), "-b", "wt")
        self.assertFalse(asks(f"git worktree remove --force {wt}", self.clean))
        (wt / "scratch.txt").write_text("unsaved\n")
        self.assertTrue(asks(f"git worktree remove --force {wt}", self.clean))
        self.assertFalse(asks(f"git worktree remove {wt}", self.clean), "git refuses without --force")

    def test_second_review_false_positives(self) -> None:
        for command in [
            "git restore",
            "git clean -f -i",
            "git restore -s HEAD --staged tracked.txt",
            "git checkout -b HEAD",
        ]:
            with self.subTest(command=command):
                self.assertFalse(asks(command, self.dirty))

    def test_earlier_commands_in_the_line_make_it_ask(self) -> None:
        self.assertTrue(asks("git add -A && git reset --hard", self.untracked))
        self.assertTrue(asks("git stash && git stash drop", self.dirty))
        self.assertTrue(asks("git stash -u && git stash clear", self.untracked))
        self.assertTrue(asks("echo x > tracked.txt && git checkout -- tracked.txt", self.clean))
        self.assertTrue(asks("make build; git reset --hard", self.clean))
        # Read-only commands before it don't count.
        self.assertFalse(asks("git fetch && git status && git reset --hard origin/main", self.clean))
        self.assertFalse(asks("ls && git diff && git reset --hard", self.clean))

    def test_files_the_target_commit_would_overwrite(self) -> None:
        repo = make_repo(self.tmp / "overlap")
        git(repo, "switch", "-q", "-c", "other")
        (repo / "u.txt").write_text("theirs\n")
        (repo / ".env").write_text("THEIRS=1\n")
        git(repo, "add", "-f", "u.txt", ".env")
        git(repo, "commit", "-qm", "other tracks u.txt and .env")
        git(repo, "switch", "-q", "main")
        (repo / "u.txt").write_text("mine\n")
        self.assertTrue(asks("git reset --hard other", repo))
        self.assertTrue(asks("git checkout -f other", repo))
        self.assertTrue(asks("git switch --discard-changes other", repo))
        (repo / "u.txt").unlink()
        (repo / ".env").write_text("SECRET=1\n")
        self.assertTrue(asks("git checkout other", repo), "ignored .env would be overwritten")
        self.assertTrue(asks("git switch other", repo))
        (repo / ".env").unlink()
        self.assertFalse(asks("git checkout other", repo))
        self.assertFalse(asks("git reset --hard other", repo))

    def test_third_review_bypasses(self) -> None:
        self.assertTrue(asks("git checkout '*.txt'", self.dirty), "quoted glob pathspec")
        self.assertTrue(asks(f"env -C {self.dirty} git reset --hard", self.clean))
        self.assertTrue(asks(f"env --chdir={self.dirty} git reset --hard", self.clean))
        self.assertTrue(asks('cd "$(git rev-parse --show-toplevel)" && git checkout tracked.txt', self.dirty))
        self.assertTrue(asks('cd "$SOMEWHERE" && git checkout tracked.txt', self.clean), "unknown dir asks")
        self.assertTrue(asks("git -c clean.requireForce=false clean", self.untracked))
        self.assertFalse(asks("git clean", self.untracked), "git refuses without -f")
        git(self.untracked, "config", "clean.requireForce", "false")
        self.assertTrue(asks("git clean -d", self.untracked))
        self.assertTrue(asks("git reflog delete stash@{0}", self.stashed))
        self.assertTrue(asks("git reflog expire --expire=now --all", self.stashed))
        self.assertTrue(asks("git submodule foreach 'git reset --hard'", self.clean))
        (self.dirty / "dest.txt").write_text("x\n")
        git(self.dirty, "add", "dest.txt")
        self.assertTrue(asks("git mv -f dest.txt tracked.txt", self.dirty))
        self.assertTrue(asks("bash <<< 'git reset --hard'", self.dirty))
        self.assertTrue(asks("echo 'git reset --hard' | sh", self.dirty))
        self.assertTrue(asks("bash <<'EOF'\ngit reset --hard\nEOF", self.dirty))
        self.assertTrue(asks('echo "$(git reset --hard)"', self.dirty))
        self.assertTrue(asks("cd \"`git reset --hard`\"", self.dirty))
        nested = "git reset --hard"
        for _ in range(6):
            nested = "bash -c " + json.dumps(nested)
        self.assertTrue(asks(nested, self.clean), "nesting deeper than followed asks")

    def test_worktree_remove_without_force_checks_ignored_files(self) -> None:
        wt = self.tmp / "wt-ignored"
        git(self.clean, "worktree", "add", "-q", str(wt), "-b", "wt-ignored")
        self.assertFalse(asks(f"git worktree remove {wt}", self.clean))
        (wt / ".env").write_text("SECRET=1\n")
        self.assertTrue(asks(f"git worktree remove {wt}", self.clean))

    def test_heredoc_bodies_are_data(self) -> None:
        for command in [
            "git commit -F - <<EOF\nNever run git checkout -- . here\nEOF",
            "cat > NOTES.md <<'EOF'\ngit clean -fdx\ngit reset --hard\nEOF",
            'git commit -m "$(cat <<\'EOF\'\nfix: stop git reset --hard\nEOF\n)"',
            "cat <<-EOF\n\tgit stash drop\n\tEOF",
        ]:
            with self.subTest(command=command):
                self.assertFalse(asks(command, self.dirty))
                self.assertFalse(asks(command, self.stashed))

    def test_nul_in_a_path_asks_instead_of_crashing(self) -> None:
        code, out, _ = run_hook("git checkout -- a\x00b", self.dirty)
        self.assertEqual(code, 0)
        self.assertTrue(out and out["hookSpecificOutput"]["permissionDecision"] == "ask")

    def test_resolves_the_directory_the_command_acts_on(self) -> None:
        self.assertTrue(asks(f"cd {self.dirty} && git reset --hard", self.clean))
        self.assertTrue(asks("cd ../dirty && git reset --hard", self.clean))
        self.assertTrue(asks(f"git -C {self.dirty} reset --hard", self.clean))
        self.assertFalse(asks(f"git -C {self.clean} reset --hard", self.dirty))
        spaced = make_repo(self.tmp / "my repo")
        (spaced / "tracked.txt").write_text("edited\n")
        self.assertTrue(asks(f'git -C "{spaced}" reset --hard', self.clean))

    def test_only_changes_in_the_named_paths_count(self) -> None:
        self.assertFalse(asks("git checkout -- other.txt", self.dirty), "other.txt has no changes")
        self.assertFalse(asks("git restore other.txt", self.dirty))

    def test_an_unresolvable_repository_asks(self) -> None:
        self.assertTrue(asks("git --git-dir=/elsewhere/.git reset --hard", self.clean))
        self.assertTrue(asks("GIT_DIR=/elsewhere/.git git reset --hard", self.clean))

    # -- Never in the way ---------------------------------------------------------------------------------------------

    def test_safe_commands_pass_on_a_dirty_tree(self) -> None:
        for command in [
            "git status",
            "git diff",
            "git checkout main",
            "git checkout -b feature",
            "git switch main",
            "git reset --soft HEAD~1",
            "git reset",
            "git reset --keep HEAD",
            "git restore --staged .",
            "git restore -S tracked.txt",
            "git stash push -u -m wip",
            "git stash pop",
            "git rm --cached -f tracked.txt",
            "ls -la",
        ]:
            with self.subTest(command=command):
                self.assertFalse(asks(command, self.dirty))
                self.assertFalse(asks(command, self.stashed))

    def test_words_inside_arguments_are_not_commands(self) -> None:
        for command in [
            'git commit -m "docs: never run git reset --hard"',
            "echo 'git stash drop'",
            'gh pr create --body "use git checkout -- . with care"',
            "grep -r 'git clean -fd' .",
            "# git reset --hard",
        ]:
            with self.subTest(command=command):
                self.assertFalse(asks(command, self.dirty))
                self.assertFalse(asks(command, self.stashed))

    def test_outside_a_repository_nothing_is_at_stake(self) -> None:
        plain = self.tmp / "plain"
        plain.mkdir()
        self.assertFalse(asks("git reset --hard", plain))

    # -- Output and failure modes -------------------------------------------------------------------------------------

    def test_the_reason_says_what_would_be_lost(self) -> None:
        _, out, _ = run_hook("git reset --hard", self.dirty)
        assert out is not None
        reason = out["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        self.assertIn("1 changed tracked file", reason)
        self.assertIn(str(self.dirty), reason)

    def test_bad_payload_warns_and_does_not_block(self) -> None:
        result = subprocess.run([sys.executable, str(GUARD)], input="not json", capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not checked", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_a_slow_repository_asks_instead_of_guessing(self) -> None:
        original = guard.GIT_TOTAL_SECONDS
        guard.GIT_TOTAL_SECONDS = 0.0
        try:
            decision = guard.decide("git reset --hard", str(self.clean))
        finally:
            guard.GIT_TOTAL_SECONDS = original
        self.assertEqual(decision.decision, "ask")
        self.assertIn("didn't finish in time", decision.reason)

    def test_unbalanced_quotes_still_parse(self) -> None:
        self.assertTrue(asks("git reset --hard; echo 'oops", self.dirty))

    def test_classify_is_pure_for_safe_input(self) -> None:
        self.assertEqual(guard.classify("git log --oneline", "."), [])


if __name__ == "__main__":
    unittest.main()
