#!/usr/bin/env bash
set -eo pipefail

brew uninstall "$FORMULA"
brew install ./*.bottle.tar.gz
brew info --json=v2 "$FORMULA" | jq -e '.formulae[0].installed | any(.[]; .poured_from_bottle == true)'
brew test "$FORMULA"
