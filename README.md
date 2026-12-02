# GimbalDesk Homebrew tap

macOS packages for [Open 360 Link](https://github.com/GimbalDesk/open-360-link), an offline desktop controller for Insta360 Link webcams.

```sh
brew install gimbaldesk/tap/open-360-link
open "$(brew --prefix gimbaldesk/tap/open-360-link)/Open 360 Link.app"
```

Use current Homebrew (tested with 7.0.18). The package includes the GUI, CLI and server. Homebrew supplies FFmpeg for the live camera view. Open the app once and keep it in the Dock for subsequent launches. Allow Camera access when macOS asks. Installation needs internet access. Normal USB control and live video work offline.

The stable formula follows tagged releases. To try GimbalDesk features after they merge into `master`, uninstall the existing stable formula if present, then run `brew install --HEAD gimbaldesk/tap/open-360-link`. HEAD builds compile locally.

### Publishing a stable build

Update the source URL and checksum in a PR to `master`. Remove the old `bottle do` block when changing the version or revision. CI builds the app on Apple Silicon and Intel, then installs and tests each resulting bottle without a webcam. After merge the workflow publishes the binaries as GitHub Release assets and prepares a checksum branch. Open its compare link from the workflow summary and merge that PR to enable prebuilt downloads. Until a compatible bottle is available, Homebrew builds the pinned source locally.
