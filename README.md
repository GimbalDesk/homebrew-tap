# GimbalDesk Homebrew tap

macOS packages for [Open 360 Link](https://github.com/GimbalDesk/open-360-link), an offline desktop controller for Insta360 Link webcams.

## Install and launch

Use an up-to-date version of [Homebrew](https://brew.sh/). Until the first GimbalDesk release, Homebrew builds the app from `master`.

```sh
brew install --HEAD gimbaldesk/tap/open-360-link
open "$(brew --prefix gimbaldesk/tap/open-360-link)/Open 360 Link.app"
```

Allow Camera access for live preview. Once installed, the controller works offline. Intel Macs may also need to compile Homebrew dependencies from source.
