#!/usr/bin/env bash
set -e

brew trust --formula "$FORMULA"
stable=$(brew ruby -e 'require "formula"; puts !!Formula[ARGV.fetch(0)].stable' "$FORMULA")
echo "stable=$stable" >> "$GITHUB_OUTPUT"
