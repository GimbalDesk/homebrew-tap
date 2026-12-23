"""Install a published controller version into the stable and versioned tap formulas."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
from string import Template
import struct
import tarfile
from urllib.request import Request, urlopen


REPO = "GimbalDesk/open-360-link"
MACH_CPU = {"arm64": 0x0100000C, "x86_64": 0x01000007}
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


def release_checksums(version):
    tag = f"v{version}"
    release = json.loads(read_url(f"https://api.github.com/repos/{REPO}/releases/tags/{tag}"))
    if release["tag_name"] != tag or release["draft"] or release["prerelease"] or not release["published_at"]:
        raise ValueError(f"{tag} must be a published stable release")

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
    for arch in MACH_CPU:
        name = archive(version, arch)
        if name not in sums or assets.get(name) != f"sha256:{sums[name]}":
            raise ValueError(f"Missing or conflicting checksum for {name}")
        result[arch] = sums[name]
    return result


def verify_archive(version, arch, digest):
    name = archive(version, arch)
    data = read_url(f"{BASE}/v{version}/{name}")
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Download checksum mismatch for {name}")

    # Inspect the files Homebrew installs without extracting or running Mac code.
    root = name.removesuffix(".tar.gz")
    tools = [f"open-360-link-{tool}" for tool in ("ctl", "gui", "server")]
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as package:
        files = {entry.name: entry for entry in package}
        for path in [*tools, "assets/orbit-lens.icns", "assets/fonts/Inter-LICENSE.txt"]:
            entry = files.get(f"{root}/{path}")
            if not entry or not entry.isfile() or not entry.size:
                raise ValueError(f"Missing or empty {path} in {name}")
            if path in tools:
                # Thin 64-bit Mach-O magic and CPU type, both little-endian.
                header = struct.pack("<II", 0xFEEDFACF, MACH_CPU[arch])
                with package.extractfile(entry) as binary:
                    if not entry.mode & 0o111 or binary.read(8) != header:
                        raise ValueError(f"Expected a {arch} executable for {path} in {name}")
    print(f"Verified {name}")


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
    if len(matches) != 2 or len(versions) != 1 or sums.keys() != MACH_CPU.keys():
        raise ValueError(f"Cannot identify the pinned macOS archives in {path}")
    return versions.pop(), sums


def update(version, directory, check=False):
    stable = directory / "open-360-link.rb"
    latest, stable_sums = current_release(stable)
    if check:
        version = latest
    if not version or not re.fullmatch(VERSION, version):
        raise ValueError("Expected a stable version such as 1.0.0")
    sums = release_checksums(version)
    pinned = directory / f"open-360-link@{version}.rb"
    previous, pinned_sums = current_release(pinned)
    if previous is not None and (previous != version or pinned_sums != sums):
        raise ValueError(f"Published archive checksums differ from {pinned}")
    if latest == version and stable_sums != sums:
        raise ValueError(f"Published archive checksums differ from {stable}")

    for arch, digest in sums.items():
        verify_archive(version, arch, digest)

    if check:
        for path in (stable, pinned):
            if not path.is_file() or path.read_text() != render(version, sums, pinned=path == pinned):
                raise ValueError(f"{path} does not match the release template for v{version}")
        return

    # A current-version retry can also apply a recipe fix with the same archive checksums.
    if previous is None or latest == version:
        pinned.write_text(render(version, sums, pinned=True))
    if latest is None or tuple(map(int, latest.split("."))) <= tuple(map(int, version.split("."))):
        stable.write_text(render(version, sums, pinned=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("version", nargs="?", help="numeric stable version, e.g. 1.0.0")
    mode.add_argument("--check", action="store_true", help="verify the current formulas without writing")
    args = parser.parse_args()
    try:
        update(args.version, Path("Formula"), check=args.check)
    except (ValueError, tarfile.TarError) as error:
        raise SystemExit(str(error)) from None
