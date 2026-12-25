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
        downloads[f"{root}.dmg"] = f"{version}-{arch}".encode() + b"koly" + bytes(508)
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
        self.cask = Path("Casks/open-360-link-app.rb")
        self.tools = Path("Formula/open-360-link-tools.rb")

    def test_desktop_and_tools_track_latest_and_do_not_require_ffmpeg(self):
        release, manifest, downloads = fixture("1.4.0")
        run_update("1.4.0", release, manifest, downloads)
        for recipe in [self.stable, Path("Formula/open-360-link@1.4.0.rb"), self.tools, self.cask]:
            self.assertNotIn('depends_on "ffmpeg"', recipe.read_text())
        self.assertIn('app "Open 360 Link.app"', self.cask.read_text())
        self.assertIn("auto_updates true", self.cask.read_text())
        self.assertNotIn("open-360-link-gui", self.tools.read_text())
        for name, data in downloads.items():
            path = self.cask if name.endswith(".dmg") else self.tools
            self.assertIn(hashlib.sha256(data).hexdigest(), path.read_text())
        old = [p.read_bytes() for p in (self.cask, self.tools)]
        run_update("1.3.0", *fixture("1.3.0"))
        self.assertEqual(old, [p.read_bytes() for p in (self.cask, self.tools)])
        run_update("1.4.1", *fixture("1.4.1"))
        self.assertIn('version "1.4.1"', self.cask.read_text())
        self.assertIn("docs/macos-first-launch.md", self.cask.read_text())
        self.assertIn("v1.4.1", self.tools.read_text())
        run_update("--check", *fixture("1.4.1"))

    def test_missing_corrupt_or_modified_dmg_never_publishes_partial_update(self):
        run_update("1.4.0", *fixture("1.4.0"))
        recipes = [self.stable, self.tools, self.cask]
        before = [p.read_bytes() for p in recipes]
        for failure in ("missing", "corrupt", "replaced"):
            with self.subTest(failure=failure):
                version = "1.4.0" if failure == "replaced" else "1.4.1"
                release, manifest, downloads = fixture(version)
                name = f"open-360-link-v{version}-macos-x86_64.dmg"
                if failure == "missing":
                    release["assets"] = [a for a in release["assets"] if a["name"] != name]
                elif failure == "corrupt":
                    downloads[name] += b"corrupt"
                else:
                    old = hashlib.sha256(downloads[name]).hexdigest()
                    downloads[name] = b"changed" + downloads[name]
                    manifest = manifest.replace(old.encode(), hashlib.sha256(downloads[name]).hexdigest().encode())
                    for asset in release["assets"]:
                        if asset["name"] in (name, "SHA256SUMS.txt"):
                            content = downloads[name] if asset["name"] == name else manifest
                            asset["digest"] = "sha256:" + hashlib.sha256(content).hexdigest()
                with self.assertRaises(SystemExit):
                    run_update(version, release, manifest, downloads)
                self.assertEqual(before, [p.read_bytes() for p in recipes])
                self.assertFalse(Path("Formula/open-360-link@1.4.1.rb").exists())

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
                    release["assets"] = [a for a in release["assets"] if not a["name"].endswith("x86_64.tar.gz")]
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
        for path in (self.stable, pinned, self.tools, self.cask):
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
