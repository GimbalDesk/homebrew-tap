#!/usr/bin/env bash
set -e

brew install ffmpeg
brew install --build-bottle "$FORMULA"
brew postinstall "$FORMULA"
brew test "$FORMULA"
brew bottle --json --no-rebuild "$FORMULA"
