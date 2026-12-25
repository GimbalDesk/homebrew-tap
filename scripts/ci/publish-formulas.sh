#!/usr/bin/env bash
set -euo pipefail

recipes=(
  Formula/open-360-link.rb
  "Formula/open-360-link@${RELEASE_VERSION:?}.rb"
  Formula/open-360-link-tools.rb
  Casks/open-360-link-app.rb
)
git add -- "${recipes[@]}"
if git diff --cached --quiet; then
  git fetch --no-tags origin refs/heads/master
  git diff --exit-code FETCH_HEAD -- "${recipes[@]}"
  echo "Homebrew already has the verified recipes for v$RELEASE_VERSION."
  exit 0
fi
git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
  commit -m "Publish Open 360 Link $RELEASE_VERSION"
# If master advanced during validation, a fresh dispatch will check the new revision.
git push origin HEAD:refs/heads/master
