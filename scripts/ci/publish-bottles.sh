#!/usr/bin/env bash
set -eo pipefail

recipe=Formula/open-360-link.rb
# A merged checksum branch already advertises bottles for this recipe.
if grep -q '^  bottle do$' "$TAP/$recipe"; then exit 0; fi
branch="bottles/open-360-link-$GITHUB_RUN_ID"
if [[ -n "${RELEASE_VERSION:-}" ]]; then
  branch="bottles/open-360-link-v$RELEASE_VERSION"
fi
compare="https://github.com/$GITHUB_REPOSITORY/compare/master...$branch?expand=1"
if git -C "$TAP" ls-remote --exit-code origin "refs/heads/$branch"; then
  echo "[Review bottle checksums]($compare)" >> "$GITHUB_STEP_SUMMARY"
  exit 0
elif [[ $? -ne 2 ]]; then
  exit 1
fi
tag="bottles-$GITHUB_RUN_ID"
root_url="https://github.com/$GITHUB_REPOSITORY/releases/download/$tag"
shopt -s nullglob
metadata=(./*.bottle.json)
if (( ${#metadata[@]} == 0 )) || ! jq -es 'any(.[][]; .bottle.tags.arm64_sequoia != null)' "${metadata[@]}" >/dev/null; then
  echo 'Missing mandatory arm64_sequoia bottle metadata.' >&2
  exit 1
fi
# A retried job can reuse bottles from an earlier attempt.
for json in "${metadata[@]}"; do
  jq --arg root_url "$root_url" '.[].bottle.root_url = $root_url' "$json" > "$json.tmp"
  mv "$json.tmp" "$json"
done
brew trust --formula "$FORMULA"
brew bottle --merge --write --no-commit "${metadata[@]}"
# Homebrew's local and download filenames differ. Publish the names in its metadata.
mkdir assets
for json in "${metadata[@]}"; do
  jq -r '.[] | .bottle.tags[] | [.local_filename, .filename] | @tsv' "$json" |
    while IFS=$'\t' read -r local_file remote_file; do cp "$local_file" "assets/$remote_file"; done
done
# A retry after upload but before the branch push must point at identical published bytes.
if git -C "$TAP" ls-remote --exit-code origin "refs/tags/$tag"; then
  gh api "repos/$GITHUB_REPOSITORY/releases/tags/$tag" > published.json
  for file in assets/*; do
    digest=$(shasum -a 256 "$file" | cut -d ' ' -f 1)
    jq -e --arg name "${file##*/}" --arg digest "sha256:$digest" \
      '.draft == false and any(.assets[]; .name == $name and .digest == $digest)' published.json >/dev/null
  done
elif [[ $? -eq 2 ]]; then
  gh release create "$tag" assets/* --repo "$GITHUB_REPOSITORY" --target "$GITHUB_SHA" \
    --title "Open 360 Link macOS bottles ($GITHUB_RUN_ID)" \
    --notes "Homebrew bottles built from tap commit $GITHUB_SHA."
else
  exit 1
fi
cd "$TAP"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -- "$recipe"
git commit -m "Publish tested Open 360 Link${RELEASE_VERSION:+ $RELEASE_VERSION} bottles"
git push origin "HEAD:refs/heads/$branch"
echo "[Review bottle checksums]($compare)" >> "$GITHUB_STEP_SUMMARY"
