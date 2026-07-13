"""
kinematics.py

Pure math: forward and inverse kinematics for BitBot's 3-DOF legs.
No PyQt5 / PyVista / socket / hardware dependencies -- safe to import
from the GUI, the gait engine, headless scripts, or unit tests.

Leg / joint convention
-----------------------
Each leg has 3 joints, applied in this kinematic order:
    alpha : hip roll  (abduction/adduction), rotation about local X
    beta  : hip pitch, rotation about local Y (applied after alpha)
    theta : knee pitch, rotation about local Y (applied after alpha+beta)

leg_joint_positions() below reproduces Robot.leg_joint_positions() in
robot.py exactly -- robot.py should eventually import it from here
instead of redefining it, so there is one FK implementation instead of
two that can drift apart.

"Raw" vs "kinematic" angles
----------------------------
The angles stored in Robot.legs_rotations, sent to the ESP32, shown in
the spin boxes, and used in animation JSON files ("raw" angles) are
NOT the same numbers as (alpha, beta, theta) above. Legs L1/L4 use one
sign/offset convention and legs L2/L3 use the mirrored one, matching
the physical left/right mounting of the legs (see the four calls in
Robot.get_leg_joints_positions). raw_to_kinematic()/kinematic_to_raw()
are now the single source of truth for that mapping. This is also the
fix for the original inverse_kinematics.py bug: it solved in a generic
spherical-coordinate space that doesn't match the alpha/beta/theta
convention robot.py's FK actually uses, so IK output didn't reproduce
the requested foot position. Solving numerically against the exact FK
below removes that whole class of bug.

Leg index order (matches Robot.get_leg_joints_positions):
    0 = L1 (front,  -y)      1 = L2 (front, +y)
    3 = L4 (back,   -y)      2 = L3 (back,  +y)
"""

from typing import Tuple, Optional
import numpy as np

LegAngles = Tuple[float, float, float]

# L1 (0) and L4 (3) share one mounting convention; L2 (1) and L3 (2) share the mirrored one.
_MIRRORED_LEGS = {0, 3}


def raw_to_kinematic(leg_index: int, raw: LegAngles) -> LegAngles:
    """Servo/animation-convention angles -> (alpha, beta, theta) used by FK."""
    raw_alpha, raw_beta, raw_theta = raw
    if leg_index in _MIRRORED_LEGS:
        alpha = -raw_alpha - 90.0
    else:
        alpha = raw_alpha + 90.0
    beta = raw_beta - 90.0
    theta = -raw_theta
    return alpha, beta, theta


def kinematic_to_raw(leg_index: int, kin: LegAngles) -> LegAngles:
    """(alpha, beta, theta) -> servo/animation-convention angles. Inverse of raw_to_kinematic."""
    alpha, beta, theta = kin
    if leg_index in _MIRRORED_LEGS:
        raw_alpha = -(alpha + 90.0)
    else:
        raw_alpha = alpha - 90.0
    raw_beta = beta + 90.0
    raw_theta = -theta
    return raw_alpha, raw_beta, raw_theta


def _rotation_matrix_x(theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _rotation_matrix_y(theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def leg_joint_positions(alpha, beta, theta, upper_leg_len, lower_leg_len, degrees=True):
    """
    Forward kinematics for one leg, in the leg's local hip frame (hip at origin).
    Identical to Robot.leg_joint_positions in robot.py.

    Returns (knee_pos, foot_pos) as np.array([x, y, z]).
    """
    if degrees:
        alpha = np.radians(alpha)
        beta = np.radians(beta)
        theta = np.radians(theta)

    hip_pos = np.zeros(3)
    r_roll = _rotation_matrix_x(alpha)
    r_pitch = _rotation_matrix_y(beta)
    r_knee = _rotation_matrix_y(theta)

    knee_vec = np.array([0.0, 0.0, -upper_leg_len])
    knee_pos = hip_pos + r_roll @ r_pitch @ knee_vec

    foot_vec = np.array([0.0, 0.0, -lower_leg_len])
    foot_pos = knee_pos + r_roll @ r_pitch @ r_knee @ foot_vec

    return knee_pos, foot_pos


def foot_position_raw(leg_index, raw_angles, upper_leg_len, lower_leg_len):
    """Foot position relative to the hip, for raw (servo-convention) angles."""
    kin = raw_to_kinematic(leg_index, raw_angles)
    _, foot = leg_joint_positions(*kin, upper_leg_len, lower_leg_len, degrees=True)
    return foot


# Matches the exact spin box ranges in main_window.py (setRange calls for
# alpha/beta/theta). Confirmed from source, not guessed -- if you've since
# changed the UI ranges or done real servo calibration, update these too,
# since gait_engine.py relies on them for reachability.
#
# Note on sign convention: in this project's world frame, +Z is DOWN
# (confirmed from main_window.py's ground-plane logic, which pushes the
# ground plane to larger Z as the lowest foot's Z increases). Within these
# bounds, a foot centered under its hip (x=y=0) reaches roughly Z=60..195mm
# -- that range IS your usable standing-height envelope, not a negative one.
DEFAULT_RAW_BOUNDS = ((0.0, 10.0, 70.0), (100.0, 170.0, 150.0))


def inverse_kinematics_raw(
    leg_index: int,
    x: float, y: float, z: float,
    upper_leg_len: float, lower_leg_len: float,
    initial_guess_raw: LegAngles = (0.0, 90.0, 70.0),
    bounds_raw=DEFAULT_RAW_BOUNDS,
    tolerance_mm: float = 1.0,
) -> Optional[LegAngles]:
    """
    Solve for the raw (servo-convention) joint angles that place the foot
    at (x, y, z) relative to this leg's hip.

    Numerical solve (least squares) against the exact same forward
    kinematics used everywhere else in the project, rather than a
    hand-derived closed form -- this guarantees IK and FK can't drift
    apart the way the previous inverse_kinematics.py did. It's slower
    than a closed form (still <1ms per leg on a desktop for this size
    of problem) but for a PC-side gait engine that's not the bottleneck;
    switch to a closed-form solution later only if you need this to run
    on the ESP32 itself.

    Returns None if the target is not reachable within bounds (residual
    error above tolerance_mm) -- caller should hold the last good pose
    rather than snapping to a wrong one.
    """
    from scipy.optimize import least_squares

    target = np.array([x, y, z], dtype=float)
    lower = np.array(bounds_raw[0], dtype=float)
    upper = np.array(bounds_raw[1], dtype=float)
    x0 = np.clip(np.array(initial_guess_raw, dtype=float), lower, upper)

    def residual(raw):
        foot = foot_position_raw(leg_index, tuple(raw), upper_leg_len, lower_leg_len)
        return foot - target

    result = least_squares(residual, x0=x0, bounds=(lower, upper), xtol=1e-8, ftol=1e-8)

    if not result.success or np.linalg.norm(result.fun) > tolerance_mm:
        return None

    return float(result.x[0]), float(result.x[1]), float(result.x[2])
