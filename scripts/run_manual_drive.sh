#!/usr/bin/env bash
set -euo pipefail

source /opt/ros/humble/setup.bash
source /workspace/ros2_ws/install/setup.bash

ros2 run my_robot_env manual_drive
