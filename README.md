# GimbalDesk Homebrew tap

## Install the Mac app

```sh
brew install --cask gimbaldesk/tap/open-360-link-app
open "/Applications/Open 360 Link.app"
```

The cask installs the desktop app for Apple Silicon or Intel in **Applications**. For a per-user install, add `--appdir="$HOME/Applications"` to the install command and open the app there. Confirm Homebrew’s trust prompt for the named cask. If you already have the app from a DMG, keep updating that copy or move it aside before switching. Homebrew checks the destination for an existing app.

**If macOS says “Open 360 Link” Not Opened** because Apple could not verify the app, click **Done**. The cask installs the same app as the DMG, which hasn’t been notarized by Apple.

If you trust this copy, go to **System Settings → Privacy & Security → Security**. Click **Open Anyway** next to **Open 360 Link**, then **Open Anyway** (or **Open**) again. Authenticate if asked. [See the three prompts](https://github.com/GimbalDesk/open-360-link/blob/master/docs/macos-first-launch.md) · [Apple’s security guide](https://support.apple.com/en-us/102445)

Allow Camera access for live preview and Microphone access to record sound. Preview, camera controls and screenshots work without FFmpeg. For MP4 recording, run `brew install ffmpeg` if needed.

Use **App settings → About** to check for updates. On macOS 12 or later the cask uses the same signed Sparkle updates as the DMG. Daily checks and installation on quit are separate options. Homebrew normally skips self-updating casks during a general upgrade. To explicitly upgrade this cask through Homebrew, use `brew upgrade --cask --greedy gimbaldesk/tap/open-360-link-app`.

## Switch from the original formula

The original `gimbaldesk/tap/open-360-link` formula installs the GUI, CLI and server in Homebrew’s Cellar. You can stay on that formula and use **Update via Homebrew**. To move to Applications with a single desktop copy, follow these steps.

1. Quit Open 360 Link. If you already have a copy in Applications, check its version first. Avoid overwriting it or using `--force`.
2. Run the cask install command above. Open the copy in Applications and verify its version in **App settings → About**. If the install or launch fails, your original formula remains available.
3. If Homebrew installed FFmpeg as a dependency and you want to keep recording, run `brew tab --installed-on-request ffmpeg` before removing the old formula. This keeps Homebrew from automatically removing FFmpeg.
4. Once the new app works, quit it and run `brew uninstall --formula gimbaldesk/tap/open-360-link`. This removes the old GUI, CLI and server. Leave any intentionally pinned or versioned copies alone.
5. If you use the CLI or server, run `brew install gimbaldesk/tap/open-360-link-tools`. This installs only `open-360-link-ctl` and `open-360-link-server`. The original formula provides the same commands, so choose one.
6. Reopen the app from Applications. Review update preferences for this installation and replace any Dock shortcut pointing to the old copy.

## Keep the original formula

```sh
brew install gimbaldesk/tap/open-360-link
open "$(brew --prefix gimbaldesk/tap/open-360-link)/Open 360 Link.app"
```

For an existing formula installation, use `brew upgrade gimbaldesk/tap/open-360-link`. To keep a particular release alongside the latest, use a versioned formula such as `brew install gimbaldesk/tap/open-360-link@1.4.0` and substitute that formula name in the launch command. Versioned installs stay on the selected release.
