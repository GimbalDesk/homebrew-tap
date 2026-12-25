#!/usr/bin/env bash
set -euo pipefail

[[ "$(uname -m)" == "${EXPECTED_ARCH:?}" ]]
tap=gimbaldesk/tap
latest=$tap/open-360-link
# Install from the exact recipes in the artifact, including unpublished PR changes.
brew tap-new --no-git "$tap"
repo=$(brew --repository "$tap")
mkdir -p "$repo/Casks"
cp Formula/*.rb "$repo/Formula/"
cp Casks/*.rb "$repo/Casks/"
brew trust --tap "$tap"
export HOMEBREW_NO_AUTO_UPDATE=1

version=${RELEASE_VERSION:-}
if [[ -z "$version" ]]; then
  version=$(brew info --json=v2 "$latest" | jq -er '.formulae[0].versions.stable')
fi

check_formula() {
  local formula=$1 prefix
  brew info --json=v2 --formula "$formula" | jq -e '.formulae[0].dependencies == []' >/dev/null
  brew install "$formula"
  prefix=$(brew --prefix "$formula")
  for tool in gui ctl server; do
    lipo "$prefix/bin/open-360-link-$tool" -verify_arch "$EXPECTED_ARCH"
  done
  brew test "$formula"
}

{
  printf '%s\n' "$latest" "$latest@$version"
  if [[ -z "${RELEASE_VERSION:-}" ]]; then
    # Exercise edits to older pins, too. Unchanged historical releases need no reinstall.
    git diff --name-only --diff-filter=AM HEAD^ HEAD -- 'Formula/open-360-link@*.rb' |
      sed -e 's|^Formula/|gimbaldesk/tap/|' -e 's|\.rb$||'
  fi
} | sort -u | while IFS= read -r formula; do
  # Homebrew may read stdin while installing. Keep it away from the recipe list.
  check_formula "$formula" </dev/null
done

# Follow the documented migration. Verify the app before removing the old formula.
appdir=$(mktemp -d)
app="$appdir/Open 360 Link.app"
desktop="$tap/open-360-link-app"
brew install --cask --appdir="$appdir" "$desktop"
test -d "$app"
test ! -L "$app"
stable=$(brew info --json=v2 --formula "$latest" | jq -er '.formulae[0].versions.stable')
test "$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")" = "$stable"
test "$(cat "$app/Contents/Resources/install-source")" = standalone
test -x "$app/Contents/Helpers/Open360Update"
codesign --verify --deep --strict "$app"
lipo "$app/Contents/MacOS/open-360-link-gui" -verify_arch "$EXPECTED_ARCH"
brew uninstall --formula "$latest"
brew install --formula "$tap/open-360-link-tools"
brew test "$tap/open-360-link-tools"
test -d "$app"
brew uninstall --cask "$desktop"
test ! -e "$app"
brew test "$tap/open-360-link-tools"
