# Tap maintenance

- Keep the README focused on installing and launching the app.
- Publishing a stable controller release dispatches [Update Homebrew formulas](.github/workflows/macos.yaml) on tap `master`. Ubuntu checks both prebuilt Mac archives against the published checksums, verifies the executables and resources, generates the latest and versioned formulas, and checks Ruby syntax. Only the publish job has Contents write access via this tap’s `GITHUB_TOKEN`. The controller credential only needs permission to dispatch and read the workflow.
- For a backfill or retry, run **Update Homebrew formulas** on `master` with the published numeric version, for example `1.3.0`. Leave `use_macos_15` off for routine releases. Enabling it requires real Homebrew installs and tests on both macOS 15 Apple Silicon and macOS 26 Intel before publishing. Pull requests run both native installs on macOS 26. If the final push encounters another change on `master`, start a fresh dispatch.
- Keep current recipes in sync with `scripts/ci/open-360-link.rb.in`. Run `python3 scripts/ci/prepare-release.py --check` to validate the current stable and matching versioned formulas without modifying them.
- Name YAML files with the `.yaml` extension. Write each item in a nonempty YAML sequence on its own `- item` line, including single-item sequences. Use `[]` for empty sequences.
- Keep multiline shell and Python scripts in standalone files under `scripts/ci/`. Invoke them from single-line workflow steps.
