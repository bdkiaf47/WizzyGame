"""Tests use temporary local Git repositories only; no Roblox or GitHub access."""
import contextlib
import io
import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import team

class WorkflowTests(unittest.TestCase):
    VAULT_HOME = team.VAULT + "/Home.md"

    def setUp(self):
        scratch = team.ROOT / ".test-output"
        scratch.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.original = team.ROOT
        self.root = pathlib.Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        team.ROOT = self.repo
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Local Test")
        self.git("config", "user.email", "test@example.invalid")
        self.write("src/ReplicatedStorage/Spells.lua", b"return {}\n")
        self.git("add", ".")
        self.git("commit", "-m", "base")
        self.base = self.git("rev-parse", "HEAD").strip()

    def tearDown(self):
        team.ROOT = self.original
        self.tmp.cleanup()

    def git(self, *args, cwd=None):
        result = subprocess.run(["git", "-C", str(cwd or self.repo), *args],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if result.returncode: raise RuntimeError(result.stdout)
        return result.stdout

    def write(self, path, content):
        path = self.repo / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def get_plan(self, base=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            team.plan(base)
        return json.loads(out.getvalue())

    def test_plan_and_delta(self):
        self.write("src/ReplicatedStorage/Spells.lua", b"return {1}\r\n")
        self.write("src/ServerScriptService/Combat.server.luau", b"print('test')\n")
        self.write("src/StarterPlayer/StarterPlayerScripts/Input.client.lua", b"return nil\n")
        plan = self.get_plan(self.base)
        by_name = {i["instance_path"][-1]: i for i in plan["scripts"]}
        self.assertEqual(by_name["Spells"]["change"], "modified")
        self.assertEqual(by_name["Combat"]["class"], "Script")
        self.assertEqual(by_name["Input"]["class"], "LocalScript")
        self.assertEqual(by_name["Input"]["instance_path"], ["StarterPlayer", "StarterPlayerScripts", "Input"])
        (self.repo / "src/ReplicatedStorage/Spells.lua").unlink()
        self.assertEqual(len(self.get_plan(self.base)["removal_candidates"]), 1)

    def test_collision(self):
        self.write("src/ReplicatedStorage/Spells.server.lua", b"print(1)")
        with self.assertRaises(ValueError):
            self.get_plan()

    def test_unmapped_service(self):
        self.write("src/Unknown/Bad.lua", b"return {}")
        with self.assertRaises(ValueError):
            self.get_plan()

    def test_refresh_status_with_simulated_fetch(self):
        from unittest.mock import patch
        self.git("switch", "-c", "feature/test")
        self.git("switch", "main")
        self.write(self.VAULT_HOME, b"# Test fixture only")
        self.git("add", self.VAULT_HOME)
        self.git("commit", "-m", "fixture master update")
        self.git("update-ref", team.MAIN, "HEAD")
        self.git("switch", "feature/test")
        self.write("src/ReplicatedStorage/Spells.lua", b"return {99}")
        real = team.git
        def fake_fetch(*args, **kwargs):
            if args[0] == "fetch":
                return subprocess.CompletedProcess(args, 0, "", "")
            return real(*args, **kwargs)
        with patch.object(team, "git", side_effect=fake_fetch):
            updated = team.refresh()
        self.assertTrue(updated["design_vault_exists"])
        self.assertEqual(updated["commits_missing_from_main"], 1)
        self.assertEqual(updated["branch"], "feature/test")
        self.assertTrue(updated["working_tree"])
        self.assertFalse((self.repo / self.VAULT_HOME).exists())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            team.print_hook(updated)
        self.assertIn(updated["approved_revision"], json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"])
    def test_hook_refresh_does_not_merge(self):
        remote = self.root / "remote.git"
        self.git("init", "--bare", str(remote))
        self.git("remote", "add", "origin", str(remote))
        try:
            self.git("push", "-u", "origin", "main")
        except RuntimeError as exc:
            if "NtCreateDirectoryObject" in str(exc):
                self.skipTest("Windows sandbox blocked Git transport shell")
            raise
        first = team.refresh()
        self.assertFalse(first["design_vault_exists"])
        self.assertEqual(first["commits_missing_from_main"], 0)
        self.git("switch", "-c", "feature/test")
        self.write("src/ReplicatedStorage/Spells.lua", b"return {99}")
        other = self.root / "other"
        self.git("clone", "-b", "main", str(remote), str(other), cwd=self.root)
        self.git("config", "user.name", "Local Test", cwd=other)
        self.git("config", "user.email", "test@example.invalid", cwd=other)
        (other / self.VAULT_HOME).parent.mkdir(parents=True)
        (other / self.VAULT_HOME).write_text("# Test fixture only", encoding="utf8")
        self.git("add", self.VAULT_HOME, cwd=other)
        self.git("commit", "-m", "fixture update", cwd=other)
        self.git("push", "origin", "main", cwd=other)
        updated = team.refresh()
        self.assertTrue(updated["design_vault_exists"])
        self.assertEqual(updated["commits_missing_from_main"], 1)
        self.assertEqual(updated["branch"], "feature/test")
        self.assertTrue(updated["working_tree"])
        self.assertEqual((self.repo / "src/ReplicatedStorage/Spells.lua").read_bytes(), b"return {99}")
        self.assertFalse((self.repo / self.VAULT_HOME).exists())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            team.print_hook(updated)
        self.assertIn(updated["approved_revision"], json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"])

if __name__ == "__main__":
    unittest.main()
