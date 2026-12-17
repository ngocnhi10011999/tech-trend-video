"""tools/verify_script.py is the deterministic gate on a /video package.

A script that overruns, opens without a hook, leaves dead air, or states a
number its summary does not back must fail here rather than reach the camera.
"""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
import verify_script  # noqa: E402

GOOD = REPO_ROOT / "tests" / "fixtures" / "package_ok"


class Package(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.dir = self.tmp / "pkg"
        shutil.copytree(GOOD, self.dir)

    def edit(self, name, old, new):
        path = self.dir / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def failures(self):
        results = verify_script.check(self.dir, 4.0, 60, 90, 32, 2)
        return [name for ok, name, _ in results if not ok]

    def test_sample_package_passes(self):
        self.assertEqual(self.failures(), [])

    def test_cli_exit_codes(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(verify_script.main(["check", str(self.dir)]), 0)
        self.assertIn("17/17 passed", out.getvalue())
        self.edit("script.md", "[00:00-00:03] HOOK:", "[00:00-00:03] INTRO:")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(verify_script.main(["check", str(self.dir)]), 1)

    def test_ungrounded_number_fails(self):
        self.edit("script.md", "tăng thêm 1.850 sao", "tăng thêm 5.000 sao")
        self.assertIn("every number in script and on-screen text appears in summary.md", self.failures())

    def test_rounded_number_within_tolerance_passes(self):
        # "12 nghìn" stands for 12,400 (3% off) and "1.850" is 1,850 in Vietnamese notation.
        self.assertEqual(verify_script.numbers("12 nghìn", True)[0][1], 12000)
        self.assertEqual(verify_script.numbers("1.850 sao", True)[0][1], 1850)
        self.assertEqual(verify_script.numbers("pandas 2.2", True)[0][1], 2.2)
        self.assertTrue(verify_script.grounded(12000, [12400]))
        self.assertFalse(verify_script.grounded(15000, [12400]))

    def test_late_hook_and_missing_cta_fail(self):
        self.edit("script.md", "[00:00-00:03] HOOK:", "[00:00-00:05] HOOK:")
        self.edit("script.md", "[00:03-00:15] WHAT:", "[00:05-00:15] WHAT:")
        self.edit("storyboard.md", "00:00-00:03", "00:00-00:05")
        self.edit("storyboard.md", "00:03-00:15", "00:05-00:15")
        self.edit("script.md", "] CTA:", "] OUTRO:")
        failed = self.failures()
        self.assertIn("hook opens the video and ends by 0:03", failed)
        self.assertIn("last segment is the CTA", failed)

    def test_gap_between_segments_fails(self):
        self.edit("script.md", "[00:15-00:30] WHY:", "[00:17-00:30] WHY:")
        self.assertIn("segments are contiguous and move forward", self.failures())

    def test_overlong_runtime_and_dead_air_fail(self):
        self.edit("script.md", "[01:00-01:08] CTA:", "[01:00-01:50] CTA:")
        self.edit("storyboard.md", "01:00-01:08", "01:00-01:50")
        failed = self.failures()
        self.assertIn("runtime between 60s and 90s", failed)
        self.assertIn("narration fills at least 70% of the runtime", failed)

    def test_rushed_segment_fails(self):
        self.edit("script.md", "[00:00-00:03] HOOK: Đọc file CSV nhanh gấp 8 lần pandas, có thật không?",
                  "[00:00-00:03] HOOK: Đọc file CSV nhanh gấp 8 lần pandas, có thật không, thử ngay xem sao bạn ơi?")
        self.assertIn("no segment faster than 5.00 words/s", self.failures())

    def test_storyboard_mismatch_and_long_onscreen_text_fail(self):
        self.edit("storyboard.md", "| 6 | 01:00-01:08 | Follow để xem tiếp | Avatar kênh + nút follow |\n", "")
        self.edit("storyboard.md", "Cho data engineer", "Dành cho tất cả các data engineer ngoài kia")
        failed = self.failures()
        self.assertIn("storyboard has one row per script segment with matching times", failed)
        self.assertIn("on-screen text ≤ 2 lines of ≤ 32 chars", failed)

    def test_post_rules(self):
        self.edit("post.md", "#python #rust #dataengineering #github #laptrinh", "#python")
        self.edit("post.md", "12,400 sao", "20,000 sao")
        failed = self.failures()
        self.assertIn("3 to 8 hashtags", failed)
        self.assertIn("numbers in post.md appear in summary.md", failed)

    def test_summary_without_sources_fails(self):
        self.edit("summary.md", "## Sources", "## Links")
        self.assertIn("summary.md lists sources under '## Sources'", self.failures())

    def test_missing_file_stops_early(self):
        (self.dir / "post.md").unlink()
        self.assertEqual(self.failures(), ["all package files present"])

    def test_srt_follows_segment_timings(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(verify_script.main(["srt", str(self.dir), "--chars", "42"]), 0)
        srt = (self.dir / "captions.srt").read_text(encoding="utf-8")
        self.assertTrue(srt.startswith("1\n00:00:00,000 --> "))
        self.assertIn("--> 00:00:03,000\n", srt)  # the hook's last cue ends with the hook
        self.assertIn("--> 00:01:08,000", srt)
        cue_lines = [l for l in srt.splitlines() if l and "-->" not in l and not l.isdigit()]
        self.assertTrue(all(len(l) <= 42 for l in cue_lines))


if __name__ == "__main__":
    unittest.main()
