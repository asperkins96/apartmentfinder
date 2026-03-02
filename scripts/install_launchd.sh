#!/usr/bin/env zsh
set -euo pipefail

PROJECT_DIR="${1:-$(cd "$(dirname "$0")/.." && pwd)}"
INTERVAL_SECONDS="${2:-300}"
LABEL="com.andrew.apartmentfinder"
PLIST_PATH="$HOME/Library/LaunchAgents/$LABEL.plist"
PYTHON_BIN="$PROJECT_DIR/.venv/bin/python"

if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="$(command -v python3)"
fi

mkdir -p "$HOME/Library/LaunchAgents"
mkdir -p "$PROJECT_DIR/data"

cat > "$PLIST_PATH" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
  <dict>
    <key>Label</key>
    <string>$LABEL</string>

    <key>ProgramArguments</key>
    <array>
      <string>/bin/zsh</string>
      <string>-lc</string>
      <string>cd '$PROJECT_DIR' && '$PYTHON_BIN' -m apartmentfinder.cli run-all --pull-imap >> '$PROJECT_DIR/data/daemon.log' 2>&1</string>
    </array>

    <key>WorkingDirectory</key>
    <string>$PROJECT_DIR</string>

    <key>RunAtLoad</key>
    <true/>

    <key>StartInterval</key>
    <integer>$INTERVAL_SECONDS</integer>

    <key>StandardOutPath</key>
    <string>$PROJECT_DIR/data/launchd.out.log</string>

    <key>StandardErrorPath</key>
    <string>$PROJECT_DIR/data/launchd.err.log</string>
  </dict>
</plist>
PLIST

if launchctl list | grep -q "$LABEL"; then
  launchctl unload "$PLIST_PATH" || true
fi

launchctl load "$PLIST_PATH"

echo "Installed and loaded $LABEL"
echo "plist: $PLIST_PATH"
echo "interval: ${INTERVAL_SECONDS}s"
