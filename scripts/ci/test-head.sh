#!/usr/bin/env bash
set -e

brew install --HEAD "$FORMULA"
brew test --HEAD "$FORMULA"
