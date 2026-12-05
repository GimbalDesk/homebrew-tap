class Open360Link < Formula
  desc "Offline desktop controller for Insta360 Link webcams"
  homepage "https://github.com/GimbalDesk/open-360-link"
  license any_of: ["MIT", "Apache-2.0"]

  head do
    url "https://github.com/GimbalDesk/open-360-link.git", branch: "master"
    depends_on "rust" => :build
  end

  depends_on :macos

  on_macos do
    on_arm do
      url "https://github.com/GimbalDesk/open-360-link/releases/download/v1.0.0/open-360-link-v1.0.0-macos-arm64.tar.gz"
      sha256 "aea219c55419086d973a09605c6a8078f931ca7963d2072a6732df12e19d0aef"
      depends_on "ffmpeg"
    end
    on_intel do
      url "https://github.com/GimbalDesk/open-360-link/releases/download/v1.0.0/open-360-link-v1.0.0-macos-x86_64.tar.gz"
      sha256 "2b7ab5354744e458489124839a5b293f2f2d1f7eecee67a100420f94c3d1d713"
    end
  end

  def fetch
    system "cargo", "fetch", *std_cargo_fetch_args if build.head?
  end

  def install
    if build.head?
      %w[cli gui server].each do |crate|
        system "cargo", "install", *std_cargo_args(path: "crates/open-360-link-#{crate}"), "--no-track"
      end
    else
      bin.install "open-360-link-ctl", "open-360-link-gui", "open-360-link-server"
    end

    contents = prefix/"Open 360 Link.app/Contents"
    resources = contents/"Resources"
    bundle_version = build.head? ? "0.0.0" : version.to_s
    (contents/"MacOS").install bin/"open-360-link-gui"
    bin.install_symlink contents/"MacOS/open-360-link-gui"
    resources.mkpath
    (resources/"ffmpeg-path").write "#{formula_opt_bin("ffmpeg")}/ffmpeg\n"
    resources.install buildpath/"assets/orbit-lens.icns"
    resources.install buildpath/"assets/fonts/Inter-LICENSE.txt"
    (contents/"Info.plist").write <<~PLIST
      <?xml version="1.0" encoding="UTF-8"?>
      <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
      <plist version="1.0"><dict>
        <key>CFBundleExecutable</key><string>open-360-link-gui</string>
        <key>CFBundleIdentifier</key><string>org.gimbaldesk.open-360-link</string>
        <key>CFBundleName</key><string>Open 360 Link</string>
        <key>CFBundleIconFile</key><string>orbit-lens.icns</string>
        <key>CFBundlePackageType</key><string>APPL</string>
        <key>CFBundleShortVersionString</key><string>#{bundle_version}</string>
        <key>CFBundleVersion</key><string>#{bundle_version}</string>
        <key>NSCameraUsageDescription</key><string>Show live video from your selected webcam.</string>
        <key>NSMicrophoneUsageDescription</key><string>Include microphone audio in your video recordings.</string>
        <key>NSHighResolutionCapable</key><true/>
      </dict></plist>
    PLIST
  end

  post_install_steps do
    # Sign the finished app after it has been installed.
    run "/usr/bin/codesign", args: ["--force", "--sign", "-", "{{prefix}}/Open 360 Link.app"]
  end

  def caveats
    <<~EOS
      Launch the controller with:
        open "#{opt_prefix}/Open 360 Link.app"
      MP4 recording requires FFmpeg with libx264. On Intel, install it separately.
    EOS
  end

  test do
    app = prefix/"Open 360 Link.app"
    plist = app/"Contents/Info.plist"
    system "/usr/bin/plutil", "-lint", plist
    system "/usr/bin/codesign", "--verify", "--strict", app
    assert_path_exists app/"Contents/MacOS/open-360-link-gui"
    assert_path_exists app/"Contents/Resources/orbit-lens.icns"
    font_license = app/"Contents/Resources/Inter-LICENSE.txt"
    assert_match "SIL OPEN FONT LICENSE Version 1.1", font_license.read
    assert_equal "orbit-lens.icns",
                 shell_output("/usr/bin/plutil -extract CFBundleIconFile raw #{plist.to_s.shellescape}").strip
    system "/usr/bin/plutil", "-extract", "NSMicrophoneUsageDescription", "raw", "-o", "/dev/null", plist
    ffmpeg = (app/"Contents/Resources/ffmpeg-path").read.chomp
    assert_equal (formula_opt_bin("ffmpeg")/"ffmpeg").to_s, ffmpeg
    system ffmpeg, "-version" if Hardware::CPU.arm? || File.executable?(ffmpeg)
    if build.stable?
      assert_equal "open-360-link-ctl #{version}", shell_output("#{bin}/open-360-link-ctl --version").strip
      assert_equal "open-360-link-server #{version}", shell_output("#{bin}/open-360-link-server --version").strip
    end
    assert_equal 100, JSON.parse(shell_output("#{bin}/open-360-link-ctl --mock link --json ptz get")).fetch("zoom")
  end
end
