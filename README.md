# GimbalDesk Homebrew tap

macOS packages for [Open 360 Link](https://github.com/GimbalDesk/open-360-link), an offline desktop controller for Insta360 Link webcams.

## Install and launch

Use an up-to-date version of [Homebrew](https://brew.sh/).

```sh
brew install gimbaldesk/tap/open-360-link
open "$(brew --prefix gimbaldesk/tap/open-360-link)/Open 360 Link.app"
```

Allow Camera access for live preview. Once installed, the controller works offline. Intel Macs may need to build the app and its dependencies from source.

## Install the development version

To build the latest changes on `master`, install with `--HEAD`. If you already have the stable version installed, run `brew uninstall gimbaldesk/tap/open-360-link` first.

```sh
brew install --HEAD gimbaldesk/tap/open-360-link
```
