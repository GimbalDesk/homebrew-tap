import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from contextlib import chdir, redirect_stdout
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "prepare-release.py"
ARCHES = ("arm64", "x86_64")


def fixture(version, override=None):
    sums = {}
    for arch in ARCHES:
        name = f"open-360-link-v{version}-macos-{arch}.tar.gz"
        sums[name] = hashlib.sha256(name.encode()).hexdigest()
    if override is not None:
        sums[next(iter(sums))] = override
    manifest = "".join(f"{digest}  {name}\n" for name, digest in sums.items()).encode()
    sums["SHA256SUMS.txt"] = hashlib.sha256(manifest).hexdigest()
    release = {
        "tag_name": f"v{version}", "draft": False, "prerelease": False, "published_at": "2026-01-01",
        "assets": [{"name": name, "state": "uploaded", "digest": "sha256:" + digest} for name, digest in sums.items()],
    }
    return release, manifest


def run_update(version, release, manifest):
    responses = [io.BytesIO(json.dumps(release).encode()), io.BytesIO(manifest)]
    output = io.StringIO()
    with (
        patch.object(sys, "argv", [str(SCRIPT), version]),
        patch("urllib.request.urlopen", side_effect=responses) as http,
        redirect_stdout(output),
    ):
        runpy.run_path(str(SCRIPT), run_name="__main__")
    endpoint = "latest" if version == "--latest" else f"tags/v{version}"
    expected = f"https://api.github.com/repos/GimbalDesk/open-360-link/releases/{endpoint}"
    assert http.call_args_list[0].args[0].full_url == expected
    return output.getvalue()


class PrepareReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(temp))
        Path("Formula").mkdir()
        self.stable = Path("Formula/open-360-link.rb")

    def test_scheduled_run_recovers_a_missed_release_and_then_skips_native_jobs(self):
        self.assertEqual(run_update("1.1.0", *fixture("1.1.0")), "version=1.1.0\n")
        self.assertEqual(run_update("--latest", *fixture("1.2.0")), "version=1.2.0\n")
        self.assertIn("open-360-link-v1.2.0-macos-arm64", self.stable.read_text())
        pinned = Path("Formula/open-360-link@1.2.0.rb")
        self.assertIn("open-360-link-v1.2.0-macos-x86_64", pinned.read_text())
        self.assertEqual(run_update("--latest", *fixture("1.2.0")), "")
        self.assertEqual(run_update("--latest", *fixture("1.1.0")), "")

        pinned.unlink()
        self.assertEqual(run_update("--latest", *fixture("1.2.0")), "version=1.2.0\n")
        self.assertTrue(pinned.is_file())

    def test_schedule_rejects_an_unstable_or_incomplete_latest_release(self):
        release, manifest = fixture("1.2.0")
        for change in ({"tag_name": "v1.2.0-rc.1"}, {"draft": True}, {"prerelease": True}, {"assets": []}):
            with self.subTest(change=change), self.assertRaises(SystemExit):
                run_update("--latest", {**release, **change}, manifest)
        self.assertEqual(list(Path("Formula").iterdir()), [])

    def test_updates_pinned_versions_without_rolling_back_latest(self):
        run_update("1.2.0", *fixture("1.2.0"))
        run_update("1.10.0", *fixture("1.10.0"))
        latest = self.stable.read_bytes()
        self.assertIn(b"open-360-link-v1.10.0-macos-arm64.tar.gz", latest)
        self.assertIn(b"open-360-link-v1.10.0-macos-x86_64.tar.gz", latest)
        self.assertIn(b'    depends_on "rust" => :build', latest)
        self.assertIn(b"if build.head?", latest)
        self.assertIn(b"<key>NSMicrophoneUsageDescription</key>", latest)

        run_update("1.3.0", *fixture("1.3.0"))
        pinned = Path("Formula/open-360-link@1.3.0.rb").read_bytes()
        self.assertIn(b"class Open360LinkAT130 < Formula", pinned)
        self.assertIn(b"keg_only :versioned_formula", pinned)
        self.assertIn(b"<key>NSMicrophoneUsageDescription</key>", pinned)
        self.assertNotIn(b'    depends_on "rust"', pinned)
        self.assertTrue(Path("Formula/open-360-link@1.2.0.rb").is_file())
        run_update("1.3.0", *fixture("1.3.0"))
        run_update("1.10.0", *fixture("1.10.0"))
        self.assertEqual(self.stable.read_bytes(), latest)
        self.assertEqual(Path("Formula/open-360-link@1.3.0.rb").read_bytes(), pinned)

        with self.assertRaisesRegex(SystemExit, "checksums differ"):
            run_update("1.3.0", *fixture("1.3.0", "b" * 64))
        self.assertEqual(self.stable.read_bytes(), latest)
        self.assertEqual(Path("Formula/open-360-link@1.3.0.rb").read_bytes(), pinned)

    def test_rejects_unpublished_releases_and_incomplete_or_inconsistent_downloads(self):
        for failure in ("version", "draft", "prerelease", "manifest", "intel_tar"):
            with self.subTest(failure=failure):
                release, manifest = fixture("1.0.0")
                version = "1.0.0"
                if failure == "version":
                    version = "1.0.0-rc.1"
                elif failure in ("draft", "prerelease"):
                    release[failure] = True
                elif failure == "manifest":
                    manifest += b"\n"
                else:
                    release["assets"].pop(1)
                with self.assertRaises(SystemExit):
                    run_update(version, release, manifest)
                self.assertEqual(list(Path("Formula").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
