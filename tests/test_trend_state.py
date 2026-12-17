"""tools/trend_state.py keeps the trend history deduplicated and out of the context.

Reruns of /trends must not add duplicates, a repo must keep one key however its
URL is spelled, and /rank's scores must land on the right entries.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
import trend_state  # noqa: E402


def repo(name, stars, today=None, **extra):
    metrics = {"stars": stars}
    if today is not None:
        metrics["stars_today"] = today
    return {"source": "github", "title": name, "url": f"https://github.com/{name}", "metrics": metrics, **extra}


class Keys(unittest.TestCase):
    def test_github_url_spellings_share_one_key(self):
        keys = {trend_state.make_key({"url": u}) for u in (
            "https://github.com/Owner/Repo", "http://www.github.com/owner/repo/", "https://github.com/owner/repo.git",
            "https://github.com/owner/repo?tab=readme")}
        self.assertEqual(keys, {"gh:owner/repo"})

    def test_linkedin_and_other_urls(self):
        self.assertEqual(trend_state.make_key({"url": "https://www.linkedin.com/posts/a_b-123/?utm=x"}),
                         "li:https://linkedin.com/posts/a_b-123")
        self.assertEqual(trend_state.make_key({"url": "https://github.com/owner/repo/issues/1"}),
                         "url:https://github.com/owner/repo/issues/1")

    def test_non_http_url_is_rejected(self):
        with self.assertRaises(ValueError):
            trend_state.make_key({"url": "javascript:alert(1)"})


class Store(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.state = self.tmp / "seen_items.json"

    def run_cli(self, *argv):
        import contextlib
        import io
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = trend_state.main(["--state", str(self.state), *argv])
        return code, out.getvalue(), err.getvalue()

    def write_items(self, items):
        path = self.tmp / "items.json"
        path.write_text(json.dumps(items), encoding="utf-8")
        return str(path)

    def test_rerun_adds_no_duplicates_and_tracks_star_history(self):
        code, out, _ = self.run_cli("store", "--in", self.write_items([repo("a/one", 100, 10)]), "--date", "2026-12-01")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["added"], ["gh:a/one"])
        code, out, _ = self.run_cli("store", "--in", self.write_items([repo("A/One", 160)]), "--date", "2026-12-04")
        result = json.loads(out)
        self.assertEqual(result["added"], [])
        self.assertEqual(result["updated"], ["gh:a/one"])
        entry = trend_state.load_state(self.state)["items"]["gh:a/one"]
        self.assertEqual([h["stars"] for h in entry["history"]], [100, 160])
        self.assertEqual(entry["status"], "new")

    def test_momentum_prefers_source_figure_then_history(self):
        self.assertEqual(trend_state.momentum({"metrics": {"stars_today": 42}}), 42.0)
        entry = {"metrics": {"stars": 160}, "history": [{"date": "2026-12-01", "stars": 100},
                                                        {"date": "2026-12-04", "stars": 160}]}
        self.assertEqual(trend_state.momentum(entry), 20.0)
        self.assertEqual(trend_state.momentum({"metrics": {"stars_period": 70, "period": "weekly"}}), 10.0)

    def test_dry_run_does_not_write(self):
        self.run_cli("store", "--in", self.write_items([repo("a/one", 1)]), "--dry-run")
        self.assertFalse(self.state.exists())

    def test_bad_items_are_rejected_not_stored(self):
        items = [{"title": "", "url": "https://github.com/a/b"}, {"title": "x", "url": "ftp://x"}, "junk",
                 repo("ok/repo", 5)]
        _, out, _ = self.run_cli("store", "--in", self.write_items(items))
        result = json.loads(out)
        self.assertEqual(result["added"], ["gh:ok/repo"])
        self.assertEqual(len(result["rejected"]), 3)

    def test_long_text_is_clipped(self):
        self.run_cli("store", "--in", self.write_items([repo("a/b", 1, description="x " * 1000)]))
        entry = trend_state.load_state(self.state)["items"]["gh:a/b"]
        self.assertLessEqual(len(entry["description"]), trend_state.TEXT_MAX)

    def test_scores_rank_and_list_orders_by_score(self):
        self.run_cli("store", "--in", self.write_items([repo("a/low", 1, 500), repo("a/high", 1, 5),
                                                        repo("a/skip", 1, 1)]))
        scores = [{"key": "gh:a/low", "score": 40, "notes": "niche"}, {"key": "gh:a/high", "score": 90},
                  {"key": "gh:a/skip", "score": 10, "skip": True}, {"key": "gh:missing", "score": 50},
                  {"key": "gh:a/low", "score": 400}]
        _, out, _ = self.run_cli("scores", "--in", self.write_items(scores))
        result = json.loads(out)
        self.assertIn("gh:missing", result["rejected"])
        _, out, _ = self.run_cli("list", "--status", "ranked")
        keys = [row["key"] for row in json.loads(out)["items"]]
        self.assertEqual(keys, ["gh:a/high", "gh:a/low"])
        entry = trend_state.load_state(self.state)["items"]["gh:a/skip"]
        self.assertEqual(entry["status"], "skipped")

    def test_get_by_url_and_status_change(self):
        self.run_cli("store", "--in", self.write_items([repo("a/b", 1)]))
        code, out, _ = self.run_cli("get", "https://github.com/A/B/")
        self.assertEqual(json.loads(out)["key"], "gh:a/b")
        self.run_cli("status", "gh:a/b", "scripted")
        self.assertEqual(trend_state.load_state(self.state)["items"]["gh:a/b"]["status"], "scripted")
        code, _, err = self.run_cli("get", "gh:nope/nope")
        self.assertEqual(code, 2)
        self.assertIn("no entry", err)


if __name__ == "__main__":
    unittest.main()
