class Open360Link < Formula
  desc "Offline desktop controller for Insta360 Link webcams"
  homepage "https://github.com/GimbalDesk/open-360-link"
  license any_of: ["MIT", "Apache-2.0"]
  head "https://github.com/GimbalDesk/open-360-link.git", branch: "master"

  depends_on "rust" => :build
  depends_on "ffmpeg"
  depends_on :macos

  def fetch
    system "cargo", "fetch", *std_cargo_fetch_args
  end

  def install
    %w[cli gui server].each do |crate|
      system "cargo", "install", *std_cargo_args(path: "crates/open-360-link-#{crate}"), "--no-track"
    end

    contents = prefix/"Open 360 Link.app/Contents"
    resources = contents/"Resources"
    bundle_version = build.head? ? "0.0.0" : version.to_s
    (contents/"MacOS").install bin/"open-360-link-gui"
    bin.install_symlink contents/"MacOS/open-360-link-gui"
    resources.mkpath
    (resources/"ffmpeg-path").write "#{formula_opt_bin("ffmpeg")}/ffmpeg\n"
    # Older controller revisions can still be built without the new icon resource.
    icon = buildpath/"assets/orbit-lens.icns"
    if icon.file?
      resources.install icon
      icon_entry = "<key>CFBundleIconFile</key><string>#{icon.basename}</string>"
    end
    (contents/"Info.plist").write <<~PLIST
      <?xml version="1.0" encoding="UTF-8"?>
      <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
      <plist version="1.0"><dict>
        <key>CFBundleExecutable</key><string>open-360-link-gui</string>
        <key>CFBundleIdentifier</key><string>org.gimbaldesk.open-360-link</string>
        <key>CFBundleName</key><string>Open 360 Link</string>
        #{icon_entry}
        <key>CFBundlePackageType</key><string>APPL</string>
        <key>CFBundleShortVersionString</key><string>#{bundle_version}</string>
        <key>CFBundleVersion</key><string>#{bundle_version}</string>
        <key>NSCameraUsageDescription</key><string>Show live video from your selected webcam.</string>
        <key>NSHighResolutionCapable</key><true/>
      </dict></plist>
    PLIST
  end

  post_install_steps do
    # Sign the finished bundle after Homebrew has relocated its files.
    run "/usr/bin/codesign", args: ["--force", "--sign", "-", "{{prefix}}/Open 360 Link.app"]
  end

  def caveats
    <<~EOS
      Launch the controller with:
        open "#{opt_prefix}/Open 360 Link.app"
      You can also drag this app to the Dock.
    EOS
  end

  test do
    app = prefix/"Open 360 Link.app"
    plist = app/"Contents/Info.plist"
    system "/usr/bin/plutil", "-lint", plist
    system "/usr/bin/codesign", "--verify", "--strict", app
    assert_path_exists app/"Contents/MacOS/open-360-link-gui"
    if (app/"Contents/Resources/orbit-lens.icns").file?
      assert_equal "orbit-lens.icns",
                   shell_output("/usr/bin/plutil -extract CFBundleIconFile raw #{plist.to_s.shellescape}").strip
    end
    ffmpeg = (app/"Contents/Resources/ffmpeg-path").read.chomp
    assert_equal (formula_opt_bin("ffmpeg")/"ffmpeg").to_s, ffmpeg
    system ffmpeg, "-version"
    assert_match version.to_s, shell_output("#{bin}/open-360-link-ctl --version") if build.stable?
    assert_equal 100, JSON.parse(shell_output("#{bin}/open-360-link-ctl --mock link --json ptz get")).fetch("zoom")
  end
end
