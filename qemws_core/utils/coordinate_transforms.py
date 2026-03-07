"""
Coordinate Transformations for QEMWS

Transforms between various coordinate systems:
- ENU (East-North-Up)
- ECEF (Earth-Centered Earth-Fixed)
- LLA (Latitude, Longitude, Altitude)
- RAE (Range, Azimuth, Elevation)
- Local sensor coordinates
"""

import numpy as np
from typing import Tuple, Union
from dataclasses import dataclass


# WGS84 ellipsoid parameters
WGS84_A = 6378137.0  # Semi-major axis (m)
WGS84_B = 6356752.314245  # Semi-minor axis (m)
WGS84_F = (WGS84_A - WGS84_B) / WGS84_A  # Flattening
WGS84_E2 = 2 * WGS84_F - WGS84_F ** 2  # Eccentricity squared


@dataclass
class LLA:
    """Latitude, Longitude, Altitude coordinates"""
    latitude: float   # degrees
    longitude: float  # degrees
    altitude: float   # meters above ellipsoid


@dataclass
class ECEF:
    """Earth-Centered Earth-Fixed coordinates"""
    x: float  # meters
    y: float  # meters
    z: float  # meters


@dataclass
class ENU:
    """East-North-Up local coordinates"""
    east: float   # meters
    north: float  # meters
    up: float     # meters


@dataclass
class RAE:
    """Range-Azimuth-Elevation spherical coordinates"""
    range: float      # meters
    azimuth: float    # radians (0 = North, positive clockwise)
    elevation: float  # radians (positive up from horizon)


def lla_to_ecef(lla: Union[LLA, Tuple[float, float, float]]) -> np.ndarray:
    """
    Convert LLA to ECEF coordinates
    
    Args:
        lla: LLA object or (lat_deg, lon_deg, alt_m)
        
    Returns:
        ECEF coordinates [x, y, z] in meters
    """
    if isinstance(lla, LLA):
        lat, lon, alt = lla.latitude, lla.longitude, lla.altitude
    else:
        lat, lon, alt = lla
    
    lat_rad = np.radians(lat)
    lon_rad = np.radians(lon)
    
    # Prime vertical radius of curvature
    N = WGS84_A / np.sqrt(1 - WGS84_E2 * np.sin(lat_rad) ** 2)
    
    x = (N + alt) * np.cos(lat_rad) * np.cos(lon_rad)
    y = (N + alt) * np.cos(lat_rad) * np.sin(lon_rad)
    z = (N * (1 - WGS84_E2) + alt) * np.sin(lat_rad)
    
    return np.array([x, y, z])


def ecef_to_lla(ecef: Union[ECEF, np.ndarray]) -> Tuple[float, float, float]:
    """
    Convert ECEF to LLA coordinates (iterative method)
    
    Args:
        ecef: ECEF object or [x, y, z] in meters
        
    Returns:
        (latitude_deg, longitude_deg, altitude_m)
    """
    if isinstance(ecef, ECEF):
        x, y, z = ecef.x, ecef.y, ecef.z
    else:
        x, y, z = ecef
    
    lon = np.arctan2(y, x)
    p = np.sqrt(x ** 2 + y ** 2)
    
    # Iterative solution for latitude
    lat = np.arctan2(z, p * (1 - WGS84_E2))
    
    for _ in range(10):
        N = WGS84_A / np.sqrt(1 - WGS84_E2 * np.sin(lat) ** 2)
        lat_new = np.arctan2(z + WGS84_E2 * N * np.sin(lat), p)
        if abs(lat_new - lat) < 1e-12:
            break
        lat = lat_new
    
    alt = p / np.cos(lat) - N
    
    return np.degrees(lat), np.degrees(lon), alt


