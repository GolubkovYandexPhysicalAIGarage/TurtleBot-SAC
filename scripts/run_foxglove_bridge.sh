#!/usr/bin/env bash
set -euo pipefail

source /opt/ros/humble/setup.bash
source /workspace/ros2_ws/install/setup.bash 2>/dev/null || true

export ROS_DOMAIN_ID=0

ros2 launch rosbridge_server rosbridge_websocket_launch.xml use_sim_time:=true
