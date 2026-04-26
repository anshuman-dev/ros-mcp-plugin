import asyncio
import json
import threading
import time
from typing import Optional

try:
    import rclpy
    from rclpy.node import Node
    from sensor_msgs.msg import JointState
    from std_msgs.msg import String as RosString
    _ROS2_AVAILABLE = True
except ImportError:
    _ROS2_AVAILABLE = False

from .safety import (
    JOINT_NAMES, HOME_POSITION, GRIPPER_OPEN, GRIPPER_CLOSED,
    POSITION_TOL, validate_pose, validate_position,
)

COMMAND_TIMEOUT = 5.0   # seconds to wait for arm to reach target
STATE_TIMEOUT   = 2.0   # seconds to wait for first /joint_states


class ROS2Interface(Node):  # type: ignore[misc]
    def __init__(self) -> None:
        super().__init__('so101_mcp_server')
        self._cmd_pub = self.create_publisher(RosString, '/agent_commands', 10)
        self._state_sub = self.create_subscription(
            JointState, '/joint_states', self._state_cb, 10
        )
        self._state: Optional[JointState] = None
        self._state_ts: Optional[float] = None
        self._lock = threading.Lock()

    def _state_cb(self, msg: JointState) -> None:
        with self._lock:
            self._state = msg
            self._state_ts = time.monotonic()

    def publish_command(self, command: dict) -> None:
        msg = RosString()
        msg.data = json.dumps(command)
        self._cmd_pub.publish(msg)

    def get_state(self) -> tuple[Optional[JointState], Optional[float]]:
        with self._lock:
            return self._state, self._state_ts

    def wait_for_state(self, timeout: float = STATE_TIMEOUT) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self._lock:
                if self._state is not None:
                    return True
            time.sleep(0.05)
        return False

    def wait_for_positions(self, target: list[float], timeout: float = COMMAND_TIMEOUT) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state, _ = self.get_state()
            if state and _positions_reached(list(state.name), list(state.position), target):
                return True
            time.sleep(0.05)
        return False


def _positions_reached(names: list[str], actual: list[float], target: list[float]) -> bool:
    if len(actual) != len(target):
        return False
    return all(
        abs(a - t) <= POSITION_TOL.get(n, 0.05)
        for n, a, t in zip(names, actual, target)
    )


_iface: Optional[ROS2Interface] = None
_spin_thread: Optional[threading.Thread] = None


def init_ros2() -> None:
    global _iface, _spin_thread
    if not _ROS2_AVAILABLE:
        raise RuntimeError(
            "rclpy not found. Source ROS 2 setup first:\n"
            "  source /opt/ros/jazzy/setup.bash"
        )
    if _iface is not None:
        return
    rclpy.init()
    _iface = ROS2Interface()
    _spin_thread = threading.Thread(target=rclpy.spin, args=(_iface,), daemon=True)
    _spin_thread.start()


def shutdown_ros2() -> None:
    global _iface
    if _iface:
        _iface.destroy_node()
        _iface = None
    if _ROS2_AVAILABLE:
        try:
            rclpy.shutdown()
        except Exception:
            pass


def _state_payload(state: JointState, ts: float) -> dict:
    age = time.monotonic() - ts
    return {
        'joints': {n: round(p, 6) for n, p in zip(state.name, state.position)},
        'state_age_seconds': round(age, 3),
    }


async def tool_get_joint_states() -> dict:
    if not _iface.wait_for_state():
        return {'error': f'No /joint_states within {STATE_TIMEOUT}s — is so101_ros2_bridge running?'}
    state, ts = _iface.get_state()
    return _state_payload(state, ts)


async def tool_move_to_pose(positions: list[float]) -> dict:
    ok, msg = validate_pose(positions)
    if not ok:
        return {'error': msg}

    _iface.publish_command({'command': 'move_to_pose', 'positions': positions})
    reached = await asyncio.to_thread(_iface.wait_for_positions, positions, COMMAND_TIMEOUT)

    state, ts = _iface.get_state()
    result: dict = _state_payload(state, ts) if state else {}
    result['reached_target'] = reached
    if not reached:
        result['warning'] = (
            f'Arm did not reach target within {COMMAND_TIMEOUT}s. '
            'Possible collision or torque limit — check /joint_states.'
        )
    return result


async def tool_move_joint(joint_name: str, position: float, speed: float) -> dict:
    ok, msg = validate_position(joint_name, position)
    if not ok:
        return {'error': msg}
    if not (0.0 < speed <= 1.0):
        return {'error': f'speed must be in (0.0, 1.0], got {speed}'}

    state, _ = _iface.get_state()
    if state is None:
        return {'error': 'No joint state available — cannot hold other joints safely'}

    current = dict(zip(state.name, state.position))
    target = [current.get(n, 0.0) for n in JOINT_NAMES]
    target[JOINT_NAMES.index(joint_name)] = position

    _iface.publish_command({
        'command': 'move_joint',
        'joint_name': joint_name,
        'position': position,
        'speed': speed,
        'full_positions': target,
    })
    reached = await asyncio.to_thread(_iface.wait_for_positions, target, COMMAND_TIMEOUT)

    state, ts = _iface.get_state()
    result: dict = _state_payload(state, ts) if state else {}
    result['reached_target'] = reached
    if not reached:
        result['warning'] = f'{joint_name} did not reach {position:.4f} within {COMMAND_TIMEOUT}s'
    return result


async def tool_home() -> dict:
    _iface.publish_command({'command': 'move_to_pose', 'positions': HOME_POSITION})
    reached = await asyncio.to_thread(_iface.wait_for_positions, HOME_POSITION, COMMAND_TIMEOUT)

    state, ts = _iface.get_state()
    result: dict = _state_payload(state, ts) if state else {}
    result['reached_target'] = reached
    return result


async def _gripper_move(target_pos: float) -> dict:
    state, _ = _iface.get_state()
    if state is None:
        return {'error': 'No joint state available'}

    current = dict(zip(state.name, state.position))
    target = [current.get(n, 0.0) for n in JOINT_NAMES]
    target[JOINT_NAMES.index('gripper')] = target_pos

    _iface.publish_command({
        'command': 'move_joint',
        'joint_name': 'gripper',
        'position': target_pos,
        'speed': 0.5,
        'full_positions': target,
    })
    reached = await asyncio.to_thread(_iface.wait_for_positions, target, COMMAND_TIMEOUT)

    state, ts = _iface.get_state()
    result: dict = _state_payload(state, ts) if state else {}
    result['reached_target'] = reached
    return result


async def tool_open_gripper() -> dict:
    return await _gripper_move(GRIPPER_OPEN)


async def tool_close_gripper() -> dict:
    return await _gripper_move(GRIPPER_CLOSED)