def lla_to_enu(
    lla: Union[LLA, Tuple[float, float, float]],
    origin_lla: Union[LLA, Tuple[float, float, float]]
) -> np.ndarray:
    """
    Convert LLA to ENU coordinates relative to origin
    
    Args:
        lla: Target position LLA
        origin_lla: Origin position LLA
        
    Returns:
        ENU coordinates [east, north, up] in meters
    """
    # Convert both to ECEF
    target_ecef = lla_to_ecef(lla)
    origin_ecef = lla_to_ecef(origin_lla)
    
    # Get origin lat/lon for rotation
    if isinstance(origin_lla, LLA):
        lat0, lon0 = origin_lla.latitude, origin_lla.longitude
    else:
        lat0, lon0 = origin_lla[0], origin_lla[1]
    
    lat0_rad = np.radians(lat0)
    lon0_rad = np.radians(lon0)
    
    # Difference in ECEF
    diff = target_ecef - origin_ecef
    
    # Rotation matrix ECEF to ENU
    R = np.array([
        [-np.sin(lon0_rad), np.cos(lon0_rad), 0],
        [-np.sin(lat0_rad) * np.cos(lon0_rad), -np.sin(lat0_rad) * np.sin(lon0_rad), np.cos(lat0_rad)],
        [np.cos(lat0_rad) * np.cos(lon0_rad), np.cos(lat0_rad) * np.sin(lon0_rad), np.sin(lat0_rad)]
    ])
    
    return R @ diff


def enu_to_lla(
    enu: Union[ENU, np.ndarray],
    origin_lla: Union[LLA, Tuple[float, float, float]]
) -> Tuple[float, float, float]:
    """
    Convert ENU coordinates to LLA
    
    Args:
        enu: ENU coordinates
        origin_lla: Origin position LLA
        
    Returns:
        (latitude_deg, longitude_deg, altitude_m)
    """
    if isinstance(enu, ENU):
        e, n, u = enu.east, enu.north, enu.up
    else:
        e, n, u = enu
    
    if isinstance(origin_lla, LLA):
        lat0, lon0 = origin_lla.latitude, origin_lla.longitude
    else:
        lat0, lon0 = origin_lla[0], origin_lla[1]
    
    lat0_rad = np.radians(lat0)
    lon0_rad = np.radians(lon0)
    
    # Inverse rotation (transpose)
    R = np.array([
        [-np.sin(lon0_rad), -np.sin(lat0_rad) * np.cos(lon0_rad), np.cos(lat0_rad) * np.cos(lon0_rad)],
        [np.cos(lon0_rad), -np.sin(lat0_rad) * np.sin(lon0_rad), np.cos(lat0_rad) * np.sin(lon0_rad)],
        [0, np.cos(lat0_rad), np.sin(lat0_rad)]
    ])
    
    enu_vec = np.array([e, n, u])
    diff_ecef = R @ enu_vec
    
    origin_ecef = lla_to_ecef(origin_lla)
    target_ecef = origin_ecef + diff_ecef
    
    return ecef_to_lla(target_ecef)


def enu_to_rae(enu: Union[ENU, np.ndarray]) -> Tuple[float, float, float]:
    """
    Convert ENU to Range-Azimuth-Elevation
    
    Args:
        enu: ENU coordinates [east, north, up]
        
    Returns:
        (range_m, azimuth_rad, elevation_rad)
    """
    if isinstance(enu, ENU):
        e, n, u = enu.east, enu.north, enu.up
    else:
        e, n, u = enu
    
    # Range
    r = np.sqrt(e ** 2 + n ** 2 + u ** 2)
    
    # Azimuth (measured from North, positive clockwise)
    az = np.arctan2(e, n)
    
    # Elevation
    ground_range = np.sqrt(e ** 2 + n ** 2)
    el = np.arctan2(u, ground_range)
    
    return r, az, el


def rae_to_enu(rae: Union[RAE, Tuple[float, float, float]]) -> np.ndarray:
    """
    Convert Range-Azimuth-Elevation to ENU
    
    Args:
        rae: RAE object or (range_m, azimuth_rad, elevation_rad)
        
    Returns:
        ENU coordinates [east, north, up]
    """
    if isinstance(rae, RAE):
        r, az, el = rae.range, rae.azimuth, rae.elevation
    else:
        r, az, el = rae
    
    ground_range = r * np.cos(el)
    
    e = ground_range * np.sin(az)
    n = ground_range * np.cos(az)
    u = r * np.sin(el)
    
    return np.array([e, n, u])


