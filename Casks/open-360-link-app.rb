cask "open-360-link-app" do
  arch arm: "arm64", intel: "x86_64"

  version "1.4.1"
  sha256 arm:   "c4d938a26b70f9b816df351773836b7c22043918904e45f26d63f81d555c4656",
         intel: "d40149ffa03eccf0b1bf4e9c658fe961e9b0aaad3767b02382f5cd1b00f419e2"

  url "https://github.com/GimbalDesk/open-360-link/releases/download/v#{version}/open-360-link-v#{version}-macos-#{arch}.dmg"
  name "Open 360 Link"
  desc "Desktop controller for Insta360 Link webcams"
  homepage "https://github.com/GimbalDesk/open-360-link"

  auto_updates true
  depends_on :macos

  app "Open 360 Link.app"

  caveats <<~EOS
    If Apple cannot verify Open 360 Link on first launch, click Done.
    For a trusted copy, go to System Settings → Privacy & Security → Open Anyway.
    https://github.com/GimbalDesk/open-360-link/blob/master/docs/macos-first-launch.md

    To record MP4 video, run `brew install ffmpeg` if needed.
    Turn on automatic updates in App settings → About.
  EOS
end
