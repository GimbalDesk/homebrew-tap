#!/usr/bin/env bash
set -e

if grep -q '^  bottle do$' "$TAP/Formula/open-360-link.rb"; then
  compatible=$(brew ruby -e 'require "formula"; puts !!Formula[ARGV.fetch(0)].bottle&.compatible_locations?' "$FORMULA")
  if [[ "$compatible" == true ]]; then
    brew install --force-bottle "$FORMULA"
    brew test "$FORMULA"
    brew uninstall "$FORMULA"
  elif [[ "$RUNNER_ARCH" == ARM64 ]]; then
    echo 'Expected a published Apple Silicon bottle for this runner.' >&2
    exit 1
  fi
fi