def cartesian_to_spherical(xyz: np.ndarray) -> Tuple[float, float, float]:
    """
    Convert Cartesian to spherical coordinates
    
    Args:
        xyz: Cartesian coordinates [x, y, z]
        
    Returns:
        (r, theta, phi) - r: radius, theta: azimuth, phi: elevation
    """
    x, y, z = xyz
    r = np.linalg.norm(xyz)
    theta = np.arctan2(y, x)
    phi = np.arctan2(z, np.sqrt(x ** 2 + y ** 2))
    return r, theta, phi


def spherical_to_cartesian(
    r: float,
    theta: float,
    phi: float
) -> np.ndarray:
    """
    Convert spherical to Cartesian coordinates
    
    Args:
        r: Radius
        theta: Azimuth angle (radians)
        phi: Elevation angle (radians)
        
    Returns:
        Cartesian coordinates [x, y, z]
    """
    x = r * np.cos(phi) * np.cos(theta)
    y = r * np.cos(phi) * np.sin(theta)
    z = r * np.sin(phi)
    return np.array([x, y, z])


def rotate_vector(
    vector: np.ndarray,
    axis: np.ndarray,
    angle: float
) -> np.ndarray:
    """
    Rotate vector around arbitrary axis using Rodrigues formula
    
    Args:
        vector: Vector to rotate
        axis: Rotation axis (unit vector)
        angle: Rotation angle (radians)
        
    Returns:
        Rotated vector
    """
    axis = axis / np.linalg.norm(axis)
    c = np.cos(angle)
    s = np.sin(angle)
    
    return (vector * c + 
            np.cross(axis, vector) * s + 
            axis * np.dot(axis, vector) * (1 - c))


def great_circle_distance(
    lla1: Union[LLA, Tuple[float, float, float]],
    lla2: Union[LLA, Tuple[float, float, float]]
) -> float:
    """
    Calculate great circle distance between two LLA points
    
    Args:
        lla1: First position
        lla2: Second position
        
    Returns:
        Distance in meters
    """
    if isinstance(lla1, LLA):
        lat1, lon1 = np.radians(lla1.latitude), np.radians(lla1.longitude)
    else:
        lat1, lon1 = np.radians(lla1[0]), np.radians(lla1[1])
    
    if isinstance(lla2, LLA):
        lat2, lon2 = np.radians(lla2.latitude), np.radians(lla2.longitude)
    else:
        lat2, lon2 = np.radians(lla2[0]), np.radians(lla2[1])
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    
    return WGS84_A * c  # Using mean Earth radius


def bearing(
    lla1: Union[LLA, Tuple[float, float, float]],
    lla2: Union[LLA, Tuple[float, float, float]]
) -> float:
    """
    Calculate initial bearing from point 1 to point 2
    
    Args:
        lla1: Starting position
        lla2: Ending position
        
    Returns:
        Bearing in radians (0 = North, positive clockwise)
    """
    if isinstance(lla1, LLA):
        lat1, lon1 = np.radians(lla1.latitude), np.radians(lla1.longitude)
    else:
        lat1, lon1 = np.radians(lla1[0]), np.radians(lla1[1])
    
    if isinstance(lla2, LLA):
        lat2, lon2 = np.radians(lla2.latitude), np.radians(lla2.longitude)
    else:
        lat2, lon2 = np.radians(lla2[0]), np.radians(lla2[1])
    
    dlon = lon2 - lon1
    
    x = np.sin(dlon) * np.cos(lat2)
    y = np.cos(lat1) * np.sin(lat2) - np.sin(lat1) * np.cos(lat2) * np.cos(dlon)
    
    return np.arctan2(x, y)
