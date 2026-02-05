import math
import numpy as np
from typing import Tuple


def cartesian_2_spherical(x:float,y:float,z:float) -> Tuple[float,float,float]:
    """
    Convert Cartesian coordinates (x, y, z) into spherical coordinates.

    Parameters
    ----------
    x : float
        X-axis coordinate.
    y : float
        Y-axis coordinate.
    z : float
        Z-axis coordinate.

    Returns
    -------
    r : float
        Radial distance from the origin.
    alpha : float
    beta : float
    """
    r = math.sqrt(x**2 + y**2 + z**2)
    alpha = math.degrees(math.acos(z / r))
    beta = math.degrees(np.sign(y) * math.acos(x/math.sqrt(x**2 + y**2)))
    return r,alpha,beta
    


def inverse_kinematics(x:float,y:float,z:float,upper_leg_len:float,lower_leg_len:float) -> Tuple[float,float,float]:
    """
    Compute inverse kinematics for a 3-DOF leg using spherical geometry.

    Converts an end-effector position (x, y, z) into joint angles.

    Parameters
    ----------
    x : float
        Target X position of the foot.
    y : float
        Target Y position of the foot.
    z : float
        Target Z position of the foot.
    upper_leg_len : float
        Length of the thigh segment.
    lower_leg_len : float
        Length of the lower leg segment.

    Returns
    -------
    alpha : float
        Hip roll or hip yaw angle (depends on convention).
    beta : float
        Hip pitch angle.
    theta : float
        Knee angle.
    """
    r,alpha,beta = cartesian_2_spherical(x,y,z)
    cos_theta = (upper_leg_len**2 + lower_leg_len**2 - r**2) / (2 * upper_leg_len * lower_leg_len)

    # Clamp to valid range
    cos_theta = max(-1.0, min(1.0, cos_theta))

    theta = math.degrees(math.acos(cos_theta))

    return alpha,beta,theta
    