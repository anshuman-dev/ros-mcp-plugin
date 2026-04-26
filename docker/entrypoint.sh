#!/bin/bash
set -e
source /opt/ros/jazzy/setup.bash
if [ -f /workspace/ros2_bridge/install/setup.bash ]; then
    source /workspace/ros2_bridge/install/setup.bash
fi
exec "$@"
