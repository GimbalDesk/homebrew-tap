"""Stage a published controller release in a disposable tap checkout for bottle CI."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
from urllib.request import urlopen


CONTROLLER = "GimbalDesk/open-360-link"
RECIPE = Path("Formula/open-360-link.rb")


def github(resource):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{CONTROLLER}/{resource}"]))


def stage_formula(recipe, version, url, checksum):
    # Strip only top-level stable metadata. HEAD and the install/test code are shared.
    previous = re.search(r'^  version "([^"]+)"$', recipe, re.MULTILINE)
    if not previous and re.search(r"^  url ", recipe, re.MULTILINE):
        previous = re.search(r'^  url "[^"]*/v(\d+\.\d+\.\d+)\.tar\.gz"$', recipe, re.MULTILINE)
        if not previous:
            raise ValueError("Cannot determine the current stable formula version")
    if previous and tuple(map(int, previous[1].split("."))) >= tuple(map(int, version.split("."))):
        raise ValueError(f"The tap already has version {previous[1]} or newer than {version}")
    recipe = re.sub(r"^  (?:url|sha256|version|revision) [^\n]*\n", "", recipe, flags=re.MULTILINE)
    recipe = re.sub(r"^  bottle do\n.*?^  end\n\n?", "", recipe, flags=re.MULTILINE | re.DOTALL)
    if recipe.count("\n  license ") != 1:
        raise ValueError("Expected a single formula license stanza")
    return recipe.replace("\n  license ", f'\n  url "{url}"\n  version "{version}"\n  sha256 "{checksum}"\n  license ')


def main():
    version = os.environ["RELEASE_VERSION"]
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise SystemExit("Expected a stable version such as 1.0.0")
    tag = f"v{version}"
    branch = f"bottles/open-360-link-{tag}"
    lookup = subprocess.run(["git", "ls-remote", "--exit-code", "origin", f"refs/heads/{branch}"])
    if lookup.returncode == 0:
        print(f"Review the existing branch {branch} for this version.")
        return
    if lookup.returncode != 2:
        raise SystemExit(lookup.returncode)

    release = github(f"releases/tags/{tag}")
    if release["tag_name"] != tag or release["draft"] or release["prerelease"] or not release["published_at"]:
        raise SystemExit(f"{tag} must be a published stable {CONTROLLER} release")
    commit = github(f"commits/{tag}")["sha"]
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise SystemExit("Invalid controller commit")
    url = f"https://github.com/{CONTROLLER}/archive/{commit}.tar.gz"
    with tempfile.TemporaryFile() as archive:
        with urlopen(url, timeout=60) as source:
            shutil.copyfileobj(source, archive)
        archive.seek(0)
        checksum = hashlib.file_digest(archive, "sha256").hexdigest()
        archive.seek(0)
        with tarfile.open(fileobj=archive, mode="r:gz") as src:
            manifest = src.extractfile(f"open-360-link-{commit}/Cargo.toml")
            if tomllib.load(manifest)["workspace"]["package"]["version"] != version:
                raise SystemExit(f"Workspace version differs from {tag}")
    RECIPE.write_text(stage_formula(RECIPE.read_text(), version, url, checksum))
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("prepared=true", file=output)
    print(f"Staged {tag} at {commit}, source SHA-256 {checksum}")


if __name__ == "__main__":
    main()
