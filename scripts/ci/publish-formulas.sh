#!/usr/bin/env bash
set -euo pipefail

formulas=(Formula/open-360-link.rb "Formula/open-360-link@${RELEASE_VERSION:?}.rb")
git add -- "${formulas[@]}"
if git diff --cached --quiet; then
  git fetch --no-tags origin refs/heads/master
  git diff --exit-code FETCH_HEAD -- "${formulas[@]}"
  echo "Homebrew already has the tested formulas for v$RELEASE_VERSION."
  exit 0
fi
git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
  commit -m "Publish Open 360 Link $RELEASE_VERSION"
# If a maintainer updated master while the native tests ran, a fresh dispatch will test that revision.
git push origin HEAD:refs/heads/master
