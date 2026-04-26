import json
from typing import Literal

from mcp.server.fastmcp import FastMCP

from .tools import (
    init_ros2, shutdown_ros2,
    tool_get_joint_states, tool_move_to_pose, tool_move_joint,
    tool_home, tool_open_gripper, tool_close_gripper,
)

mcp = FastMCP(
    "so101-mcp",
    description=(
        "Control the SO-101 robotic arm via ROS 2. "
        "Joint positions are in radians. Gripper position is in metres "
        "(0.0 = fully closed, 0.08 = fully open). "
        "Always call get_joint_states before planning a move."
    ),
)


@mcp.tool()
async def get_joint_states() -> str:
    """Return current joint positions and state freshness. Call this before planning any move."""
    return json.dumps(await tool_get_joint_states(), indent=2)


@mcp.tool()
async def move_to_pose(positions: list[float]) -> str:
    """Move all 6 joints simultaneously to target positions.

    positions: [joint1, joint2, joint3, joint4, joint5, gripper]
    Units: radians for joint1-5, metres for gripper (0.0=closed, 0.08=open).
    Limits: joint1/5 ±120° (±2.094 rad), joint2 ±110° (±1.920 rad),
            joint3/4 ±100° (±1.745 rad), gripper 0.0–0.08 m.
    Returns current joint state and whether the target was reached.
    """
    return json.dumps(await tool_move_to_pose(positions), indent=2)


@mcp.tool()
async def move_joint(
    joint_name: Literal["joint1", "joint2", "joint3", "joint4", "joint5", "gripper"],
    position: float,
    speed: float = 0.5,
) -> str:
    """Move a single joint while holding all others at their current positions.

    joint_name: one of joint1–joint5 or gripper.
    position: radians for joints, metres for gripper.
    speed: normalised 0.0–1.0 (default 0.5).
    Returns current joint state and whether the target was reached.
    """
    return json.dumps(await tool_move_joint(joint_name, position, speed), indent=2)


@mcp.tool()
async def home() -> str:
    """Move the arm to the safe home position (all joints 0 rad, gripper 0.04 m)."""
    return json.dumps(await tool_home(), indent=2)


@mcp.tool()
async def open_gripper() -> str:
    """Fully open the gripper to 0.08 m."""
    return json.dumps(await tool_open_gripper(), indent=2)


@mcp.tool()
async def close_gripper() -> str:
    """Fully close the gripper to 0.0 m."""
    return json.dumps(await tool_close_gripper(), indent=2)


def main() -> None:
    init_ros2()
    try:
        mcp.run()
    finally:
        shutdown_ros2()


if __name__ == "__main__":
    main()
