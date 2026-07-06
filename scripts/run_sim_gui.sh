#!/usr/bin/env bash
set -euo pipefail

source /opt/ros/humble/setup.bash
source /workspace/ros2_ws/install/setup.bash
export TURTLEBOT3_MODEL=burger

ros2 launch my_robot_bringup my_robot.launch.py gui:=true
