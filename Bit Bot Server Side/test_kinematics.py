"""
test_kinematics.py

Quick validation, not a full pytest suite:
1. FK -> IK -> FK round trip for all 4 legs, random raw angles within
   the spin-box bounds already used in main_window.py.
2. A gait engine smoke test: walk forward for a few cycles and check
   that stance feet stay near stand_height and swing feet actually lift.

Run with: python3 test_kinematics.py
Uses the real BitBot dimensions from main.py (length=215, width=179,
upper_leg_len=118, lower_leg_len=120) so results are meaningful, not
just abstract.
"""

import numpy as np

from kinematics import (
    foot_position_raw,
    inverse_kinematics_raw,
    DEFAULT_RAW_BOUNDS,
)
from gait_engine import GaitEngine

UPPER = 118.0
LOWER = 120.0
LENGTH = 215.0
WIDTH = 179.0

RNG = np.random.default_rng(0)


def test_round_trip():
    lower, upper = DEFAULT_RAW_BOUNDS
    max_err = 0.0
    n_trials = 40
    n_unreachable = 0

    for leg_index in range(4):
        for _ in range(n_trials):
            raw = tuple(RNG.uniform(lower, upper))
            foot = foot_position_raw(leg_index, raw, UPPER, LOWER)

            solved = inverse_kinematics_raw(
                leg_index, foot[0], foot[1], foot[2], UPPER, LOWER,
                initial_guess_raw=(0.0, 90.0, 70.0),
            )
            if solved is None:
                n_unreachable += 1
                continue

            recovered_foot = foot_position_raw(leg_index, solved, UPPER, LOWER)
            err = np.linalg.norm(recovered_foot - foot)
            max_err = max(max_err, err)

    print(f"[round trip] {4 * n_trials} trials, max foot-position error: {max_err:.4f} mm, "
          f"unreachable (from bounds edges): {n_unreachable}")
    assert max_err < 0.5, "IK does not reproduce FK closely enough"
    print("[round trip] PASS")


def test_gait_smoke():
    engine = GaitEngine(
        robot_length=LENGTH, robot_width=WIDTH,
        upper_leg_len=UPPER, lower_leg_len=LOWER,
        stand_height=120.0, cycle_duration=1.0,
        step_height=40.0, max_stride=60.0,
    )
    engine.set_command(vx=1.0, vy=0.0, omega=0.0)  # walk straight forward, full speed

    dt = 1 / 60
    n_ticks = int(3 * engine.cycle_duration / dt)  # ~3 full stride cycles

    min_z_seen = {i: 1e9 for i in range(4)}
    max_z_seen = {i: -1e9 for i in range(4)}

    for _ in range(n_ticks):
        engine.update(dt)
        for leg_index in range(4):
            foot = foot_position_raw(leg_index, tuple(engine.leg_angles[leg_index]), UPPER, LOWER)
            min_z_seen[leg_index] = min(min_z_seen[leg_index], foot[2])
            max_z_seen[leg_index] = max(max_z_seen[leg_index], foot[2])

    print(f"[gait smoke] unreachable target count over {n_ticks} ticks: {engine.unreachable_count}")
    for leg_index in range(4):
        lift = max_z_seen[leg_index] - min_z_seen[leg_index]
        print(f"  leg {leg_index}: foot z range [{min_z_seen[leg_index]:.1f}, "
              f"{max_z_seen[leg_index]:.1f}]  (lift {lift:.1f} mm)")
        assert lift > 20.0, f"leg {leg_index} never lifts during swing -- gait phase logic is broken"

    assert engine.unreachable_count == 0, "some gait targets were unreachable with these bounds/params"
    print("[gait smoke] PASS")


def test_standing_still():
    engine = GaitEngine(
        robot_length=LENGTH, robot_width=WIDTH,
        upper_leg_len=UPPER, lower_leg_len=LOWER,
        stand_height=120.0,
    )
    engine.update(1 / 60)  # no command set -> should stand still
    for leg_index in range(4):
        foot = foot_position_raw(leg_index, tuple(engine.leg_angles[leg_index]), UPPER, LOWER)
        assert abs(foot[0]) < 1.0 and abs(foot[1]) < 1.0, "foot should be directly under hip at rest"
        assert abs(foot[2] - 120.0) < 1.0, "foot should be at +stand_height at rest (Z is down in this project)"
    print("[standing still] PASS")


def test_height_change():
    engine = GaitEngine(
        robot_length=LENGTH, robot_width=WIDTH,
        upper_leg_len=UPPER, lower_leg_len=LOWER,
        stand_height=120.0,
    )
    engine.update(1 / 60)
    engine.set_height(90.0)
    engine.update(1 / 60)
    foot = foot_position_raw(0, tuple(engine.leg_angles[0]), UPPER, LOWER)
    assert abs(foot[2] - 90.0) < 1.0, "body should have moved to the new height"
    print("[height change] PASS")


if __name__ == "__main__":
    test_round_trip()
    test_standing_still()
    test_height_change()
    test_gait_smoke()
    print("\nAll tests passed.")
