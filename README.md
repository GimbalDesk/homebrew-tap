# GimbalDesk Homebrew tap

macOS packages for [Open 360 Link](https://github.com/GimbalDesk/open-360-link), an offline desktop controller for Insta360 Link webcams.

## Install and launch

The first stable Homebrew package is pending. Until then, download a preview disk image from the [controller's macOS build artifacts](https://github.com/GimbalDesk/open-360-link/actions/workflows/test.yaml). Select a successful packaging run for your revision and the artifact for your Mac.

Once the first stable bottle is published for your Mac, install the app, CLI, and server with [Homebrew](https://brew.sh/).

```sh
brew install gimbaldesk/tap/open-360-link
open "$(brew --prefix gimbaldesk/tap/open-360-link)/Open 360 Link.app"
```

Homebrew downloads the prebuilt package on compatible macOS versions and architectures and installs FFmpeg for recording. Check the [published bottles](https://github.com/GimbalDesk/homebrew-tap/releases) for platform availability. Allow Camera access when you first open the preview.
