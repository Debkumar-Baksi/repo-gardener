import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gardener as g

CONFIG = {"days_between_visits": 14, "models": ["m"], "opt_out_topic": "no-gardener"}


def repo(name, created="2025-01-01T00:00:00Z", pushed="2026-12-30T00:00:00Z"):
    return {"name": name, "created_at": created, "pushed_at": pushed, "description": None,
            "full_name": f"me/{name}", "default_branch": "main"}


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def test_order_new_first_and_rested_only(self):
        now = dt.datetime(2026, 12, 31, tzinfo=dt.timezone.utc)
        state = {"recent": {"visited": "2026-12-25T00:00:00Z"},
                 "due": {"visited": "2026-12-01T00:00:00Z"},
                 "idle": {"visited": "2026-12-01T00:00:00Z"}}
        repos = [repo("recent"), repo("due"), repo("idle", pushed="2026-11-01T00:00:00Z"),
                 repo("old"), repo("brand_new", created="2026-12-30T00:00:00Z")]
        order = [r["name"] for r in g.visit_order(repos, state, CONFIG, now)]
        self.assertEqual(order, ["brand_new", "old", "due"])

    def test_owner_is_detected_and_own_repos_skipped(self):
        def listed(name, **changes):
            return {**repo(name), "fork": False, "archived": False, "private": False,
                    "size": 5, "topics": [], **changes}
        repos = [listed("app"), listed("Someone"), listed("my-gardener"), listed("f", fork=True),
                 listed("no", topics=["no-gardener"]), listed("empty", size=0)]
        config = {**CONFIG, "owner": "", "exclude": []}
        env = {"GITHUB_REPOSITORY_OWNER": "someone", "GITHUB_REPOSITORY": "someone/my-gardener"}
        with mock.patch.dict("os.environ", env), \
                mock.patch.object(g, "github", return_value=repos) as api:
            self.assertEqual([r["name"] for r in g.eligible_repos(config)], ["app"])
        self.assertIn("/users/someone/", api.call_args.args[1])
        with mock.patch.dict("os.environ", {}, clear=True), self.assertRaises(SystemExit):
            g.find_owner(config)

    def test_edits_are_checked(self):
        (self.dir / "a.py").write_text("x = 1\ny = 2\ny = 2\n")
        edits = [
            {"path": "a.py", "find": "x = 1", "replace": "x = 3", "reason": "ok"},
            {"path": "a.py", "find": "x = 3", "replace": "x = (", "reason": "breaks"},
            {"path": "a.py", "find": "y = 2", "replace": "y = 4", "reason": "ambiguous"},
            {"path": "../evil.py", "find": "a", "replace": "b", "reason": "outside"},
        ]
        self.assertEqual(g.apply_edits(self.dir, ["a.py"], edits), ["- `a.py`: ok"])
        self.assertEqual((self.dir / "a.py").read_text(), "x = 3\ny = 2\ny = 2\n")

    def test_readme_kept_when_links_are_dropped(self):
        (self.dir / "README.md").write_text("See https://example.com/demo and ![s](shot.png)")
        answer = {"readme": "new " * 50, "guide": "guide " * 50}
        with mock.patch.object(g, "ask_ai", return_value=answer):
            g.write_docs(self.dir, repo("r"), ["README.md"], ["m"])
        self.assertIn("example.com", (self.dir / "README.md").read_text())
        self.assertTrue((self.dir / "docs/GUIDE.md").exists())

    def test_secret_files_never_reach_the_ai(self):
        for name in ("secrets.py", "credentials.js", "main.py"):
            (self.dir / name).write_text(f"value = 'inside {name}'")
        text = g.snapshot(self.dir, ["secrets.py", "credentials.js", "main.py"])
        self.assertIn("inside main.py", text)
        self.assertNotIn("inside secrets.py", text)
        self.assertNotIn("inside credentials.js", text)

    def test_slow_model_falls_through_to_the_next(self):
        reply = mock.MagicMock()
        reply.__enter__.return_value.read.return_value = (
            b'{"candidates": [{"finishReason": "STOP", '
            b'"content": {"parts": [{"text": "{\\"ok\\": 1}"}]}}]}')
        with mock.patch.dict("os.environ", {"GEMINI_API_KEY": "fake"}), \
                mock.patch.object(g.urllib.request, "urlopen",
                                  side_effect=[TimeoutError("timed out"), reply]) as calls:
            self.assertEqual(g.ask_ai("hi", ["slow", "fast"]), {"ok": 1})
        self.assertIn("/fast:", calls.call_args.args[0].full_url)

    def test_full_visit_pushes_two_branches(self):
        """Real git against a local remote; only GitHub's API and the AI are faked."""
        remote, seed = self.dir / "remote.git", self.dir / "seed"
        g.git(self.dir, "init", "-q", "--bare", "-b", "main", str(remote))
        g.git(self.dir, "init", "-q", "-b", "main", str(seed))
        (seed / "app.py").write_text("x = 1\n")
        g.commit(seed, "start")
        g.git(seed, "push", "-q", str(remote), "main")
        real_git, pulls = g.git, []

        def local_git(folder, *args, **kwargs):
            args = [str(remote) if str(a).startswith("https://github.com/") else a for a in args]
            return real_git(folder, *args, **kwargs)

        def fake_github(method, path, body=None):
            pulls.append(body)
            return {"html_url": "local"}

        answers = [{"readme": "readme " * 30, "guide": "guide " * 30},
                   {"edits": [{"path": "app.py", "find": "x = 1", "replace": "x = 2",
                               "reason": "fix"}]}]
        with mock.patch.object(g, "git", local_git), \
                mock.patch.object(g, "github", fake_github), \
                mock.patch.object(g, "ask_ai", side_effect=answers), \
                mock.patch.dict("os.environ", {"GEMINI_API_KEY": "fake"}):
            g.tend(repo("r"), CONFIG, dry_run=False)
        self.assertEqual([p["head"] for p in pulls], [g.DOCS_BRANCH, g.CODE_BRANCH])
        self.assertEqual(real_git(remote, "show", "gardener/code:app.py"), "x = 2\n")
        self.assertIn("README.md", real_git(remote, "ls-tree", "--name-only", "gardener/docs"))
        self.assertEqual(real_git(remote, "show", "main:app.py"), "x = 1\n")


if __name__ == "__main__":
    unittest.main()
