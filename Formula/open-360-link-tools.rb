class Open360LinkTools < Formula
  desc "Command-line controller and local server for Insta360 Link webcams"
  homepage "https://github.com/GimbalDesk/open-360-link"
  license any_of: ["MIT", "Apache-2.0"]

  depends_on :macos
  conflicts_with "gimbaldesk/tap/open-360-link", because: "both install the CLI and server"

  on_macos do
    on_arm do
      url "https://github.com/GimbalDesk/open-360-link/releases/download/v1.5.0/open-360-link-v1.5.0-macos-arm64.tar.gz"
      sha256 "5ca4cb24404da890563099b99e03f41e021f3559eb8cabd5daafbf55ce96dd70"
    end
    on_intel do
      url "https://github.com/GimbalDesk/open-360-link/releases/download/v1.5.0/open-360-link-v1.5.0-macos-x86_64.tar.gz"
      sha256 "858ebc3f6e61ebab2db5298eee0259606a93d1ac14227e7cf0325c766eb3663c"
    end
  end

  def install
    bin.install "open-360-link-ctl", "open-360-link-server"
  end

  test do
    assert_equal "open-360-link-ctl #{version}", shell_output("#{bin}/open-360-link-ctl --version").strip
    assert_equal "open-360-link-server #{version}", shell_output("#{bin}/open-360-link-server --version").strip
    assert_equal 100, JSON.parse(shell_output("#{bin}/open-360-link-ctl --mock link --json ptz get")).fetch("zoom")
  end
end
