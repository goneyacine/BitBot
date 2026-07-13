"""
gait_engine.py

Turns a high-level movement command (walk direction, turn rate, body
height) into per-leg foot trajectories and, via kinematics.py, into
servo angles.

Deliberately has no PyQt5 / socket dependency -- call update(dt) from
any loop you like: a QTimer in the GUI, a headless script, or an AI
controller issuing move commands. Read .leg_angles / .flat_angles()
afterwards and send that to the ESP32 exactly like the manual/animation
paths already do.

Leg index order (matches Robot.get_leg_joints_positions):
    0 = L1 (front, -y)   1 = L2 (front, +y)
    3 = L4 (back,  -y)   2 = L3 (back,  +y)
"""

from typing import List
import numpy as np

from kinematics import inverse_kinematics_raw, DEFAULT_RAW_BOUNDS


def hip_offsets(length: float, width: float) -> List[np.ndarray]:
    """Hip positions relative to body center. Matches Robot.get_leg_joints_positions."""
    return [
        np.array([ length / 2, -width / 2, 0.0]),  # L1
        np.array([ length / 2,  width / 2, 0.0]),  # L2
        np.array([-length / 2,  width / 2, 0.0]),  # L3
        np.array([-length / 2, -width / 2, 0.0]),  # L4
    ]


# Trot gait: diagonal pairs move together -- (L1, L3) in phase, (L2, L4) opposite.
# This is the standard stable starting gait for a quadruped; swap this
# table for a different one (e.g. a wave/crawl gait for extra stability
# at low speed) without touching anything else in the class.
TROT_PHASE_OFFSETS = [0.0, 0.5, 0.0, 0.5]


