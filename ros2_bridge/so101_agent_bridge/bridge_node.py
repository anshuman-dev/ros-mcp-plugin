from __future__ import annotations

import json
from typing import Optional

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import String

JOINT_NAMES = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'gripper']
HOLD_TIMEOUT = 3.0  # seconds without a command before republishing last position


class SO101AgentBridge(Node):
    def __init__(self) -> None:
        super().__init__('so101_agent_bridge')
        self._cmd_pub = self.create_publisher(JointState, '/joint_commands', 10)
        self._state_sub = self.create_subscription(
            JointState, '/joint_states', self._state_cb, 10
        )
        self._agent_sub = self.create_subscription(
            String, '/agent_commands', self._cmd_cb, 10
        )
        self._current_state: Optional[JointState] = None
        self._last_positions: Optional[list[float]] = None
        self._last_cmd_time: float = 0.0
        self._holding: bool = False
        self.create_timer(0.5, self._hold_check)
        self.get_logger().info('SO-101 agent bridge ready')

    def _state_cb(self, msg: JointState) -> None:
        self._current_state = msg

    def _cmd_cb(self, msg: String) -> None:
        try:
            cmd = json.loads(msg.data)
        except json.JSONDecodeError as e:
            self.get_logger().error(f'Bad JSON on /agent_commands: {e}')
            return

        cmd_type = cmd.get('command')

        if cmd_type == 'move_to_pose':
            positions = cmd.get('positions', [])
            if len(positions) == len(JOINT_NAMES):
                self._send(positions)
            else:
                self.get_logger().error(
                    f'move_to_pose: expected {len(JOINT_NAMES)} positions, got {len(positions)}'
                )

        elif cmd_type == 'move_joint':
            full = cmd.get('full_positions')
            if full and len(full) == len(JOINT_NAMES):
                self._send(full)
            else:
                # fallback: splice single joint into current state
                joint_name = cmd.get('joint_name')
                position = cmd.get('position')
                if joint_name in JOINT_NAMES and position is not None:
                    positions = self._current_positions()
                    positions[JOINT_NAMES.index(joint_name)] = float(position)
                    self._send(positions)
                else:
                    self.get_logger().error('move_joint: missing joint_name or position')

        else:
            self.get_logger().warn(f'Unknown command type: {cmd_type!r}')

    def _send(self, positions: list[float]) -> None:
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = JOINT_NAMES
        msg.position = [float(p) for p in positions]
        self._cmd_pub.publish(msg)
        self._last_positions = list(positions)
        self._last_cmd_time = self.get_clock().now().nanoseconds / 1e9
        self._holding = False
        self.get_logger().info(f'→ /joint_commands {[round(p, 4) for p in positions]}')

    def _current_positions(self) -> list[float]:
        if self._current_state and len(self._current_state.position) == len(JOINT_NAMES):
            return list(self._current_state.position)
        return [0.0] * len(JOINT_NAMES)

    def _hold_check(self) -> None:
        if self._last_positions is None or self._holding:
            return
        now = self.get_clock().now().nanoseconds / 1e9
        if (now - self._last_cmd_time) > HOLD_TIMEOUT:
            msg = JointState()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.name = JOINT_NAMES
            msg.position = [float(p) for p in self._last_positions]
            self._cmd_pub.publish(msg)
            self._holding = True
            self.get_logger().debug('Hold: re-published last position')


def main(args=None) -> None:
    rclpy.init(args=args)
    node = SO101AgentBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
