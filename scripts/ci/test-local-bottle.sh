#!/usr/bin/env bash
set -e

brew uninstall "$FORMULA"
brew install ./*.bottle.tar.gz
brew test "$FORMULA"
