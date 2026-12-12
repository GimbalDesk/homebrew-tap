"""Install a published controller version into the stable and versioned tap formulas."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from string import Template
from urllib.request import Request, urlopen


REPO = "GimbalDesk/open-360-link"
ARCHES = ("arm64", "x86_64")
VERSION = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"
BASE = f"https://github.com/{REPO}/releases/download"
TEMPLATE = Path(__file__).with_name("open-360-link.rb.in")
HEAD = """
  head do
    url "https://github.com/GimbalDesk/open-360-link.git", branch: "master"
    depends_on "rust" => :build
  end
"""
HEAD_FETCH = """
  def fetch
    system "cargo", "fetch", *std_cargo_fetch_args if build.head?
  end
"""
BINARIES = 'bin.install "open-360-link-ctl", "open-360-link-gui", "open-360-link-server"'


def read_url(url):
    request = Request(url)
    if url.startswith("https://api.github.com/") and (token := os.environ.get("GH_TOKEN")):
        request.add_header("Authorization", f"Bearer {token}")
    with urlopen(request, timeout=60) as response:
        return response.read()


def archive(version, arch):
    return f"open-360-link-v{version}-macos-{arch}.tar.gz"


def published_release(version):
    if version is not None and not re.fullmatch(VERSION, version):
        raise ValueError("Expected a stable version such as 1.0.0")
    endpoint = "latest" if version is None else f"tags/v{version}"
    release = json.loads(read_url(f"https://api.github.com/repos/{REPO}/releases/{endpoint}"))
    tag = release["tag_name"]
    if not re.fullmatch(f"v{VERSION}", tag) or (version is not None and tag != f"v{version}"):
        raise ValueError("Unexpected stable release tag")
    if release["draft"] or release["prerelease"] or not release["published_at"]:
        raise ValueError(f"{tag} must be a published stable release")
    return release


def release_checksums(release):
    tag = release["tag_name"]
    version = tag[1:]
    assets = {asset["name"]: asset["digest"] for asset in release["assets"] if asset["state"] == "uploaded"}
    manifest = read_url(f"{BASE}/{tag}/SHA256SUMS.txt")
    if assets.get("SHA256SUMS.txt") != "sha256:" + hashlib.sha256(manifest).hexdigest():
        raise ValueError(f"Invalid checksum manifest for {tag}")

    sums = {}
    for line in manifest.decode("ascii").splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  (\S+)", line)
        if not match or match[2] in sums:
            raise ValueError(f"Invalid or duplicate checksum line in {tag}")
        sums[match[2]] = match[1]
    result = {}
    for arch in ARCHES:
        name = archive(version, arch)
        if name not in sums or assets.get(name) != f"sha256:{sums[name]}":
            raise ValueError(f"Missing or conflicting checksum for {name}")
        result[arch] = sums[name]
    return result


def render(version, sums, pinned):
    install = "    " + BINARIES
    if not pinned:
        install = """    if build.head?
      %w[cli gui server].each do |crate|
        system "cargo", "install", *std_cargo_args(path: "crates/open-360-link-#{crate}"), "--no-track"
      end
    else
      """ + BINARIES + """
    end"""
    return Template(TEMPLATE.read_text()).substitute(
        class_name="Open360Link" + ("AT" + version.replace(".", "") if pinned else ""),
        version=version,
        keg_only="\n  keg_only :versioned_formula\n" if pinned else "",
        url_base=f"{BASE}/v{version}",
        arm_sha=sums["arm64"],
        intel_sha=sums["x86_64"],
        head_spec="" if pinned else HEAD,
        head_fetch="" if pinned else HEAD_FETCH,
        install_binaries=install,
    )


def current_release(path):
    if not path.exists():
        return None, {}
    text = path.read_text()
    matches = re.findall(
        rf'^      url "{re.escape(BASE)}/v({VERSION})/open-360-link-v\1-macos-(arm64|x86_64)\.tar\.gz"\n'
        r'^      sha256 "([a-f0-9]{64})"$',
        text,
        re.MULTILINE,
    )
    versions = {version for version, arch, digest in matches}
    sums = {arch: digest for version, arch, digest in matches}
    if len(matches) != 2 or len(versions) != 1 or sums.keys() != set(ARCHES):
        raise ValueError(f"Cannot identify the pinned macOS archives in {path}")
    return versions.pop(), sums


def update(requested, directory):
    release = published_release(requested)
    version = release["tag_name"][1:]
    stable = directory / "open-360-link.rb"
    pinned = directory / f"open-360-link@{version}.rb"
    latest, stable_sums = current_release(stable)
    previous, pinned_sums = current_release(pinned)
    newer = latest is None or tuple(map(int, latest.split("."))) < tuple(map(int, version.split(".")))
    # A scheduled check only fills gaps. An explicit dispatch can reapply a recipe fix.
    if requested is None and not newer and previous == version:
        return None

    sums = release_checksums(release)
    if previous is not None and (previous != version or pinned_sums != sums):
        raise ValueError(f"Published archive checksums differ from {pinned}")
    if latest == version and stable_sums != sums:
        raise ValueError(f"Published archive checksums differ from {stable}")

    # A current-version retry can also apply a recipe fix with the same archive checksums.
    if previous is None or latest == version:
        pinned.write_text(render(version, sums, pinned=True))
    if newer or latest == version:
        stable.write_text(render(version, sums, pinned=False))
    return version


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("version", nargs="?", help="numeric stable version, e.g. 1.0.0")
    target.add_argument("--latest", action="store_true", help="catch up if the latest release is missing")
    try:
        version = update(parser.parse_args().version, Path("Formula"))
        if version:
            print(f"version={version}")
    except ValueError as error:
        raise SystemExit(str(error)) from None
