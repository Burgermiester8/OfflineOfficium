"""build-exe.py's release: the tag names the commit the release is built from
(GitHub otherwise tags its default branch, main, whatever was built). Asks
GitHub, so it needs gh signed in and the network."""
import importlib.util
import os
import subprocess
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("build_exe", os.path.join(HERE, "build-exe.py"))
build_exe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_exe)


class ReleaseTarget(unittest.TestCase):
    def test_the_commit_built_here_when_github_has_it(self):
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True,
                              text=True, check=True).stdout.strip()
        upstream = subprocess.run(["git", "branch", "-r", "--contains", head], cwd=HERE,
                                  capture_output=True, text=True).stdout.strip()
        if not upstream:
            self.skipTest("this commit is not pushed")
        self.assertEqual(build_exe.release_target(build_exe.find_gh()), head)

    def test_stops_for_a_commit_github_has_not(self):
        with self.assertRaises(SystemExit) as stop:
            build_exe.release_target(build_exe.find_gh(), "0123456789abcdef0123456789abcdef01234567")
        self.assertIn("push", str(stop.exception))


if __name__ == "__main__":
    unittest.main()
