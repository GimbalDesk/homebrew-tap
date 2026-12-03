#!/usr/bin/env bash
set -e

brew trust --formula "$FORMULA"
stable=$(brew ruby -e 'require "formula"; puts !!Formula[ARGV.fetch(0)].stable' "$FORMULA")
echo "stable=$stable" >> "$GITHUB_OUTPUT"
build_bottle=false
if [[ "$stable" == true ]] && ! grep -q '^  bottle do$' "$TAP/Formula/open-360-link.rb"; then
  build_bottle=true
fi
echo "build_bottle=$build_bottle" >> "$GITHUB_OUTPUT"
