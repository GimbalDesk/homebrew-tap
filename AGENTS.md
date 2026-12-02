# Tap maintenance

- Keep the README focused on installing and launching the app.
- After the first GimbalDesk release, pin its tagged source archive with `url` and `sha256` to enable stable bottles.
- When updating the stable version or formula revision, update the source checksum if the source changes and remove the old `bottle do` block. The [macOS workflow](.github/workflows/macos.yml) builds the bottles and prepares a separate checksum branch.
