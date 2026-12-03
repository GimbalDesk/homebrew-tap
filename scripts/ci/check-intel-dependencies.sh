#!/usr/bin/env bash
set -e

if [[ "$RUNNER_ARCH" == X64 ]]; then
  missing=$(brew ruby -e '
    require "formula"
    pending = %w[rust ffmpeg].map { |name| Formula[name] }
    seen = Set.new
    until pending.empty?
      formula = pending.shift
      next unless seen.add?(formula.full_name)
      if formula.latest_version_installed? || (formula.pour_bottle? && formula.bottle&.compatible_locations?)
        pending.concat(formula.runtime_formula_dependencies(undeclared: false))
      else
        puts formula.full_name
      end
    end
  ')
  if [[ -n "$missing" ]]; then
    printf 'Intel build skipped because Homebrew would build %s from source.\n' "${missing//$'\n'/, }" | tee -a "$GITHUB_STEP_SUMMARY"
    echo 'build=false' >> "$GITHUB_OUTPUT"
    exit 0
  fi
fi
echo 'build=true' >> "$GITHUB_OUTPUT"