class GaitEngine:
    def __init__(
        self,
        robot_length: float,
        robot_width: float,
        upper_leg_len: float,
        lower_leg_len: float,
        stand_height: float = 120.0,
        min_height: float = 70.0,
        max_height: float = 180.0,
        cycle_duration: float = 1.0,
        duty_factor: float = 0.5,
        step_height: float = 40.0,
        max_stride: float = 60.0,
        max_yaw_stride: float = 30.0,
        raw_bounds=DEFAULT_RAW_BOUNDS,
    ):
        self.hip_offsets = hip_offsets(robot_length, robot_width)
        self.upper_leg_len = upper_leg_len
        self.lower_leg_len = lower_leg_len
        self.raw_bounds = raw_bounds

        self.min_height = min_height
        self.max_height = max_height
        self.stand_height = stand_height       # body-to-ground clearance (mm) -- this IS "up/down"

        self.cycle_duration = cycle_duration   # seconds per full stride cycle
        self.duty_factor = duty_factor         # fraction of the cycle each foot spends in stance
        self.step_height = step_height         # swing clearance (mm)
        self.max_stride = max_stride           # mm, forward/back & strafe stride at vx/vy = 1
        self.max_yaw_stride = max_yaw_stride   # mm, extra per-foot travel at omega = 1

        self.phase_offsets = TROT_PHASE_OFFSETS
        self._global_phase = 0.0

        # Per-leg height trim (mm), added directly to that leg's target foot
        # Z every tick -- for compensating a frame that isn't perfectly level
        # (e.g. front sitting higher than back) without touching the servo
        # calibration or the gait math itself. Positive trim pushes that leg
        # further down (remember +Z is down in this project), which raises
        # that corner of the body; negative trim does the opposite.
        self.leg_height_trim = [0.0, 0.0, 0.0, 0.0]

        # command state -- set via set_command() / set_height() / nudge_height()
        self.vx = 0.0       # -1..1, forward (+) / back (-)
        self.vy = 0.0       # -1..1, strafe left (+) / right (-)
        self.omega = 0.0    # -1..1, turn rate, positive = counter-clockwise from above
        self.moving = False

        # last solved raw angles per leg -- doubles as IK warm start and
        # as the fallback pose held when a target is briefly unreachable
        default_raw = (0.0, 90.0, 70.0)
        self.leg_angles: List[List[float]] = [list(default_raw) for _ in range(4)]
        self.unreachable_count = 0  # bumps if IK ever fails to converge; watch this while tuning

    # ---- public command API -------------------------------------------------

    def set_command(self, vx: float, vy: float, omega: float):
        """
        Set the walking command. vx/vy/omega are all clamped to [-1, 1].
        (0, 0, 0) means "stand still" -- the gait phase resets and all
        feet hold directly under their hips at the current stand_height.
        This is the one function a joystick, keyboard mapping, or AI
        controller needs to call to drive the robot.
        """
        self.vx = max(-1.0, min(1.0, vx))
        self.vy = max(-1.0, min(1.0, vy))
        self.omega = max(-1.0, min(1.0, omega))
        self.moving = abs(self.vx) > 1e-3 or abs(self.vy) > 1e-3 or abs(self.omega) > 1e-3

    def stop(self):
        self.set_command(0.0, 0.0, 0.0)

    def set_height(self, stand_height: float):
        """Move the body up/down directly. Works whether standing or walking."""
        self.stand_height = max(self.min_height, min(self.max_height, stand_height))

    def nudge_height(self, delta: float):
        self.set_height(self.stand_height + delta)

    def set_leg_trim(self, leg_index: int, trim_mm: float):
        """
        Live per-leg height calibration -- adjust while the robot is
        standing/walking to level out a frame that isn't perfectly flat
        (e.g. the front sitting higher than the back). Positive trim
        extends that leg further down (+Z is down), raising that corner
        of the body; negative trim does the opposite.

        Loosely clamped (+/-60mm) as a sanity check, not a precision limit --
        this is a coarse mechanical trim, not fine calibration.
        """
        self.leg_height_trim[leg_index] = max(-60.0, min(60.0, trim_mm))

    # ---- internals ------------------------------------------------------------

    def _leg_stride_vector(self, hip_xy):
        """
        Per-leg (dx, dy) stride direction/magnitude for the current command:
        translation (vx, vy) plus a yaw term perpendicular to the hip's
        position relative to body center. With vx=vy=0 and omega!=0 this
        alone produces turning-in-place; combined with vx/vy it produces
        an arc while walking, same principle as differential-drive turning.
        """
        dx = self.vx * self.max_stride
        dy = self.vy * self.max_stride

        hx, hy = hip_xy
        yaw_dx = -hy * self.omega * self.max_yaw_stride / max(abs(hy), 1.0)
        yaw_dy = hx * self.omega * self.max_yaw_stride / max(abs(hx), 1.0)

        return dx + yaw_dx, dy + yaw_dy

    def _foot_target(self, leg_index: int, t: float) -> np.ndarray:
        """
        Foot position relative to this leg's hip, at global phase t in [0, 1).

        Sign convention: +Z is DOWN in this project's world frame (confirmed
        against main_window.py's ground-plane logic), so "stand_height" is a
        positive Z target, and lifting a foot during swing means *reducing*
        its Z, not increasing it.
        """
        hip = self.hip_offsets[leg_index]
        trim = self.leg_height_trim[leg_index]

        if not self.moving:
            return np.array([0.0, 0.0, self.stand_height + trim])

        stride_x, stride_y = self._leg_stride_vector(hip[:2])
        local_phase = (t + self.phase_offsets[leg_index]) % 1.0

        if local_phase < self.duty_factor:
            # stance: foot planted, sweeping backward under the body at ground speed
            s = local_phase / self.duty_factor          # 0 -> 1 through stance
            frac = 0.5 - s                                # +0.5 -> -0.5
            x, y = stride_x * frac, stride_y * frac
            z = self.stand_height + trim
        else:
            # swing: foot lifts (Z decreases) and swings forward, back to the
            # start of the next stance
            s = (local_phase - self.duty_factor) / (1.0 - self.duty_factor)  # 0 -> 1 through swing
            frac = -0.5 + s                               # -0.5 -> +0.5
            x, y = stride_x * frac, stride_y * frac
            z = self.stand_height + trim - self.step_height * np.sin(np.pi * s)

        return np.array([x, y, z])

    # ---- main loop --------------------------------------------------------

    def update(self, dt: float) -> List[List[float]]:
        """
        Advance the gait by dt seconds and re-solve IK for all 4 legs.
        Call this every control tick (e.g. the same cadence you already
        stream to the ESP32 at). Updates and returns self.leg_angles.
        """
        if self.moving:
            self._global_phase = (self._global_phase + dt / self.cycle_duration) % 1.0
        else:
            self._global_phase = 0.0

        for leg_index in range(4):
            target = self._foot_target(leg_index, self._global_phase)
            solved = inverse_kinematics_raw(
                leg_index, target[0], target[1], target[2],
                self.upper_leg_len, self.lower_leg_len,
                initial_guess_raw=self.leg_angles[leg_index],
                bounds_raw=self.raw_bounds,
            )
            if solved is not None:
                self.leg_angles[leg_index] = list(solved)
            else:
                # target briefly unreachable (bad tuning, bounds too tight,
                # or a genuinely unreachable stride/height combo) -- hold
                # the last good pose instead of snapping somewhere wrong.
                self.unreachable_count += 1

        return self.leg_angles

    def flat_angles(self) -> List[float]:
        """12-element flat list, ready for socket_thread.send_data_signal.emit(...)."""
        return [a for leg in self.leg_angles for a in leg]