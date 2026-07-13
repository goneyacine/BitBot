import pyvista as pv
import numpy as np
from kinematics import leg_joint_positions as _leg_joint_positions, raw_to_kinematic


class Robot:

    def __init__(self, length: float, width: float, height: float, upper_leg_len: float, lower_leg_len: float):
        self.length = length
        self.width = width
        self.height = height
        self.upper_leg_len = upper_leg_len
        self.lower_leg_len = lower_leg_len
        self.legs_rotations = np.array([[0, 90, 70], [0, 90, 70], [0, 90, 70], [0, 90, 70]], dtype=float)
        self.body_box = pv.Box((-self.length / 2 - 80, self.length / 2 + 80, -self.width / 2, self.width / 2, -self.height / 2, self.height / 2))
        self.legs_joints_spheres = []
        self.legs_joints_connection_lines = []
        legs_joints_positions = self.get_leg_joints_positions()
        for i in range(4):
            self.legs_joints_spheres.append([])
            self.legs_joints_connection_lines.append([])
            for j in range(3):
                self.legs_joints_spheres[i].append(pv.Sphere(radius=15, center=legs_joints_positions[i, j]))

            self.legs_joints_connection_lines[i].append(pv.Line(pointa=legs_joints_positions[i, 0], pointb=legs_joints_positions[i, 1]))
            self.legs_joints_connection_lines[i].append(pv.Line(pointa=legs_joints_positions[i, 1], pointb=legs_joints_positions[i, 2]))

    def get_leg_joints_positions(self):
        """
        Legs' knee & foot positions.

        Forward kinematics now lives in kinematics.py -- a single source of
        truth shared with gait_engine.py and inverse_kinematics_raw() --
        instead of being duplicated here with the per-leg sign logic inline.
        raw_to_kinematic() applies the same alpha/beta/theta convention that
        used to be hardcoded per leg in this method.
        """
        legs = []
        for i in range(4):
            alpha, beta, theta = raw_to_kinematic(i, tuple(self.legs_rotations[i]))
            legs.append(_leg_joint_positions(alpha, beta, theta, self.upper_leg_len, self.lower_leg_len, degrees=True))
        l1, l2, l3, l4 = legs

        l1_hip = np.array([self.length / 2, -self.width / 2, 0])
        l2_hip = np.array([self.length / 2, self.width / 2, 0])
        l3_hip = np.array([-self.length / 2, self.width / 2, 0])
        l4_hip = np.array([-self.length / 2, -self.width / 2, 0])
        return np.array([
            [[l1_hip], [l1_hip + l1[0]], [l1_hip + l1[1]]],
            [[l2_hip], [l2_hip + l2[0]], [l2_hip + l2[1]]],
            [[l3_hip], [l3_hip + l3[0]], [l3_hip + l3[1]]],
            [[l4_hip], [l4_hip + l4[0]], [l4_hip + l4[1]]],
        ])
