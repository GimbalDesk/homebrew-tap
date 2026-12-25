class Open360LinkTools < Formula
  desc "Command-line controller and local server for Insta360 Link webcams"
  homepage "https://github.com/GimbalDesk/open-360-link"
  license any_of: ["MIT", "Apache-2.0"]

  depends_on :macos
  conflicts_with "gimbaldesk/tap/open-360-link", because: "both install the CLI and server"

  on_macos do
    on_arm do
      url "https://github.com/GimbalDesk/open-360-link/releases/download/v1.4.0/open-360-link-v1.4.0-macos-arm64.tar.gz"
      sha256 "9e2ee3cbefa5951d110db7cc3b5ed46ad3bbe2828b56e2e1c6b17e9c89851590"
    end
    on_intel do
      url "https://github.com/GimbalDesk/open-360-link/releases/download/v1.4.0/open-360-link-v1.4.0-macos-x86_64.tar.gz"
      sha256 "458ecff091adc06c64fc6674a7706a74b97d628507703cb8c54cbf8e4d5f60fd"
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
