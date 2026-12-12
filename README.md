# GimbalDesk Homebrew tap

Install the prebuilt Open 360 Link app, CLI, and server on Apple Silicon or Intel Macs.

```sh
brew install gimbaldesk/tap/open-360-link
open "$(brew --prefix gimbaldesk/tap/open-360-link)/Open 360 Link.app"
```

To upgrade, run `brew upgrade gimbaldesk/tap/open-360-link`. To keep a particular release alongside the latest, use its versioned formula, for example `brew install gimbaldesk/tap/open-360-link@1.0.0`. Use that formula name in the launch command to open the pinned app.

Allow Camera access for preview and Microphone access if you want to record sound. In **App settings → General**, select an audio input or turn the microphone off. Apple Silicon installations include FFmpeg for MP4 recording. On Intel, install FFmpeg separately for recording with `brew install ffmpeg`. Homebrew may need to compile it on your macOS version.

For a standalone installation, download the disk image for your Mac from [controller releases](https://github.com/GimbalDesk/open-360-link/releases), then drag **Open 360 Link** into **Applications**.
