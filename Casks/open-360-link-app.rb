cask "open-360-link-app" do
  arch arm: "arm64", intel: "x86_64"

  version "1.4.0"
  sha256 arm:   "966dca57b9cc15a84dcb9520052e22745df9a2b84de36186853da162dc0ca0aa",
         intel: "057ec12b7f03444a8d2fa204b0cbc5179a76712a99f0dfb93943246a274fe92b"

  url "https://github.com/GimbalDesk/open-360-link/releases/download/v#{version}/open-360-link-v#{version}-macos-#{arch}.dmg"
  name "Open 360 Link"
  desc "Desktop controller for Insta360 Link webcams"
  homepage "https://github.com/GimbalDesk/open-360-link"

  auto_updates true
  depends_on :macos

  app "Open 360 Link.app"

  caveats <<~EOS
    To record MP4 video, run `brew install ffmpeg` if needed.
    Turn on automatic updates in App settings → About.
  EOS
end
