# GimbalDesk Homebrew tap

macOS packages for [Open 360 Link](https://github.com/GimbalDesk/open-360-link), an offline desktop controller for Insta360 Link webcams.

## Install and launch

When the [published bottles](https://github.com/GimbalDesk/homebrew-tap/releases) include your Mac, Homebrew can install the prebuilt app, CLI, server, and FFmpeg for recording.

```sh
brew install gimbaldesk/tap/open-360-link
open "$(brew --prefix gimbaldesk/tap/open-360-link)/Open 360 Link.app"
```

For a standalone app, or if your Intel Mac has no compatible bottle, download a disk image from [controller releases](https://github.com/GimbalDesk/open-360-link/releases). Choose the file ending in `-macos-arm64.dmg` for Apple Silicon or `-macos-x86_64.dmg` for Intel. Open it and drag **Open 360 Link** into **Applications**. Allow Camera access when you first open the preview. For MP4 recording with the standalone app, install FFmpeg separately with `brew install ffmpeg`.

Before the first stable release, or to try a newer preview, sign in to GitHub and open a successful [macOS build](https://github.com/GimbalDesk/open-360-link/actions/workflows/test.yaml). Download the artifact for your Mac and unzip it to find the disk image.
