class Open360LinkTools < Formula
  desc "Command-line controller and local server for Insta360 Link webcams"
  homepage "https://github.com/GimbalDesk/open-360-link"
  license any_of: ["MIT", "Apache-2.0"]

  depends_on :macos
  conflicts_with "gimbaldesk/tap/open-360-link", because: "both install the CLI and server"

  on_macos do
    on_arm do
      url "https://github.com/GimbalDesk/open-360-link/releases/download/v1.4.1/open-360-link-v1.4.1-macos-arm64.tar.gz"
      sha256 "8bfab28c4010dc972a0879ca1f3a93858e43895e66076fe7668bfaea7c7d02dc"
    end
    on_intel do
      url "https://github.com/GimbalDesk/open-360-link/releases/download/v1.4.1/open-360-link-v1.4.1-macos-x86_64.tar.gz"
      sha256 "aae70defff92aa160496bfd324fd98f94429df849222345c8ef6965c7b83084f"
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
