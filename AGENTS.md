# Tap maintenance

- Keep the README focused on installing and launching the app.
- After the first GimbalDesk release, pin its tagged source archive with `url` and `sha256` to enable stable bottles.
- When updating the stable version or formula revision, update the source checksum if the source changes and remove the old `bottle do` block. The [macOS workflow](.github/workflows/macos.yaml) builds the bottles and prepares a separate checksum branch.
- Use the `.yaml` extension and put YAML list items on separate lines. Put multi-step CI logic with conditionals or loops in scripts under `scripts/ci/`.
