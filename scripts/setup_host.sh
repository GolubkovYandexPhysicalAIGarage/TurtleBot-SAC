#!/usr/bin/env bash
set -euo pipefail

if [ ! -d /opt/X11 ]; then
  echo "xquartz not found"
  exit 1
fi

defaults write org.xquartz.X11 nolisten_tcp -bool false
defaults write org.xquartz.X11 enable_iglx -bool true

open -a XQuartz 2>/dev/null || open /Applications/Utilities/XQuartz.app 2>/dev/null || true
sleep 3

/opt/X11/bin/xhost + 2>/dev/null || xhost +

if ! docker info >/dev/null 2>&1; then
  open -a Docker
fi
