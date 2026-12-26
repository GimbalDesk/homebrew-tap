cask "open-360-link-app" do
  arch arm: "arm64", intel: "x86_64"

  version "1.5.0"
  sha256 arm:   "a8a2cda97567dc64ce8f23b56bdd01671115cc489bf318387caa961ad334a4d0",
         intel: "aee91dedf5e0e21d0a89606b1df4780782aa307c07ff5100d4f94634a4945360"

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
