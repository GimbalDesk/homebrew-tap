# Tap maintenance

- Keep the README focused on installing and launching the app.
- After a stable GimbalDesk release, run the [macOS GUI bottles workflow](.github/workflows/macos.yaml) on `master` with its numeric `version` (e.g. `1.0.0`). Review the generated `bottles/open-360-link-v<version>` branch. Its formula introduces the release source and tested bottle checksums together. The checksum review tests the normal Homebrew install and checks its bottle receipt.
- To rebuild the same release after a formula change, increment its formula revision and remove the old `bottle do` block. The workflow prepares replacement bottle checksums.
- Name YAML files with the `.yaml` extension. Write each item in a nonempty YAML sequence on its own `- item` line, including single-item sequences. Use `[]` for empty sequences.
- Keep multiline shell and Python scripts in standalone files under `scripts/ci/`. Invoke them from single-line workflow steps.
