#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DOCKER="${DOCKER:-docker}"

if ! "$DOCKER" info >/dev/null 2>&1; then
  echo "docker not running"
  exit 1
fi

cd "$ROOT"

if ! "$DOCKER" compose ps --status running 2>/dev/null | grep -q turtlebot-rl; then
  "$DOCKER" compose up -d --build
  for _ in $(seq 1 60); do
    if "$DOCKER" compose exec -T ros2 test -f /workspace/ros2_ws/install/setup.bash 2>/dev/null; then
      break
    fi
    sleep 5
  done
fi

"$DOCKER" compose exec ros2 bash -lc "
  source /opt/ros/humble/setup.bash
  source /workspace/ros2_ws/install/setup.bash
  export TURTLEBOT3_MODEL=burger
  exec bash
"
