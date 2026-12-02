class Open360Link < Formula
  desc "Offline desktop controller for Insta360 Link webcams"
  homepage "https://github.com/GimbalDesk/open-360-link"
  url "https://github.com/lucasoskorep/open-360-link/archive/refs/tags/v0.1.5.tar.gz"
  sha256 "ab18fb93eee93d37fb1f206364964aaa0ef2bd07fd18cead1f3ab42a4c63ea6b"
  license any_of: ["MIT", "Apache-2.0"]
  head "https://github.com/GimbalDesk/open-360-link.git", branch: "master"

  depends_on "rust" => :build
  depends_on "ffmpeg"
  depends_on :macos

  # Finder does not inherit the Homebrew shell environment.
  patch :DATA

  def fetch
    system "cargo", "fetch", *std_cargo_fetch_args
  end

  def install
    # Upstream stamps tagged releases from a workspace version of 0.0.0.
    if build.stable?
      inreplace "Cargo.toml", 'version = "0.0.0"', "version = \"#{version}\""
      inreplace "Cargo.lock", /^(name = "open-360-link-(?:cli|gui|protocol|server)"\n)version = "0\.0\.0"$/,
                              "\\1version = \"#{version}\""
    end
    %w[cli gui server].each do |crate|
      system "cargo", "install", *std_cargo_args(path: "crates/open-360-link-#{crate}"), "--no-track"
    end

    contents = prefix/"Open 360 Link.app/Contents"
    bundle_version = build.head? ? "0.0.0" : version.to_s
    (contents/"MacOS").install bin/"open-360-link-gui"
    bin.install_symlink contents/"MacOS/open-360-link-gui"
    (contents/"Resources").mkpath
    (contents/"Resources/ffmpeg-path").write "#{formula_opt_bin("ffmpeg")}/ffmpeg\n"
    (contents/"Info.plist").write <<~PLIST
      <?xml version="1.0" encoding="UTF-8"?>
      <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
      <plist version="1.0"><dict>
        <key>CFBundleExecutable</key><string>open-360-link-gui</string>
        <key>CFBundleIdentifier</key><string>org.gimbaldesk.open-360-link</string>
        <key>CFBundleName</key><string>Open 360 Link</string>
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
    system "/usr/bin/plutil", "-lint", app/"Contents/Info.plist"
    system "/usr/bin/codesign", "--verify", "--strict", app
    assert_path_exists app/"Contents/MacOS/open-360-link-gui"
    ffmpeg = (app/"Contents/Resources/ffmpeg-path").read.chomp
    assert_equal (formula_opt_bin("ffmpeg")/"ffmpeg").to_s, ffmpeg
    system ffmpeg, "-version"
    assert_match version.to_s, shell_output("#{bin}/open-360-link-ctl --version") if build.stable?
    assert_equal 100, JSON.parse(shell_output("#{bin}/open-360-link-ctl --mock link --json ptz get")).fetch("zoom")
  end
end

__END__
--- a/crates/open-360-link-gui/src/video_engine.rs
+++ b/crates/open-360-link-gui/src/video_engine.rs
@@ -10,6 +10,17 @@
 use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
 use std::sync::{Arc, Mutex};
 use std::time::{Instant, SystemTime, UNIX_EPOCH};
+
+// The Homebrew app stores its dependency path in a relocatable bundle resource.
+fn ffmpeg_command() -> Command {
+    let packaged = std::env::current_exe()
+        .and_then(std::fs::canonicalize)
+        .and_then(|exe| std::fs::read_to_string(exe.with_file_name("../Resources/ffmpeg-path")));
+    match packaged {
+        Ok(path) => Command::new(path.trim_end()),
+        Err(_) => Command::new("ffmpeg"),
+    }
+}

 #[derive(Clone, Copy, Debug)]
 struct RgbFloat {
@@ -176,7 +187,7 @@

         #[cfg(target_os = "macos")]
         {
-            if let Ok(output) = Command::new("ffmpeg")
+            if let Ok(output) = ffmpeg_command()
                 .args(["-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""])
                 .output()
             {
@@ -238,7 +249,7 @@

         #[cfg(target_os = "windows")]
         {
-            if let Ok(output) = Command::new("ffmpeg")
+            if let Ok(output) = ffmpeg_command()
                 .args(["-hide_banner", "-f", "dshow", "-list_devices", "true", "-i", "dummy"])
                 .output()
             {
@@ -316,7 +327,7 @@
                         break;
                     }
                 }
-                let mut cmd = Command::new("ffmpeg");
+                let mut cmd = ffmpeg_command();

                 #[cfg(target_os = "macos")]
                 {
@@ -1136,7 +1147,7 @@
         let size_arg = format!("{w}x{h}");
         let fps_arg = fps.to_string();

-        let mut cmd = Command::new("ffmpeg");
+        let mut cmd = ffmpeg_command();
         cmd.args([
             "-y",
             "-hide_banner",
