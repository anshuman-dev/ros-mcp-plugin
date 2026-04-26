# SO-101 × ROS 2 × MCP

> "Talking to Robot Arms with AI Agents: Building the Open Source Stack with ROS 2 and MCP"  
> ROSCon Global 2026 · Toronto · September 22–24

Open-source stack that lets an LLM agent (Claude, GPT-4o, etc.) control a [SO-101 robotic arm](https://github.com/TheRobotStudio/SO-ARM100) via natural language tool calls over the [Model Context Protocol](https://modelcontextprotocol.io).

---

## Architecture

```
LLM agent (Claude / GPT-4o)
    │  tool calls (JSON-RPC over stdio)
    ▼
mcp_server/          ← Python, this repo
    │  std_msgs/String  /agent_commands  (JSON payload)
    ▼
ros2_bridge/         ← ROS 2 Jazzy package, this repo
    │  sensor_msgs/JointState  /joint_commands
    ▼
so101_ros2_bridge    ← existing community package
    │
    ▼
SO-101 arm (physical hardware, USB)
```

---

## Prerequisites

| Requirement | Notes |
|---|---|
| Docker | Required — ROS 2 is not native on macOS |
| SO-101 arm | [Assembly guide](https://huggingface.co/docs/lerobot/so101) |
| Claude Desktop (or any MCP client) | For the agent |

---

## Quick start

### 1. Build the Docker image

```bash
docker build -t so101-mcp -f docker/Dockerfile .
```

### 2. Run with USB passthrough (arm connected)

```bash
docker run -it \
  --privileged \
  --device=/dev/ttyACM0 \
  --device=/dev/ttyACM1 \
  -v $(pwd):/workspace \
  so101-mcp bash
```

### 3. Inside the container — start the hardware bridge

```bash
# Install and launch so101_ros2_bridge per https://so101-ros2.readthedocs.io
ros2 launch so101_bringup so101_robot_with_cameras.launch.py
```

### 4. Inside the container — start the agent bridge node

```bash
ros2 run so101_agent_bridge bridge_node
```

### 5. Start the MCP server

```bash
python -m mcp_server.server
```

Or if installed via pip:

```bash
so101-mcp
```

### 6. Connect your MCP client

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "so101": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "--privileged",
        "--device=/dev/ttyACM0",
        "--device=/dev/ttyACM1",
        "-v", "/path/to/this/repo:/workspace",
        "so101-mcp",
        "python", "-m", "mcp_server.server"
      ]
    }
  }
}
```

---

## Available tools

| Tool | Description |
|---|---|
| `get_joint_states` | Current joint positions + state age |
| `move_to_pose` | Move all 6 joints simultaneously |
| `move_joint` | Move one joint, hold others |
| `home` | Move to safe home position |
| `open_gripper` | Open gripper to 0.08 m |
| `close_gripper` | Close gripper to 0.0 m |

### Joint limits

| Joint | Range | Notes |
|---|---|---|
| joint1 | ±120° (±2.094 rad) | Base rotation |
| joint2 | ±110° (±1.920 rad) | Shoulder |
| joint3 | ±100° (±1.745 rad) | Elbow |
| joint4 | ±100° (±1.745 rad) | Wrist pitch |
| joint5 | ±120° (±2.094 rad) | Wrist roll |
| gripper | 0.0–0.08 m | 0.0 = closed |

### Example agent prompt

```
You are controlling a SO-101 robotic arm.
First call get_joint_states to see the current position.
Then move the arm to pick up the object at [0.5, -0.8, 0.3, 0.0, 0.0, 0.08].
Once positioned, close the gripper.
```

---

## ROS 2 topics

| Topic | Type | Direction |
|---|---|---|
| `/joint_states` | `sensor_msgs/JointState` | arm → bridge → MCP |
| `/joint_commands` | `sensor_msgs/JointState` | MCP → bridge → arm |
| `/agent_commands` | `std_msgs/String` (JSON) | MCP → bridge |

---

## Development (without hardware)

Use [lerobot-ros](https://github.com/ycheng517/lerobot-ros) for Gazebo simulation:

```bash
# In the container
ros2 launch so101_gazebo so101_sim.launch.py
# Then run bridge_node and so101-mcp as normal
```

---

## Repository structure

```
├── mcp_server/
│   ├── server.py          # FastMCP app + tool registration
│   ├── tools.py           # ROS 2 interface + async tool implementations
│   └── safety.py          # Joint limits + position validation
├── ros2_bridge/
│   ├── so101_agent_bridge/
│   │   └── bridge_node.py # /agent_commands → /joint_commands
│   ├── package.xml
│   └── setup.py
├── docker/
│   ├── Dockerfile
│   └── entrypoint.sh
├── pyproject.toml
└── requirements.txt
```

---

## Dependencies

- [LeRobot](https://github.com/huggingface/lerobot) — Apache 2.0
- [so101_ros2_bridge](https://so101-ros2.readthedocs.io) — hardware driver
- [MCP Python SDK](https://modelcontextprotocol.io) — MIT
- ROS 2 Jazzy

## License

Apache-2.0
