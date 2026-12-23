import gzip
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tarfile
import tempfile
import unittest
from contextlib import chdir
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "prepare-release.py"
ARCHES = ("arm64", "x86_64")


def package(root, arch, missing=None):
    header = bytes.fromhex("cffaedfe0c000001" if arch == "arm64" else "cffaedfe07000001")
    files = {f"open-360-link-{tool}": header for tool in ("ctl", "gui", "server")}
    files.update({"assets/orbit-lens.icns": b"icon", "assets/fonts/Inter-LICENSE.txt": b"license"})
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as archive:
        for path, content in files.items():
            if path != missing:
                entry = tarfile.TarInfo(f"{root}/{path}")
                entry.size = len(content)
                entry.mode = 0o755
                archive.addfile(entry, io.BytesIO(content))
    return gzip.compress(data.getvalue(), mtime=0)


def fixture(version, override=None, *, intel_arch="x86_64", missing=None):
    downloads = {}
    for arch in ARCHES:
        root = f"open-360-link-v{version}-macos-{arch}"
        downloads[f"{root}.tar.gz"] = package(root, intel_arch if arch == "x86_64" else arch, missing)
    sums = {name: hashlib.sha256(data).hexdigest() for name, data in downloads.items()}
    if override is not None:
        sums[next(iter(sums))] = override
    manifest = "".join(f"{digest}  {name}\n" for name, digest in sums.items()).encode()
    sums["SHA256SUMS.txt"] = hashlib.sha256(manifest).hexdigest()
    release = {
        "tag_name": f"v{version}", "draft": False, "prerelease": False, "published_at": "2026-01-01",
        "assets": [{"name": name, "state": "uploaded", "digest": "sha256:" + digest} for name, digest in sums.items()],
    }
    return release, manifest, downloads


def run_update(argument, release, manifest, downloads):
    tag = release["tag_name"]
    base = f"https://github.com/GimbalDesk/open-360-link/releases/download/{tag}"
    responses = {
        f"https://api.github.com/repos/GimbalDesk/open-360-link/releases/tags/{tag}": json.dumps(release).encode(),
        f"{base}/SHA256SUMS.txt": manifest,
        **{f"{base}/{name}": data for name, data in downloads.items()},
    }

    def fetch(request, timeout):
        return io.BytesIO(responses[request.full_url])

    with patch.object(sys, "argv", [str(SCRIPT), argument]), patch("urllib.request.urlopen", side_effect=fetch):
        runpy.run_path(str(SCRIPT), run_name="__main__")


class PrepareReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(temp))
        Path("Formula").mkdir()
        self.stable = Path("Formula/open-360-link.rb")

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
                release, manifest, downloads = fixture("1.0.0")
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
                    run_update(version, release, manifest, downloads)
                self.assertEqual(list(Path("Formula").iterdir()), [])

    def test_bad_packages_fail_before_writing_either_formula(self):
        for options, message in (
            ({"override": "a" * 64}, "Download checksum mismatch"),
            ({"intel_arch": "arm64"}, "x86_64 executable"),
            ({"missing": "assets/orbit-lens.icns"}, "Missing or empty"),
        ):
            with self.subTest(options=options):
                with self.assertRaisesRegex(SystemExit, message):
                    run_update("1.3.0", *fixture("1.3.0", **options))
                self.assertEqual(list(Path("Formula").iterdir()), [])

    def test_check_detects_stale_and_missing_formulas_without_rewriting(self):
        release = fixture("1.3.0")
        run_update("1.3.0", *release)
        run_update("--check", *release)
        pinned = Path("Formula/open-360-link@1.3.0.rb")
        for path in (self.stable, pinned):
            original = path.read_text()
            path.write_text(original + "# stale\n")
            with self.assertRaisesRegex(SystemExit, "does not match"):
                run_update("--check", *release)
            self.assertEqual(path.read_text(), original + "# stale\n")
            path.write_text(original)
        pinned.unlink()
        with self.assertRaisesRegex(SystemExit, "does not match"):
            run_update("--check", *release)
        self.assertFalse(pinned.exists())


if __name__ == "__main__":
    unittest.main()
