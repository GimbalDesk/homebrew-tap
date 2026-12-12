# Tap maintenance

- Keep the README focused on installing and launching the app.
- Publishing a stable controller release dispatches [Update Homebrew formulas](.github/workflows/macos.yaml) on tap `master`. The workflow reads the release checksums, installs and tests the latest and versioned formulas on Apple Silicon and Intel, then pushes the tested files to `master`. It uses this tap’s `GITHUB_TOKEN` with Contents write access. The controller credential only needs permission to dispatch the workflow.
- For a backfill or retry, run **Update Homebrew formulas** on `master` with the published numeric version, for example `1.2.0`. If GitHub cannot allocate a Mac, use **Re-run failed jobs**. For persistent Apple Silicon queue delays, start a fresh dispatch with `use_macos_15` enabled. Both native installs must still pass. If the final push encounters another change on `master`, start a fresh dispatch so the formulas are prepared and tested against that change.
- Name YAML files with the `.yaml` extension. Write each item in a nonempty YAML sequence on its own `- item` line, including single-item sequences. Use `[]` for empty sequences.
- Keep multiline shell and Python scripts in standalone files under `scripts/ci/`. Invoke them from single-line workflow steps.
