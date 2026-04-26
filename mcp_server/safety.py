import math

JOINT_NAMES = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'gripper']

JOINT_LIMITS: dict[str, tuple[float, float]] = {
    'joint1':  (-2.094,  2.094),   # ±120°
    'joint2':  (-1.920,  1.920),   # ±110°
    'joint3':  (-1.745,  1.745),   # ±100°
    'joint4':  (-1.745,  1.745),   # ±100°
    'joint5':  (-2.094,  2.094),   # ±120°
    'gripper': ( 0.000,  0.080),   # metres: 0.0=closed, 0.08=open
}

POSITION_TOL: dict[str, float] = {
    'joint1':  0.05,    # rad (~3°)
    'joint2':  0.05,
    'joint3':  0.05,
    'joint4':  0.05,
    'joint5':  0.05,
    'gripper': 0.008,   # m
}

HOME_POSITION  = [0.0, 0.0, 0.0, 0.0, 0.0, 0.04]
GRIPPER_OPEN   = 0.08
GRIPPER_CLOSED = 0.00


def validate_position(joint_name: str, position: float) -> tuple[bool, str]:
    if joint_name not in JOINT_LIMITS:
        return False, f"Unknown joint '{joint_name}'. Valid: {JOINT_NAMES}"
    lo, hi = JOINT_LIMITS[joint_name]
    if not (lo <= position <= hi):
        if joint_name == 'gripper':
            return False, f"gripper {position:.4f} m out of range [{lo:.4f}, {hi:.4f}] m"
        return False, (
            f"{joint_name} {position:.4f} rad out of range [{lo:.4f}, {hi:.4f}] "
            f"({math.degrees(lo):.1f}° to {math.degrees(hi):.1f}°)"
        )
    return True, ""


def validate_pose(positions: list[float]) -> tuple[bool, str]:
    if len(positions) != len(JOINT_NAMES):
        return False, f"Expected {len(JOINT_NAMES)} positions, got {len(positions)}"
    for name, pos in zip(JOINT_NAMES, positions):
        ok, msg = validate_position(name, pos)
        if not ok:
            return False, msg
    return True, ""
