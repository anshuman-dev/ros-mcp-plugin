FROM osrf/ros:jazzy-desktop

RUN apt-get update && apt-get install -y \
    python3-pip \
    python3-colcon-common-extensions \
    && rm -rf /var/lib/apt/lists/*

# mcp and lerobot are not in ROS apt — install via pip
RUN pip3 install --no-cache-dir --break-system-packages \
    "mcp>=1.0.0" \
    lerobot

WORKDIR /workspace
COPY . .

# Build the ROS 2 bridge package
RUN bash -c \
    "source /opt/ros/jazzy/setup.bash && \
     cd ros2_bridge && \
     colcon build --symlink-install"

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
CMD ["bash"]
