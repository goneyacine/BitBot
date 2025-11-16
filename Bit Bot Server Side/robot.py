import pyvista as pv
import numpy as np
import math
class Robot:

 def __init__(self,length: float,width: float,height: float,upper_leg_len: float,lower_leg_len: float):
    self.length = length
    self.width = width
    self.height = height
    self.upper_leg_len = upper_leg_len
    self.lower_leg_len = lower_leg_len
    self.legs_rotations = np.array([[0,45,45],[0,45,45],[0,45,45],[0,45,45]])
    self.body_box = pv.Box((-self.length / 2 -80,self.length / 2 +80,-self.width /2,self.width /2,-self.height /2,self.height /2))
    self.legs_joints_spheres = []
    self.legs_joints_connection_lines = []
    legs_joints_positions = self.get_leg_joints_positions()
    for i in range(4):
           self.legs_joints_spheres.append([])
           self.legs_joints_connection_lines.append([])
           for j in range(3):
                self.legs_joints_spheres[i].append(pv.Sphere(radius=15,center=legs_joints_positions[i,j]))
            
           self.legs_joints_connection_lines[i].append(pv.Line(pointa=legs_joints_positions[i,0],pointb=legs_joints_positions[i,1]))    
           self.legs_joints_connection_lines[i].append(pv.Line(pointa=legs_joints_positions[i,1],pointb=legs_joints_positions[i,2]))    
  

 def rotation_matrix_x(theta):
    """Rotation around X-axis (Roll)"""
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[1, 0, 0],
                     [0, c,-s],
                     [0, s, c]])

 def rotation_matrix_y(theta):
    """Rotation around Y-axis (Pitch)"""
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[ c, 0, s],
                     [ 0, 1, 0],
                     [-s, 0, c]])

 def leg_joint_positions(alpha, beta, theta, upper_leg_len, lower_leg_len, degrees=False):
    """
    Compute hip, knee, and foot positions of a 3-DOF leg

    Parameters:
        alpha : hip roll
        beta  : hip pitch
        theta : knee pitch
        upper_leg_len : length from hip to knee
        lower_leg_len : length from knee to foot
        degrees : if True, angles are in degrees

    Returns:
        hip_pos, knee_pos, foot_pos : np.arrays (3D coordinates)
    """
    if degrees:
        alpha = np.radians(alpha)
        beta = np.radians(beta)
        theta = np.radians(theta)

    # Hip position at origin
    hip_pos = np.array([0, 0, 0])

    # Rotation matrices
    R_hip_roll = Robot.rotation_matrix_x(alpha)
    R_hip_pitch = Robot.rotation_matrix_y(beta)
    R_knee_pitch = Robot.rotation_matrix_y(theta)

    # Hip to knee vector
    knee_vec = np.array([0, 0, -upper_leg_len])
    knee_pos = hip_pos + (R_hip_roll @ R_hip_pitch @ knee_vec)

    # Knee to foot vector
    foot_vec = np.array([0, 0, -lower_leg_len])
    foot_pos = knee_pos + (R_hip_roll @ R_hip_pitch @ R_knee_pitch @ foot_vec)
    
    return (knee_pos, foot_pos)
 def get_leg_joints_positions(self):
    #legs knee and foot positions
    l1 = Robot.leg_joint_positions(alpha=-self.legs_rotations[0,0] - 90,beta=self.legs_rotations[0,1]- 90,theta=-self.legs_rotations[0,2],upper_leg_len=self.upper_leg_len,lower_leg_len=self.lower_leg_len,degrees=True)
    l2 = Robot.leg_joint_positions(alpha=self.legs_rotations[1,0] + 90,beta=self.legs_rotations[1,1] - 90,theta=-self.legs_rotations[1,2],upper_leg_len=self.upper_leg_len,lower_leg_len=self.lower_leg_len,degrees=True)
    l3 = Robot.leg_joint_positions(alpha=self.legs_rotations[2,0] + 90,beta=self.legs_rotations[2,1] - 90,theta=-self.legs_rotations[2,2],upper_leg_len=self.upper_leg_len,lower_leg_len=self.lower_leg_len,degrees=True)
    l4 = Robot.leg_joint_positions(alpha=-self.legs_rotations[3,0] - 90,beta=self.legs_rotations[3,1]- 90,theta=-self.legs_rotations[3,2],upper_leg_len=self.upper_leg_len,lower_leg_len=self.lower_leg_len,degrees=True)
    l1_hip = np.array([self.length / 2,-self.width/2,0])
    l2_hip = np.array([self.length / 2,self.width/2,0])
    l3_hip = np.array([-self.length / 2,self.width/2,0])
    l4_hip = np.array([-self.length / 2,-self.width/2,0])
    return np.array([
       [[l1_hip],[l1_hip+l1[0]],[l1_hip + l1[1]]],
       [[l2_hip],[l2_hip+l2[0]],[l2_hip + l2[1]]],
       [[l3_hip],[l3_hip+l3[0]],[l3_hip + l3[1]]],
       [[l4_hip],[l4_hip+l4[0]],[l4_hip + l4[1]]]
    ])
    

