#!/usr/bin/env bash
set -euo pipefail

[[ "$(uname -m)" == "${EXPECTED_ARCH:?}" ]]
tap=gimbaldesk/tap
latest=$tap/open-360-link
# Install from the exact recipes in the artifact, including unpublished PR changes.
brew tap-new --no-git "$tap"
cp Formula/*.rb "$(brew --repository "$tap")/Formula/"
brew trust --tap "$tap"
export HOMEBREW_NO_AUTO_UPDATE=1

version=${RELEASE_VERSION:-}
if [[ -z "$version" ]]; then
  version=$(brew info --json=v2 "$latest" | jq -er '.formulae[0].versions.stable')
fi

{
  printf '%s\n' "$latest" "$latest@$version"
  if [[ -z "${RELEASE_VERSION:-}" ]]; then
    # Exercise edits to older pins, too. Unchanged historical releases need no reinstall.
    git diff --name-only --diff-filter=AM HEAD^ HEAD -- 'Formula/open-360-link@*.rb' |
      sed -e 's|^Formula/|gimbaldesk/tap/|' -e 's|\.rb$||'
  fi
} | sort -u | while IFS= read -r formula; do
  brew install "$formula"
  prefix=$(brew --prefix "$formula")
  for tool in gui ctl server; do
    lipo "$prefix/bin/open-360-link-$tool" -verify_arch "$EXPECTED_ARCH"
  done
  brew test "$formula"
done
