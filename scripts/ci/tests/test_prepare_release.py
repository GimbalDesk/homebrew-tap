import hashlib
import io
import json
import os
import runpy
import subprocess
import tarfile
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch


CI = Path(__file__).resolve().parents[1]
stage_formula = runpy.run_path(str(CI / "prepare-release.py"))["stage_formula"]

HEAD_RECIPE = '''class Open360Link < Formula
  license "MIT"
  head "https://github.com/GimbalDesk/open-360-link.git", branch: "master"
end
'''


class PrepareReleaseTests(unittest.TestCase):
    def test_only_canonical_stable_versions_reach_git(self):
        for version in ("01.0.0", "1.00.0", "1.0.00", "1.0.0-rc.1", "1.0.0+build", "v1.0.0", "1.0"):
            with (
                self.subTest(version=version),
                patch.dict(os.environ, {"RELEASE_VERSION": version}),
                patch("subprocess.run") as git,
            ):
                with self.assertRaisesRegex(SystemExit, "Expected a stable version"):
                    runpy.run_path(str(CI / "prepare-release.py"), run_name="__main__")
                git.assert_not_called()

    def test_prerelease_cannot_be_promoted_to_stable(self):
        release = {"tag_name": "v1.0.0", "draft": False, "prerelease": True, "published_at": "2026-01-01"}
        missing_branch = subprocess.CompletedProcess(args=[], returncode=2)
        with (
            patch.dict(os.environ, {"RELEASE_VERSION": "1.0.0"}),
            patch("subprocess.run", return_value=missing_branch),
            patch("subprocess.check_output", return_value=json.dumps(release).encode()) as api,
            self.assertRaisesRegex(SystemExit, "published stable"),
        ):
            runpy.run_path(str(CI / "prepare-release.py"), run_name="__main__")
        api.assert_called_once_with(["gh", "api", "repos/GimbalDesk/open-360-link/releases/tags/v1.0.0"])

    def test_first_release_keeps_head_and_pins_exact_source(self):
        commit = "a" * 40
        url = f"https://github.com/GimbalDesk/open-360-link/archive/{commit}.tar.gz"
        release = {"tag_name": "v1.0.0", "draft": False, "prerelease": False, "published_at": "2026-01-01"}
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode="w:gz") as source:
            manifest = b'[workspace.package]\nversion = "1.0.0"\n'
            entry = tarfile.TarInfo(f"open-360-link-{commit}/Cargo.toml")
            entry.size = len(manifest)
            source.addfile(entry, io.BytesIO(manifest))
        checksum = hashlib.sha256(archive.getvalue()).hexdigest()
        archive.seek(0)
        with (
            tempfile.TemporaryDirectory() as work,
            chdir(work),
            patch.dict(os.environ, {"RELEASE_VERSION": "1.0.0", "GITHUB_OUTPUT": "outputs"}),
            patch("subprocess.run", return_value=subprocess.CompletedProcess(args=[], returncode=2)),
            patch("subprocess.check_output", side_effect=[json.dumps(release), json.dumps({"sha": commit})]),
            patch("urllib.request.urlopen", return_value=archive) as download,
        ):
            recipe = Path("Formula/open-360-link.rb")
            recipe.parent.mkdir()
            recipe.write_text(HEAD_RECIPE)
            runpy.run_path(str(CI / "prepare-release.py"), run_name="__main__")
            download.assert_called_once_with(url, timeout=60)
            staged = recipe.read_text()
            self.assertEqual(Path("outputs").read_text(), "prepared=true\n")
        self.assertIn(f'  url "{url}"\n', staged)
        self.assertIn('  version "1.0.0"\n', staged)
        self.assertIn(f'  sha256 "{checksum}"\n', staged)
        self.assertIn('  head "https://github.com/GimbalDesk/open-360-link.git", branch: "master"', staged)

    def test_upgrade_cannot_reuse_previous_revision_or_bottles(self):
        stable = stage_formula(HEAD_RECIPE, "0.9.0", "old-source", "old-checksum")
        previous = stable.replace("  head ", '''  revision 1

  bottle do
    root_url "old-bottle"
    sha256 arm64_sequoia: "old-bottle-checksum"
  end

  head ''')
        staged = stage_formula(previous, "0.10.0", "new-source", "new-checksum")
        self.assertIn('version "0.10.0"', staged)
        self.assertIn('sha256 "new-checksum"', staged)
        for stale in ("old-", "revision 1", "bottle do"):
            self.assertNotIn(stale, staged)
        for version in ("0.10.0", "0.9.0"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                stage_formula(staged, version, "other-source", "other-checksum")
